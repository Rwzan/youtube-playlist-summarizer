# YouTube Playlist Summarizer

The Deno/TypeScript entry point is `main.ts`. It uses Gemini through the
`@google/genai` SDK and keeps `yt-dlp` as the YouTube extraction engine,
invoked through the installed Python interpreter.

## Requirements

- Deno 2.9 or later
- Python with `yt-dlp` installed (`python -m pip install yt-dlp`)
- A Gemini API key

Set the API key in PowerShell, then start the app:

```powershell
$env:GEMINI_API_KEY = "your-api-key"
deno task start
```

The Deno task grants network access only to Google's Gemini API, reads and
writes within the project directory, reads the API-key environment variable,
and permits launching Python for `yt-dlp`.

Run `deno task check`, `deno task fmt`, or `deno task lint` for validation.
The existing `summarize.py` remains available as the original Python
implementation.

Generated playlist summaries and Python progress files are saved in the
`summaries/` directory.

## Python audio fallback

The Python implementation uses FFmpeg for videos with no usable captions.
Install FFmpeg and make sure `ffmpeg.exe` is on `PATH`. Failed audio summaries
are cached in `.audio_cache/`; successful summaries remove the cached MP3 and
the uploaded Gemini file.

To test the fallback on one video without processing its full playlist:

```powershell
python summarize.py --playlist-url "https://www.youtube.com/playlist?list=PLwKVf1BjLgzUL109Y9wkZyluxo6Q9Mz08" --video-id GPE7CfQsi5E
```
