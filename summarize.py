import argparse
import json
import os
import random
import re
import shutil
import subprocess
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import yt_dlp
from google import genai
from google.genai import errors as genai_errors
from google.genai import types as genai_types

# تهيئة عميل Gemini (يستخدم متغير البيئة GEMINI_API_KEY)
client = genai.Client()

# ---------- Settings ----------
ALLOW_OTHER_LANGUAGES = False  # Arabic captions only (manual or YouTube auto-generated)
SUMMARY_LANGUAGE = "English"   # change to "Arabic" for Arabic summaries
COOKIES_BROWSER = None         # e.g. "firefox" if YouTube keeps blocking you
BLOCK_MARKERS = ("HTTP Error 429", "Too Many Requests", "not a bot", "RESOURCE_EXHAUSTED")
AUDIO_CACHE_DIR = Path(__file__).resolve().parent / ".audio_cache"
SUMMARY_OUTPUT_DIR = Path(__file__).resolve().parent / "summaries"
AUDIO_BITRATE = "32k"
AUDIO_SAMPLE_RATE = "16000"
AUDIO_SILENCE_THRESHOLD_DB = -60.0
YOUTUBE_AUDIO_RETRY_WAITS = (10, 30, 60)
GEMINI_AUDIO_MAX_ATTEMPTS = 4


class NoUsableCaptionsError(RuntimeError):
    pass


class UnusableAudioError(RuntimeError):
    pass


class FFmpegMissingError(RuntimeError):
    pass


class PersistentYouTubeRateLimitError(RuntimeError):
    pass


class GeminiDailyQuotaError(RuntimeError):
    pass


class GeminiAudioTooLargeError(RuntimeError):
    pass


class GeminiAudioRateLimitError(RuntimeError):
    pass


def sanitize_filename(name: str) -> str:
    """إزالة الرموز التي لا يسمح بها نظام ويندوز في أسماء الملفات."""
    return re.sub(r'[\\/*?:"<>|]', "", name).strip() or "youtube_playlist"


def is_blocked(error: Exception) -> bool:
    return isinstance(error, (PersistentYouTubeRateLimitError, GeminiDailyQuotaError)) or any(
        marker in str(error) for marker in BLOCK_MARKERS
    )


def with_retries(action, label: str, waits=(60, 300, 900)):
    """Retry only rate limits and temporary server errors, waiting longer each time."""
    for wait in waits:
        try:
            return action()
        except Exception as e:
            if not (is_blocked(e) or "503" in str(e) or "UNAVAILABLE" in str(e)):
                raise
            delay = wait + random.uniform(0, 15)
            print(f"  -> {label} is rate limited or busy. Waiting {delay:.0f}s...")
            time.sleep(delay)
    return action()


def ydl_options(**extra) -> dict:
    options = {"quiet": True, "sleep_interval_requests": 1, **extra}
    if COOKIES_BROWSER:
        options["cookiesfrombrowser"] = (COOKIES_BROWSER,)
    return options


def get_playlist_info(playlist_url: str) -> tuple[str, str, list[dict]]:
    """استخراج اسم البلايليست، اسم القناة، وقائمة الفيديوهات."""
    with yt_dlp.YoutubeDL(ydl_options(extract_flat=True)) as ydl:
        info = ydl.extract_info(playlist_url, download=False)

    entries = [e for e in info.get("entries", []) if e and e.get("id")]
    first = entries[0] if entries else {}
    channel = (info.get("channel") or info.get("uploader") or first.get("channel")
               or first.get("uploader") or "Unknown Channel")
    videos = [
        {
            "id": e["id"],
            "title": e.get("title") or "Untitled Video",
            "url": f"https://www.youtube.com/watch?v={e['id']}",
        }
        for e in entries
    ]
    return info.get("title") or "YouTube_Playlist", channel, videos


def choose_track(info: dict):
    """Pick a caption track, never a machine-translated one (those trigger 429)."""
    manual = {k: v for k, v in (info.get("subtitles") or {}).items() if k != "live_chat"}
    auto = info.get("automatic_captions") or {}
    original = (info.get("language") or "").split("-")[0]

    # In order of preference
    candidates = [(k, v) for k, v in manual.items() if k.split("-")[0] == "ar"]
    candidates += [(k, auto[k]) for k in ("ar-orig", "ar") if k in auto]
    if ALLOW_OTHER_LANGUAGES:
        candidates += [(k, v) for k, v in manual.items() if k.split("-")[0] == original]
        candidates += [(k, v) for k, v in auto.items() if k.endswith("-orig")]
        candidates += list(manual.items())

    for language, formats in candidates:
        for fmt in formats:
            url = fmt.get("url", "")
            if fmt.get("ext") == "json3" and "tlang=" not in url:  # tlang = translated
                return language, url
    return None


