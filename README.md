# Grabzy

**Save any video. Free, forever.**

Grabzy is a free, open-source video and music downloader that works on phones and computers.
Paste a link from YouTube, TikTok, Instagram, Facebook, X, Vimeo, SoundCloud, Reddit, Twitch,
Dailymotion or [1000+ other sites](https://github.com/yt-dlp/yt-dlp/blob/master/supportedsites.md) and the file saves straight to your device.

## Features

- **Video**: every quality the source offers, 144p up to 4K/8K, as MP4, MKV or WebM
- **Music**: audio only as MP3, M4A, FLAC, WAV, Opus, AAC or OGG, at the best quality available
- **Silent video**: the picture without the sound track
- **Playlists**: download the whole list or tick only the items you want; several items arrive as one ZIP
- **Saved on your device**: the file goes straight to your phone's or computer's Downloads
- **Private**: no sign-up, no cookies, no tracking, no access logs, no third-party scripts or fonts
- **Fast**: one small page with no framework, files are remuxed (never re-encoded), and up to 3 downloads run in parallel

## Run on your computer

```sh
./start.sh
```

This installs what's missing (ffmpeg, deno, yt-dlp) and opens http://localhost:8000.

To use it from your phone on the same Wi-Fi, run `HOST=0.0.0.0 ./start.sh`, then open `http://<your-computer's-IP>:8000` on the phone.

## Host it (Docker)

```sh
docker build -t grabzy .
docker run -p 8000:8000 grabzy
```

| Setting   | Default     | What it does                           |
|-----------|-------------|----------------------------------------|
| `HOST`    | `127.0.0.1` | Address to listen on (`0.0.0.0` in Docker) |
| `PORT`    | `8000`      | Port                                   |
| `WORKERS` | `3`         | Downloads that run at the same time    |

Finished files are kept on the server for 1 hour so the visitor's browser can fetch them, then deleted.
Only each visitor's browser knows the IDs of its own downloads.

## Safety

- Only real site extractors are used. The generic "download any web page" mode is turned off.
- Links that point at private or internal network addresses are refused.
- The page sends a strict Content-Security-Policy, and visitors' thumbnails load with no referrer.

## Test

```sh
.venv/bin/python test_app.py
```

## License & legal

MIT licensed (see LICENSE). Grabzy is a tool. Only download content you own or have permission to download, and respect each site's terms of service.
Powered by [yt-dlp](https://github.com/yt-dlp/yt-dlp) and [FFmpeg](https://ffmpeg.org).
