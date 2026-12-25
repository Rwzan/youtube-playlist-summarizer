# YouTube Playlist Summarizer

A local automation tool that turns YouTube playlists into readable Markdown
study notes.

The program reads a playlist with `yt-dlp`, retrieves Arabic captions for each
video when available, sends the transcript to Google's Gemini API, and writes a
structured summary for every video. It can also download the audio and send that
to Gemini when captions are unavailable.

Each generated document includes:

- The playlist title, channel, and playlist URL
- A linked heading for every video
- A concise overview of exactly what the video contains
- The main topics and subtopics covered
- Concrete concepts, terms, examples, and demonstrations
- The likely intended audience or required prior knowledge
- The original video URL

## How it works

1. The playlist URL is read with `yt-dlp`.
2. The application retrieves an Arabic caption track for a video.
3. If usable Arabic captions exist, Gemini summarizes the transcript.
4. In the Python implementation, missing captions fall back to downloading the
   video's audio and asking Gemini to summarize it.
5. The result is saved in `summaries/` as a Markdown file.

The project contains two implementations:

| Implementation  | Entry point    | Best for                                                                                        |
| --------------- | -------------- | ----------------------------------------------------------------------------------------------- |
| Deno/TypeScript | `main.ts`      | A small, permission-controlled runner that summarizes configured playlists from captions        |
| Python          | `summarize.py` | Full-featured runs with audio fallback, progress checkpoints, retries, and single-video testing |

Both implementations use the `gemini-3.5-flash-lite` Gemini model.

## Requirements

### Shared requirements

- A [Google Gemini API key](https://ai.google.dev/gemini-api/docs/api-key)
- `yt-dlp`
- Internet access

Set the API key in PowerShell:

```powershell
$env:GEMINI_API_KEY = "your-api-key"
```

### Deno implementation

- Deno 2.9 or later
- Python available as `python`
- Python package `yt-dlp`

Install `yt-dlp`:

```powershell
python -m pip install yt-dlp
```

### Python implementation

- Python 3.11 or later is recommended
- Python packages `yt-dlp` and `google-genai`
- FFmpeg for the audio fallback

Install the Python dependencies:

```powershell
python -m pip install yt-dlp google-genai
```

Install FFmpeg and ensure `ffmpeg.exe` is available on `PATH`.

## Quick start

### Recommended Python implementation

Run the Python implementation and enter one or more playlist URLs when
prompted. Submit a blank line when you are done entering URLs:

```powershell
python summarize.py
```

You can also process one custom playlist without prompting:

```powershell
python summarize.py --playlist-url "https://www.youtube.com/playlist?list=YOUR_PLAYLIST_ID"
```

Process one video from a custom playlist:

```powershell
python summarize.py --playlist-url "https://www.youtube.com/playlist?list=YOUR_PLAYLIST_ID" --video-id VIDEO_ID
```

The `--video-id` option requires `--playlist-url`.

### Deno implementation

Run the configured playlists:

```powershell
deno task start
```

The Deno task uses restricted permissions: it allows network access to Google's
Gemini endpoint, project-file access, the API-key environment variable, and
running `python`.

## Configured playlists

The Deno implementation reads its playlist URLs from the `PLAYLISTS` array in
`main.ts`. The Python implementation prompts for playlist URLs at startup, so
no source edits are needed to change the playlists it processes.

The Python implementation can also process an arbitrary playlist at any time
without editing the source file.

## Output and progress

Generated Markdown files are saved in `summaries/`.

The Python implementation stores additional per-playlist state:

- `summaries/*.md.progress.json` tracks completed, reused, and failed video
  summaries.
- `summaries/*.md.bak` keeps a backup before an output file is rewritten.
- `.audio_cache/` temporarily stores downloaded MP3 files.

Progress can be reused when a run is restarted. A completed summary is not
summarized again, and successful audio summaries have their temporary MP3 and
Gemini file removed.

## Configuration

The following settings are available in `summarize.py`:

- `ALLOW_OTHER_LANGUAGES`: allow caption languages other than Arabic
- `SUMMARY_LANGUAGE`: generated summary language; English is the default
- `COOKIES_BROWSER`: set to a browser such as `firefox` if YouTube requires
  browser cookies

The Deno implementation currently processes Arabic subtitles only.

## Development commands

Run Deno validation:

```powershell
deno task check
deno task fmt
deno task lint
```

Run the Python test suite:

```powershell
python -m unittest test_summarize.py
```
