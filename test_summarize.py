import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

os.environ.setdefault("GEMINI_API_KEY", "unit-test-key")

import summarize
from google.genai import errors as genai_errors


class AudioFallbackTests(unittest.TestCase):
    def test_captionless_progress_item_uses_audio_fallback(self):
        video = {
            "id": "test-video",
            "title": "Test video",
            "url": "https://www.youtube.com/watch?v=test-video",
        }
        item = {"error": "No usable captions found for this video."}
        audio_path = Path("cached.mp3")

        with (
            mock.patch(
                "summarize.get_transcript",
                side_effect=summarize.NoUsableCaptionsError("No usable captions"),
            ),
            mock.patch("summarize.get_or_create_audio", return_value=audio_path),
            mock.patch(
                "summarize.summarize_audio",
                return_value=("A 2-sentence overview.\n\n- Key point", "files/test"),
            ),
        ):
            result = summarize.summarize_video(video, item, {}, "progress.json")

        self.assertEqual(item["source"], "audio")
        self.assertEqual(item["summary"], "A 2-sentence overview.\n\n- Key point")
        self.assertEqual(result, (audio_path, "files/test"))

    def test_caption_path_does_not_download_audio(self):
        video = {
            "id": "test-video",
            "title": "Test video",
            "url": "https://www.youtube.com/watch?v=test-video",
        }
        item = {}

        with tempfile.TemporaryDirectory() as temp_dir:
            progress_path = str(Path(temp_dir) / "progress.json")
            with (
                mock.patch(
                    "summarize.get_transcript",
                    return_value=("ar", "Arabic caption text"),
                ),
                mock.patch("summarize.summarize_text", return_value="Caption summary"),
                mock.patch("summarize.get_or_create_audio") as get_audio,
            ):
                result = summarize.summarize_video(
                    video, item, {"test-video": item}, progress_path
                )

        self.assertIsNone(result)
        self.assertEqual(item["summary"], "Caption summary")
        get_audio.assert_not_called()

    def test_silent_audio_is_rejected(self):
        with mock.patch(
            "summarize.subprocess.run",
            return_value=SimpleNamespace(
                returncode=0,
                stderr="[Parsed_volumedetect] mean_volume: -inf dB",
            ),
        ):
            with self.assertRaisesRegex(summarize.UnusableAudioError, "silent"):
                summarize.inspect_audio_volume(Path("silent.mp3"), "ffmpeg")

    def test_existing_cached_mp3_is_reused(self):
        video = {"id": "cached-video", "url": "unused"}
        with tempfile.TemporaryDirectory() as temp_dir:
            cache_dir = Path(temp_dir)
            audio_path = cache_dir / "cached-video.mp3"
            audio_path.write_bytes(b"cached audio")
            with (
                mock.patch.object(summarize, "AUDIO_CACHE_DIR", cache_dir),
                mock.patch("summarize.shutil.which", return_value="ffmpeg"),
                mock.patch(
                    "summarize.inspect_audio_volume", return_value=-20.0
                ),
                mock.patch(
                    "summarize.download_audio_source",
                    side_effect=AssertionError("should reuse cached MP3"),
                ),
            ):
                self.assertEqual(summarize.get_or_create_audio(video), audio_path)

    def test_missing_ffmpeg_has_clear_error(self):
        with (
            mock.patch("summarize.shutil.which", return_value=None),
            mock.patch("summarize.download_audio_source") as download,
        ):
            with self.assertRaisesRegex(
                summarize.FFmpegMissingError, "Install FFmpeg"
            ):
                summarize.get_or_create_audio({"id": "test", "url": "unused"})
        download.assert_not_called()

    def test_audio_summary_uploads_file_reference_and_prints_usage(self):
        uploaded_file = SimpleNamespace(
            name="files/test-audio",
            uri="https://generativelanguage.googleapis.com/v1beta/files/test-audio",
            mime_type="audio/mpeg",
        )
        response = SimpleNamespace(
            text="Audio summary",
            usage_metadata=SimpleNamespace(
                prompt_token_count=123,
                candidates_token_count=45,
            ),
        )
        with (
            mock.patch(
                "summarize.client.files.upload", return_value=uploaded_file
            ) as upload,
            mock.patch(
                "summarize.client.models.generate_content",
                return_value=response,
            ) as generate,
            tempfile.TemporaryDirectory() as temp_dir,
            redirect_stdout(StringIO()) as output,
        ):
            result = summarize.summarize_audio(
                "Test video", Path(temp_dir) / "audio.mp3"
            )

        self.assertEqual(result, ("Audio summary", "files/test-audio"))
        upload.assert_called_once()
        request = generate.call_args.kwargs
        self.assertEqual(request["model"], "gemini-3.5-flash-lite")
        self.assertEqual(
            request["contents"][1].file_data.file_uri,
            uploaded_file.uri,
        )
        self.assertIn("deciding whether to watch it", request["contents"][0])
        self.assertIn("Do not write a tutorial", request["contents"][0])
        self.assertIn("prompt_token_count=123", output.getvalue())
        self.assertIn("candidates_token_count=45", output.getvalue())

    def test_transcript_prompt_is_optimized_for_topic_discovery(self):
        response = SimpleNamespace(text="Topic-focused summary")
        with mock.patch(
            "summarize.client.models.generate_content",
            return_value=response,
        ) as generate:
            result = summarize.summarize_text(
                "Distributed Naming",
                "The transcript discusses DNS and DHTs.",
            )

        self.assertEqual(result, "Topic-focused summary")
        request = generate.call_args.kwargs
        prompt = request["contents"]
        self.assertIn("deciding whether to watch it", prompt)
        self.assertIn("the main topics and subtopics", prompt)
        self.assertIn("Do not write a tutorial", prompt)
        self.assertIn("The transcript discusses DNS and DHTs.", prompt)

    def test_audio_youtube_429_retries_are_limited(self):
        failure = summarize.yt_dlp.utils.DownloadError(
            "HTTP Error 429: Too Many Requests"
        )
        with (
            mock.patch.object(summarize, "YOUTUBE_AUDIO_RETRY_WAITS", (0, 0, 0)),
            mock.patch("summarize.time.sleep"),
        ):
            with self.assertRaises(summarize.PersistentYouTubeRateLimitError):
                summarize.with_audio_youtube_retries(
                    mock.Mock(side_effect=failure), "test download"
                )

    def test_gemini_429_uses_server_retry_delay(self):
        error = genai_errors.APIError(
            429,
            {
                "error": {
                    "code": 429,
                    "status": "RESOURCE_EXHAUSTED",
                    "message": "Temporary quota limit",
                    "details": [{"retryDelay": "2.5s"}],
                }
            },
        )
        action = mock.Mock(side_effect=[error, "summary"])
        with mock.patch("summarize.time.sleep") as sleep:
            result = summarize.with_audio_gemini_retries(action, "test summary")

        self.assertEqual(result, "summary")
        sleep.assert_called_once_with(2.5)

    def test_daily_gemini_quota_stops_without_retry(self):
        error = genai_errors.APIError(
            429,
            {
                "error": {
                    "code": 429,
                    "status": "RESOURCE_EXHAUSTED",
                    "message": "Daily request quota exceeded",
                }
            },
        )
        action = mock.Mock(side_effect=error)
        with self.assertRaises(summarize.GeminiDailyQuotaError):
            summarize.with_audio_gemini_retries(action, "test summary")
        action.assert_called_once()

    def test_gemini_503_uses_bounded_exponential_backoff(self):
        error = genai_errors.APIError(
            503,
            {"error": {"code": 503, "status": "UNAVAILABLE", "message": "Busy"}},
        )
        action = mock.Mock(side_effect=error)
        with (
            mock.patch("summarize.time.sleep") as sleep,
            mock.patch("summarize.random.uniform", return_value=0),
        ):
            with self.assertRaises(genai_errors.APIError):
                summarize.with_audio_gemini_retries(action, "test summary")

        self.assertEqual(action.call_count, summarize.GEMINI_AUDIO_MAX_ATTEMPTS)
        self.assertEqual(
            [call.args[0] for call in sleep.call_args_list],
            [1, 2, 4],
        )

    def test_oversized_gemini_audio_is_not_retried(self):
        error = genai_errors.APIError(
            413,
            {"error": {"code": 413, "status": "INVALID_ARGUMENT", "message": "Too large"}},
        )
        action = mock.Mock(side_effect=error)
        with self.assertRaises(summarize.GeminiAudioTooLargeError):
            summarize.with_audio_gemini_retries(action, "test summary")
        action.assert_called_once()


