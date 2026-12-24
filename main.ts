import { GoogleGenAI } from "@google/genai";
import { join } from "node:path";

const MODEL = "gemini-3.5-flash-lite";
const RETRY_LIMIT = 4;
const OUTPUT_DIR = new URL("./summaries/", import.meta.url);
const PLAYLISTS = [
  "https://www.youtube.com/playlist?list=PLIR-0prHqB0zyjX24hRp-W7H9cdvGdblN",
  "https://www.youtube.com/playlist?list=PLV5pPixZOW_4",
  "https://www.youtube.com/playlist?list=PLvwUQkIvWW_Butdcp2C7tZHSfeOi6KbkS",
];

interface Video {
  id: string;
  title: string;
  url: string;
}

interface Playlist {
  title: string;
  channel: string;
  videos: Video[];
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function stringValue(value: unknown): string | undefined {
  return typeof value === "string" && value.length > 0 ? value : undefined;
}

function sanitizeFilename(name: string): string {
  return name.replace(/[\\/*?:"<>|]/g, "").trim() || "youtube_playlist";
}

function buildVideoUrl(videoId: string): string {
  return `https://www.youtube.com/watch?v=${encodeURIComponent(videoId)}`;
}

async function runYtDlp(args: string[]): Promise<string> {
  const command = new Deno.Command("python", {
    args: ["-m", "yt_dlp", ...args],
    stdout: "piped",
    stderr: "piped",
  });
  const result = await command.output();
  const stdout = new TextDecoder().decode(result.stdout);
  const stderr = new TextDecoder().decode(result.stderr).trim();
  if (result.code !== 0) {
    throw new Error(stderr || `yt-dlp exited with status ${result.code}`);
  }
  return stdout;
}

async function getPlaylistInfo(playlistUrl: string): Promise<Playlist> {
  const raw = await runYtDlp([
    "--flat-playlist",
    "--dump-single-json",
    "--skip-download",
    "--quiet",
    "--no-warnings",
    playlistUrl,
  ]);
  const parsed: unknown = JSON.parse(raw);
  if (!isRecord(parsed)) {
    throw new Error("yt-dlp returned invalid playlist data.");
  }

  const rawEntries = Array.isArray(parsed.entries) ? parsed.entries : [];
  const entries = rawEntries.filter(isRecord);
  const videos = entries.flatMap((entry): Video[] => {
    const id = stringValue(entry.id);
    if (!id) return [];
    return [{
      id,
      title: stringValue(entry.title) ?? "Untitled Video",
      url: buildVideoUrl(id),
    }];
  });
  const firstEntry = entries[0];
  const channel = stringValue(parsed.channel) ??
    stringValue(parsed.uploader) ??
    stringValue(firstEntry?.channel) ??
    stringValue(firstEntry?.uploader) ??
    "Unknown Channel";

  return {
    title: stringValue(parsed.title) ?? "YouTube_Playlist",
    channel,
    videos,
  };
}

async function getTranscript(video: Video): Promise<string> {
  const tempDir = await Deno.makeTempDir({
    dir: Deno.cwd(),
    prefix: ".deno-transcript-",
  });
  try {
    await runYtDlp([
      "--skip-download",
      "--write-subs",
      "--write-auto-subs",
      "--sub-langs",
      "ar",
      "--sub-format",
      "json3",
      "--sleep-subtitles",
      "10",
      "--output",
      join(tempDir, "%(id)s"),
      "--quiet",
      "--no-warnings",
      video.url,
    ]);

    const subtitleFiles: string[] = [];
    for await (const entry of Deno.readDir(tempDir)) {
      if (
        entry.isFile && entry.name.startsWith(video.id) &&
        entry.name.endsWith(".json3")
      ) {
        subtitleFiles.push(entry.name);
      }
    }
    if (subtitleFiles.length === 0) {
      throw new Error("No Arabic captions found for this video.");
    }
    subtitleFiles.sort((a, b) => a.length - b.length);

    const data: unknown = JSON.parse(
      await Deno.readTextFile(join(tempDir, subtitleFiles[0])),
    );
    if (!isRecord(data) || !Array.isArray(data.events)) {
      throw new Error("yt-dlp returned invalid subtitle data.");
    }

    const words: string[] = [];
    for (const event of data.events) {
      if (!isRecord(event) || !Array.isArray(event.segs)) continue;
      for (const segment of event.segs) {
        if (!isRecord(segment)) continue;
        const text = stringValue(segment.utf8)?.trim();
        if (text && text !== "\n") words.push(text);
      }
    }
    return words.join(" ");
  } finally {
    await Deno.remove(tempDir, { recursive: true });
  }
}

const apiKey = Deno.env.get("GEMINI_API_KEY");
if (!apiKey) {
  throw new Error(
    "Set the GEMINI_API_KEY environment variable before running.",
  );
}
const genAI = new GoogleGenAI({ apiKey });

async function summarizeText(
  title: string,
  transcript: string,
): Promise<string> {
  const response = await genAI.models.generateContent({
    model: MODEL,
    contents:
      `Analyze the following YouTube video transcript titled '${title}' for someone deciding whether to watch it. ` +
      "Describe exactly what the video contains and which subjects it covers. " +
      "Return a 2–3 sentence overview, then Markdown bullet points for: " +
      "the main topics and subtopics, concrete concepts or terms explained, " +
      "examples or demonstrations included, and the likely intended audience or required prior knowledge. " +
      "Do not write a tutorial or add lessons that are not present in the video. " +
      "Be specific and omit promotional, introductory, and motivational filler.\n\n" +
      "Transcript:\n" +
      transcript,
  });
  if (!response.text) {
    throw new Error("Gemini returned an empty summary.");
  }
  return response.text;
}

function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : String(error);
}

function isRateLimit(error: unknown): boolean {
  return /\b429\b|too many requests/i.test(errorMessage(error));
}

function delay(milliseconds: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, milliseconds));
}

async function summarizePlaylist(playlistUrl: string): Promise<void> {
  const playlist = await getPlaylistInfo(playlistUrl);
  const outputFile = new URL(
    `${sanitizeFilename(playlist.title)} - ${
      sanitizeFilename(playlist.channel)
    }.md`,
    OUTPUT_DIR,
  );

  try {
    const info = await Deno.stat(outputFile);
    if (info.isFile) {
      console.log(
        `\nSkipping '${playlist.title}' by '${playlist.channel}' ('${outputFile}' already exists).`,
      );
      return;
    }
  } catch (error) {
    if (!(error instanceof Deno.errors.NotFound)) throw error;
  }

  console.log(`\nPlaylist: ${playlist.title}`);
  console.log(`Channel: ${playlist.channel}`);
  console.log(
    `Found ${playlist.videos.length} videos. Saving to '${outputFile}'...\n`,
  );

  await Deno.mkdir(OUTPUT_DIR, { recursive: true });
  await Deno.writeTextFile(
    outputFile,
    `# ${playlist.title}\n**Channel:** ${playlist.channel}\n` +
      `**Playlist Link:** ${playlistUrl}\n\n---\n\n`,
  );

  for (const [index, video] of playlist.videos.entries()) {
    console.log(
      `[${
        index + 1
      }/${playlist.videos.length}] Processing: ${video.title} -> ${video.url}`,
    );

    for (let attempt = 1; attempt <= RETRY_LIMIT; attempt++) {
      try {
        const transcript = await getTranscript(video);
        const summary = await summarizeText(video.title, transcript);
        await Deno.writeTextFile(
          outputFile,
          `## ${index + 1}. [${video.title}](${video.url})\n` +
            `**Video Link:** ${video.url}\n\n${summary}\n\n---\n\n`,
          { append: true },
        );
        await delay(10_000);
        break;
      } catch (error) {
        const message = errorMessage(error);
        if (isRateLimit(error) && attempt < RETRY_LIMIT) {
          const waitSeconds = 60 * 2 ** (attempt - 1);
          console.log(
            `  -> Hit rate limit (429). Waiting ${waitSeconds} seconds before retrying (attempt ${
              attempt + 1
            }/${RETRY_LIMIT})...`,
          );
          await delay(waitSeconds * 1_000);
          continue;
        }

        console.log(`  -> Skipped (Error: ${message})`);
        await Deno.writeTextFile(
          outputFile,
          `## ${index + 1}. [${video.title}](${video.url})\n` +
            `**Video Link:** ${video.url}\n\n` +
            `*Transcript unavailable or error occurred: ${message}*\n\n---\n\n`,
          { append: true },
        );
        break;
      }
    }
  }

  await Deno.writeTextFile(
    outputFile,
    "**Playlist processing completed.**\n",
    { append: true },
  );
  console.log(
    `Finished '${playlist.title}' (${playlist.channel}) -> Saved to ${outputFile}`,
  );
}

for (const playlistUrl of PLAYLISTS) {
  await summarizePlaylist(playlistUrl);
}