def get_transcript(video_url: str) -> tuple[str, str]:
    """Return (language, transcript) for one video."""
    options = ydl_options(skip_download=True, ignore_no_formats_error=True)
    with yt_dlp.YoutubeDL(options) as ydl:
        info = ydl.extract_info(video_url, download=False)
        track = choose_track(info)
        if not track:
            raise NoUsableCaptionsError("No usable captions found for this video.")
        language, sub_url = track
        data = json.loads(ydl.urlopen(sub_url).read().decode("utf-8"))

    words = [
        seg.get("utf8", "").strip()
        for event in data.get("events", [])
        for seg in event.get("segs", [])
    ]
    text = " ".join(w for w in words if w)
    if not text:
        raise NoUsableCaptionsError("The caption file was empty.")
    return language, text


def is_youtube_rate_limit(error: Exception) -> bool:
    return bool(re.search(r"\b429\b|too many requests", str(error), re.IGNORECASE))


def with_audio_youtube_retries(action, label: str):
    for attempt in range(len(YOUTUBE_AUDIO_RETRY_WAITS) + 1):
        try:
            return action()
        except Exception as error:
            if not is_youtube_rate_limit(error):
                raise
            if attempt >= len(YOUTUBE_AUDIO_RETRY_WAITS):
                raise PersistentYouTubeRateLimitError(
                    f"{label} remained rate limited after "
                    f"{len(YOUTUBE_AUDIO_RETRY_WAITS) + 1} attempts: {error}"
                ) from error
            wait = YOUTUBE_AUDIO_RETRY_WAITS[attempt]
            print(f"  -> {label} returned 429. Waiting {wait}s before retrying...")
            time.sleep(wait)


def audio_cache_path(video_id: str) -> Path:
    safe_id = re.sub(r"[^A-Za-z0-9_-]", "_", video_id)
    return AUDIO_CACHE_DIR / f"{safe_id}.mp3"