class PlaylistResumeTests(unittest.TestCase):
    playlist_url = "https://www.youtube.com/playlist?list=PLresume"

    def setUp(self):
        self.videos = [
            {
                "id": video_id,
                "title": f"Video {video_id}",
                "url": f"https://www.youtube.com/watch?v={video_id}",
            }
            for video_id in ("already-done", "failed-before", "new-video")
        ]

    def _markdown(self, entries):
        content = (
            "# Previous title\n"
            f"**Playlist Link:** {self.playlist_url}\n\n---\n\n"
        )
        for video_id, body in entries:
            content += (
                f"## [{video_id}](https://www.youtube.com/watch?v={video_id})\n"
                f"**Video Link:** https://www.youtube.com/watch?v={video_id}\n\n"
                f"{body}\n\n---\n\n"
            )
        return content

    def _run_in_temp_directory(self, directory, action):
        previous_directory = os.getcwd()
        try:
            os.chdir(directory)
            Path("summaries").mkdir()
            with mock.patch.object(
                summarize, "SUMMARY_OUTPUT_DIR", Path(directory) / "summaries"
            ):
                action()
        finally:
            os.chdir(previous_directory)

    def test_only_missing_summaries_run_and_existing_playlist_is_backed_up(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            original_markdown = self._markdown(
                [
                    ("already-done", "Saved summary"),
                    (
                        "failed-before",
                        "*Transcript unavailable or error occurred: old failure*",
                    ),
                ]
            )

            def run():
                output_path = Path("summaries") / "old-playlist-name.md"
                output_path.write_text(original_markdown, encoding="utf-8")
                Path(str(output_path) + ".progress.json").write_text(
                    json.dumps(
                        {
                            "already-done": {"summary": "Saved summary"},
                            "failed-before": {
                                "summary": (
                                    "Transcript unavailable or error occurred: "
                                    "Old failure"
                                )
                            },
                        }
                    ),
                    encoding="utf-8",
                )
                calls = []

                def summarize_stub(video, item, progress, progress_path):
                    calls.append(video["id"])
                    item["summary"] = f"Generated {video['id']}"
                    return None

                with (
                    mock.patch(
                        "summarize.get_playlist_info",
                        return_value=("Renamed playlist", "Channel", self.videos),
                    ),
                    mock.patch(
                        "summarize.summarize_video", side_effect=summarize_stub
                    ),
                    mock.patch("summarize.time.sleep"),
                    redirect_stdout(StringIO()) as output,
                ):
                    summarize.summarize_playlist(self.playlist_url)

                self.assertEqual(calls, ["failed-before", "new-video"])
                self.assertEqual(
                    Path(str(output_path) + ".bak").read_text(encoding="utf-8"),
                    original_markdown,
                )
                rewritten = output_path.read_text(encoding="utf-8")
                self.assertIn("Saved summary", rewritten)
                self.assertIn("Generated failed-before", rewritten)
                self.assertIn("Generated new-video", rewritten)
                self.assertIn("1 reused, 2 summarized, 0 failed", output.getvalue())

            self._run_in_temp_directory(temp_dir, run)

    def test_legacy_markdown_summaries_are_reused_by_video_id(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            original_markdown = self._markdown(
                [
                    ("already-done", "Legacy summary"),
                    (
                        "failed-before",
                        "*Transcript unavailable or error occurred: old failure*",
                    ),
                ]
            )

            def run():
                output_path = Path("summaries") / "legacy-playlist.md"
                output_path.write_text(original_markdown, encoding="utf-8")
                calls = []

                def summarize_stub(video, item, progress, progress_path):
                    calls.append(video["id"])
                    item["summary"] = "Recovered run summary"
                    return None

                with (
                    mock.patch(
                        "summarize.get_playlist_info",
                        return_value=("New name", "Channel", self.videos[:2]),
                    ),
                    mock.patch(
                        "summarize.summarize_video", side_effect=summarize_stub
                    ),
                    mock.patch("summarize.time.sleep"),
                    redirect_stdout(StringIO()),
                ):
                    summarize.summarize_playlist(self.playlist_url)

                self.assertEqual(calls, ["failed-before"])
                self.assertTrue(Path(str(output_path) + ".bak").is_file())
                self.assertIn(
                    "Legacy summary", output_path.read_text(encoding="utf-8")
                )

            self._run_in_temp_directory(temp_dir, run)

    def test_complete_playlist_skips_without_summarization_or_rewrite(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            original_markdown = self._markdown([("already-done", "Existing summary")])

            def run():
                output_path = Path("summaries") / "complete-playlist.md"
                output_path.write_text(original_markdown, encoding="utf-8")
                Path(str(output_path) + ".progress.json").write_text(
                    json.dumps({"already-done": {"summary": "Existing summary"}}),
                    encoding="utf-8",
                )
                with (
                    mock.patch(
                        "summarize.get_playlist_info",
                        return_value=("Complete playlist", "Channel", self.videos[:1]),
                    ),
                    mock.patch("summarize.summarize_video") as summarize_video,
                    redirect_stdout(StringIO()) as output,
                ):
                    summarize.summarize_playlist(self.playlist_url)

                summarize_video.assert_not_called()
                self.assertFalse(Path(str(output_path) + ".bak").exists())
                self.assertEqual(
                    output_path.read_text(encoding="utf-8"), original_markdown
                )
                self.assertIn("no missing summaries", output.getvalue())

            self._run_in_temp_directory(temp_dir, run)

    def test_caption_network_error_does_not_trigger_audio_fallback(self):
        video = self.videos[0]
        with (
            mock.patch(
                "summarize.with_retries",
                side_effect=summarize.yt_dlp.utils.DownloadError(
                    "HTTP Error 429: Too Many Requests"
                ),
            ),
            mock.patch("summarize.get_or_create_audio") as get_audio,
        ):
            with self.assertRaises(summarize.yt_dlp.utils.DownloadError):
                summarize.summarize_video(video, {}, {}, "progress.json")
        get_audio.assert_not_called()


class MainTests(unittest.TestCase):
    def test_prompts_for_multiple_playlist_urls(self):
        playlist_urls = [
            "https://www.youtube.com/playlist?list=first",
            "https://www.youtube.com/playlist?list=second",
        ]
        with (
            mock.patch("sys.argv", ["summarize.py"]),
            mock.patch("builtins.input", side_effect=[*playlist_urls, ""]),
            mock.patch.object(summarize, "summarize_playlist") as summarize_playlist,
        ):
            summarize.main()

        self.assertEqual(
            summarize_playlist.call_args_list,
            [mock.call(url) for url in playlist_urls],
        )

    def test_empty_playlist_input_does_not_process_anything(self):
        with (
            mock.patch("sys.argv", ["summarize.py"]),
            mock.patch("builtins.input", return_value=""),
            mock.patch.object(summarize, "summarize_playlist") as summarize_playlist,
        ):
            summarize.main()

        summarize_playlist.assert_not_called()


if __name__ == "__main__":
    unittest.main()