def inspect_audio_volume(path: Path, ffmpeg: str) -> float:
    result = subprocess.run(
        [
            ffmpeg,
            "-hide_banner",
            "-nostats",
            "-i",
            str(path),
            "-af",
            "volumedetect",
            "-f",
            "null",
            os.devnull,
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    output = result.stderr or ""
    if result.returncode != 0:
        raise UnusableAudioError(
            f"ffmpeg could not inspect the audio stream: {output.strip()}"
        )

    match = re.search(r"mean_volume:\s*(-inf|-?\d+(?:\.\d+)?)\s*dB", output)
    if not match:
        raise UnusableAudioError("ffmpeg did not report an audio volume level.")
    if match.group(1) == "-inf":
        raise UnusableAudioError("The downloaded audio is silent.")

    mean_volume = float(match.group(1))
    if mean_volume <= AUDIO_SILENCE_THRESHOLD_DB:
        raise UnusableAudioError(
            f"The downloaded audio is effectively silent "
            f"(mean volume {mean_volume:.1f} dB)."
        )
    return mean_volume


def find_cached_audio_source(video_id: str) -> Path | None:
    safe_id = re.sub(r"[^A-Za-z0-9_-]", "_", video_id)
    paths = sorted(
        path for path in AUDIO_CACHE_DIR.glob(f"{safe_id}.source.*")
        if path.is_file() and not path.name.endswith(".part")
    )
    return paths[0] if paths else None


def download_audio_source(video: dict) -> Path:
    AUDIO_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    safe_id = re.sub(r"[^A-Za-z0-9_-]", "_", video["id"])
    output_template = str(AUDIO_CACHE_DIR / f"{safe_id}.source.%(ext)s")

    def download():
        options = ydl_options(
            format="bestaudio",
            outtmpl=output_template,
            noplaylist=True,
        )
        with yt_dlp.YoutubeDL(options) as ydl:
            info = ydl.extract_info(video["url"], download=True)
            if not info:
                raise RuntimeError("yt-dlp returned no audio download information.")
            path = Path(ydl.prepare_filename(info))
            if not path.is_file():
                path = find_cached_audio_source(video["id"])
            if not path or not path.is_file():
                raise RuntimeError("yt-dlp finished without creating an audio file.")
            return path

    return with_audio_youtube_retries(download, "YouTube audio download")


def convert_and_validate_audio(source: Path, output: Path, ffmpeg: str) -> Path:
    result = subprocess.run(
        [
            ffmpeg,
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(source),
            "-vn",
            "-ac",
            "1",
            "-ar",
            AUDIO_SAMPLE_RATE,
            "-c:a",
            "libmp3lame",
            "-b:a",
            AUDIO_BITRATE,
            str(output),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise UnusableAudioError(
            f"ffmpeg could not convert the audio: {(result.stderr or '').strip()}"
        )
    if not output.is_file() or output.stat().st_size == 0:
        raise UnusableAudioError("ffmpeg produced an empty MP3 file.")

    try:
        inspect_audio_volume(output, ffmpeg)
    except UnusableAudioError:
        output.unlink(missing_ok=True)
        source.unlink(missing_ok=True)
        raise
    source.unlink(missing_ok=True)
    return output


def get_or_create_audio(video: dict) -> Path:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise FFmpegMissingError(
            "Audio fallback requires ffmpeg. Install FFmpeg and make sure "
            "ffmpeg.exe is available on PATH."
        )

    AUDIO_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    output = audio_cache_path(video["id"])
    if output.is_file():
        try:
            inspect_audio_volume(output, ffmpeg)
        except UnusableAudioError:
            output.unlink(missing_ok=True)
            raise
        return output

    source = find_cached_audio_source(video["id"])
    if source is None:
        source = download_audio_source(video)
    return convert_and_validate_audio(source, output, ffmpeg)


def retry_delay_seconds(error: genai_errors.APIError) -> float | None:
    response = getattr(error, "response", None)
    headers = getattr(response, "headers", {}) or {}
    retry_after = headers.get("Retry-After") or headers.get("retry-after")
    if retry_after:
        try:
            return max(0.0, float(retry_after))
        except ValueError:
            try:
                retry_time = parsedate_to_datetime(retry_after)
                if retry_time.tzinfo is None:
                    retry_time = retry_time.replace(tzinfo=timezone.utc)
                return max(0.0, (retry_time - datetime.now(timezone.utc)).total_seconds())
            except (TypeError, ValueError, OverflowError):
                pass

    def find_retry_delay(value) -> float | None:
        if isinstance(value, dict):
            retry_delay = value.get("retryDelay")
            if isinstance(retry_delay, str):
                match = re.fullmatch(r"\s*(\d+(?:\.\d+)?)s\s*", retry_delay)
                if match:
                    return float(match.group(1))
            for nested in value.values():
                found = find_retry_delay(nested)
                if found is not None:
                    return found
        elif isinstance(value, list):
            for nested in value:
                found = find_retry_delay(nested)
                if found is not None:
                    return found
        return None

    return find_retry_delay(getattr(error, "details", None))


def is_daily_gemini_quota(error: genai_errors.APIError) -> bool:
    details = json.dumps(getattr(error, "details", None), default=str).lower()
    return ("daily" in details and ("quota" in details or "limit" in details)) or any(
        marker in details
        for marker in ("perday", "per_day", "per day", "daily quota", "daily limit")
    )


def is_gemini_audio_too_large(error: genai_errors.APIError) -> bool:
    message = str(getattr(error, "details", error)).lower()
    return error.code == 413 or (
        error.code == 400
        and any(
            marker in message
            for marker in (
                "too large",
                "file size",
                "payload size",
                "token limit",
                "maximum number of tokens",
                "context length",
            )
        )
    )


def with_audio_gemini_retries(action, label: str):
    for attempt in range(1, GEMINI_AUDIO_MAX_ATTEMPTS + 1):
        try:
            return action()
        except genai_errors.APIError as error:
            if is_daily_gemini_quota(error):
                raise GeminiDailyQuotaError(
                    f"Gemini daily quota reached during {label}: {error}"
                ) from error
            if is_gemini_audio_too_large(error):
                raise GeminiAudioTooLargeError(
                    f"Gemini rejected this audio as too large: {error}"
                ) from error

            if error.code == 503 and attempt < GEMINI_AUDIO_MAX_ATTEMPTS:
                base_wait = 2 ** (attempt - 1)
                wait = base_wait + random.uniform(0, base_wait * 0.25)
                print(
                    f"  -> Gemini returned 503 during {label}. "
                    f"Retrying in {wait:.1f}s (attempt {attempt + 1}/"
                    f"{GEMINI_AUDIO_MAX_ATTEMPTS})..."
                )
                time.sleep(wait)
                continue

            if error.code == 429:
                if attempt >= GEMINI_AUDIO_MAX_ATTEMPTS:
                    raise GeminiAudioRateLimitError(
                        f"Gemini audio retry limit reached during {label}."
                    ) from error
                wait = retry_delay_seconds(error)
                if wait is None:
                    raise GeminiAudioRateLimitError(
                        f"Gemini returned 429 during {label} without a retry delay."
                    ) from error
                print(
                    f"  -> Gemini returned 429 during {label}. "
                    f"Retrying after the suggested {wait:.1f}s "
                    f"(attempt {attempt + 1}/{GEMINI_AUDIO_MAX_ATTEMPTS})..."
                )
                time.sleep(wait)
                continue
            raise


def summarize_audio(title: str, audio_path: Path) -> tuple[str, str]:
    uploaded_file = with_audio_gemini_retries(
        lambda: client.files.upload(
            file=str(audio_path),
            config={"mime_type": "audio/mpeg"},
        ),
        "audio upload",
    )
    if not uploaded_file.name or not uploaded_file.uri:
        raise RuntimeError("Gemini Files API returned an incomplete file reference.")

    prompt = (
        f"Analyze the following YouTube video audio titled '{title}' for someone deciding whether to watch it. "
        f"Write in {SUMMARY_LANGUAGE}. "
        "Describe exactly what the video contains and which subjects it covers. "
        "Return a 2–3 sentence overview, then Markdown bullet points for: "
        "the main topics and subtopics, concrete concepts or terms explained, "
        "examples or demonstrations included, and the likely intended audience or required prior knowledge. "
        "Do not write a tutorial or add lessons that are not present in the video. "
        "Be specific and omit promotional, introductory, and motivational filler."
    )
    audio_part = genai_types.Part.from_uri(
        file_uri=uploaded_file.uri,
        mime_type=uploaded_file.mime_type or "audio/mpeg",
    )
    response = with_audio_gemini_retries(
        lambda: client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=[prompt, audio_part],
        ),
        "audio summarization",
    )
    if not response.text:
        raise RuntimeError("Gemini returned an empty audio summary.")

    usage = response.usage_metadata
    if usage:
        print(
            "  -> Gemini audio usage: "
            f"prompt_token_count={usage.prompt_token_count}, "
            f"candidates_token_count={usage.candidates_token_count}"
        )
    else:
        print("  -> Gemini audio usage metadata was not returned.")
    return response.text, uploaded_file.name


def summarize_video(
    video: dict, item: dict, progress: dict, progress_path: str
) -> tuple[Path, str] | None:
    if "transcript" not in item:
        try:
            item["language"], item["transcript"] = with_retries(
                lambda: get_transcript(video["url"]), "YouTube"
            )
        except NoUsableCaptionsError:
            print("  -> No usable captions; using the audio-only fallback.")
            audio_path = get_or_create_audio(video)
            item["summary"], uploaded_file_name = summarize_audio(
                video["title"], audio_path
            )
            item["source"] = "audio"
            return audio_path, uploaded_file_name
        save_progress(progress_path, progress)
        print(f"  -> Got captions ({item['language']})")

    item["summary"] = with_retries(
        lambda: summarize_text(video["title"], item["transcript"]), "Gemini"
    )
    return None


def cleanup_successful_audio(audio_path: Path, uploaded_file_name: str):
    try:
        client.files.delete(name=uploaded_file_name)
    except genai_errors.APIError as error:
        print(
            f"  -> Warning: could not delete uploaded Gemini file "
            f"{uploaded_file_name}: {error}. It expires automatically after 48 hours."
        )

    try:
        audio_path.unlink()
    except FileNotFoundError:
        pass
    except OSError as error:
        print(f"  -> Warning: could not delete cached audio {audio_path}: {error}")


def summarize_text(title: str, transcript: str) -> str:
    """استخدام Gemini لتلخيص نص الفيديو."""
    prompt = (
        f"Analyze the following YouTube video transcript titled '{title}' for someone deciding whether to watch it. "
        f"Write in {SUMMARY_LANGUAGE}. "
        "Describe exactly what the video contains and which subjects it covers. "
        "Return a 2–3 sentence overview, then Markdown bullet points for: "
        "the main topics and subtopics, concrete concepts or terms explained, "
        "examples or demonstrations included, and the likely intended audience or required prior knowledge. "
        "Do not write a tutorial or add lessons that are not present in the video. "
        "Be specific and omit promotional, introductory, and motivational filler.\n\n"
        "Transcript:\n"
        f"{transcript}"
    )
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
    )
    if not response.text:
        raise RuntimeError("Gemini returned an empty response.")
    return response.text


def save_progress(path: str, progress: dict):
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(progress, f, ensure_ascii=False, indent=1)
    os.replace(path + ".tmp", path)


def playlist_id_from_url(url: str) -> str | None:
    return parse_qs(urlparse(url).query).get("list", [None])[0]


def video_id_from_url(url: str) -> str | None:
    parsed = urlparse(url)
    if parsed.hostname == "youtu.be":
        return parsed.path.strip("/").split("/")[0] or None
    return parse_qs(parsed.query).get("v", [None])[0]


def is_successful_summary(item: object) -> bool:
    if not isinstance(item, dict):
        return False
    summary = item.get("summary")
    if not isinstance(summary, str) or not summary.strip():
        return False
    lowered = summary.lower()
    return "transcript unavailable" not in lowered and "error occurred" not in lowered


def find_playlist_output(playlist_id: str | None, expected_output: Path) -> Path | None:
    if not playlist_id:
        return expected_output if expected_output.is_file() else None

    candidates = [expected_output]
    candidates.extend(
        path for path in SUMMARY_OUTPUT_DIR.glob("*.md") if path != expected_output
    )
    matches = []
    for path in candidates:
        if not path.is_file():
            continue
        contents = path.read_text(encoding="utf-8")
        match = re.search(
            r"^\*\*Playlist Link:\*\*[ \t]*(\S+)",
            contents,
            flags=re.MULTILINE,
        )
        if match and playlist_id_from_url(match.group(1)) == playlist_id:
            matches.append(path)

    if not matches:
        return None
    return min(
        matches,
        key=lambda path: (
            path != expected_output,
            not Path(str(path) + ".progress.json").is_file(),
            path.name,
        ),
    )


def load_markdown_summaries(path: Path) -> dict[str, str]:
    contents = path.read_text(encoding="utf-8")
    summaries = {}
    entries = re.finditer(
        r"^\*\*Video Link:\*\*[ \t]*(\S+)[ \t]*\r?\n\r?\n"
        r"(.*?)(?=\r?\n\r?\n---(?:\r?\n|$))",
        contents,
        flags=re.MULTILINE | re.DOTALL,
    )
    for entry in entries:
        video_id = video_id_from_url(entry.group(1))
        summary = entry.group(2).strip()
        if (
            video_id
            and summary
            and "transcript unavailable" not in summary.lower()
            and "error occurred" not in summary.lower()
        ):
            summaries[video_id] = summary
    return summaries


def backup_markdown(path: Path):
    if path.is_file():
        shutil.copy2(path, str(path) + ".bak")


def write_markdown(path, title, channel, playlist_url, videos, progress):
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"# {title}\n**Channel:** {channel}\n")
        f.write(f"**Playlist Link:** {playlist_url}\n\n---\n\n")
        for i, video in enumerate(videos, start=1):
            item = progress.get(video["id"], {})
            if is_successful_summary(item):
                body = item["summary"]
            elif isinstance(item, dict) and "error" in item:
                body = f"*Transcript unavailable or error occurred: {item['error']}*"
            else:
                continue
            f.write(f"## {i}. [{video['title']}]({video['url']})\n")
            f.write(f"**Video Link:** {video['url']}\n\n{body}\n\n---\n\n")


def print_playlist_status(title: str, videos: list[dict], statuses: dict[str, str]):
    counts = {
        status: sum(value == status for value in statuses.values())
        for status in ("reused", "summarized", "failed")
    }
    print(
        f"\nStatus for '{title}': {counts['reused']} reused, "
        f"{counts['summarized']} summarized, {counts['failed']} failed."
    )
    for video in videos:
        status = statuses.get(video["id"])
        if status:
            print(f"  [{status}] {video['title']} ({video['id']})")


def summarize_playlist(playlist_url: str, only_video_id: str | None = None):
    title, channel, videos = with_retries(
        lambda: get_playlist_info(playlist_url), "YouTube"
    )
    if only_video_id and not any(video["id"] == only_video_id for video in videos):
        raise ValueError(f"Video ID {only_video_id!r} is not in this playlist.")

    SUMMARY_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    expected_output = SUMMARY_OUTPUT_DIR / (
        f"{sanitize_filename(title)} - {sanitize_filename(channel)}.md"
    )
    playlist_id = playlist_id_from_url(playlist_url)
    output_path = find_playlist_output(playlist_id, expected_output) or expected_output
    output_file = str(output_path)
    progress_file = output_file + ".progress.json"

    progress = {}
    if Path(progress_file).is_file():
        with open(progress_file, "r", encoding="utf-8") as f:
            progress = json.load(f)
        if not isinstance(progress, dict):
            raise ValueError(f"Progress file must contain an object: {progress_file}")

    if output_path.is_file():
        for video_id, summary in load_markdown_summaries(output_path).items():
            item = progress.get(video_id)
            if not is_successful_summary(item):
                if not isinstance(item, dict):
                    item = {}
                    progress[video_id] = item
                item["summary"] = summary
                item.pop("error", None)

    selected_videos = [
        video for video in videos
        if not only_video_id or video["id"] == only_video_id
    ]
    statuses = {
        video["id"]: "reused"
        for video in selected_videos
        if is_successful_summary(progress.get(video["id"]))
    }
    missing_ids = {
        video["id"] for video in selected_videos
        if not is_successful_summary(progress.get(video["id"]))
    }

    if not missing_ids:
        print(f"\nSkipping '{title}' (no missing summaries).")
        print_playlist_status(title, selected_videos, statuses)
        return

    print(
        f"\nPlaylist: {title}\nChannel: {channel}\n"
        f"Found {len(videos)} videos; {len(missing_ids)} need summaries.\n"
    )

    backup_created = False
    for i, video in enumerate(videos, start=1):
        if only_video_id and video["id"] != only_video_id:
            continue
        if video["id"] not in missing_ids:
            continue
        item = progress.get(video["id"])
        if not isinstance(item, dict):
            item = {}
            progress[video["id"]] = item

        print(f"[{i}/{len(videos)}] {video['title']} -> {video['url']}")
        blocked = False
        audio_cleanup = None
        try:
            audio_cleanup = summarize_video(
                video, item, progress, progress_file
            )
            item.pop("error", None)
            statuses[video["id"]] = (
                "summarized" if is_successful_summary(item) else "failed"
            )
        except Exception as e:
            blocked = is_blocked(e)
            item["error"] = str(e)
            statuses[video["id"]] = "failed"
            if isinstance(e, (FFmpegMissingError, UnusableAudioError)):
                print(f"  -> Warning: {e} Skipping audio upload.")
            print(f"  -> Failed: {e}")

        save_progress(progress_file, progress)
        if not backup_created:
            backup_markdown(output_path)
            backup_created = True
        write_markdown(output_file, title, channel, playlist_url, videos, progress)

        if audio_cleanup is not None:
            cleanup_successful_audio(*audio_cleanup)

        if blocked:
            print_playlist_status(title, selected_videos, statuses)
            raise SystemExit(
                "\nStill rate limited, so stopping. Progress is saved: "
                "run the script again in a few hours."
            )
        if not only_video_id:
            time.sleep(random.uniform(20, 40))

    print(f"Finished '{title}' -> {output_file}")
    print_playlist_status(title, selected_videos, statuses)


def main():
    parser = argparse.ArgumentParser(description="Summarize YouTube playlists.")
    parser.add_argument(
        "--playlist-url",
        help="Process this playlist instead of the configured playlists.",
    )
    parser.add_argument(
        "--video-id",
        help="Process only this video ID (requires --playlist-url).",
    )
    args = parser.parse_args()

    if args.video_id and not args.playlist_url:
        parser.error("--video-id requires --playlist-url.")

    if args.playlist_url:
        summarize_playlist(args.playlist_url, only_video_id=args.video_id)
        return

    playlist_urls = []
    while True:
        url = input(
            "Enter a YouTube playlist URL (leave blank when finished): "
        ).strip()
        if not url:
            break
        playlist_urls.append(url)

    if not playlist_urls:
        print("No playlist URLs entered.")
        return

    for url in playlist_urls:
        try:
            summarize_playlist(url)
        except Exception as e:
            print(f"Could not process {url}: {e}")


if __name__ == "__main__":
    main()