<div align="center">

<img src="docs/logo.svg" width="96" alt="Grabzy logo">

# Grabzy

### Save any video. Free, forever.

Download videos and music from **YouTube, TikTok, Instagram, X, Facebook, SoundCloud** and **1000+ sites**,<br>
in any quality up to **8K**, straight to your phone or computer. No sign-up. No ads. No tracking.

[![Tests](https://github.com/thecallmeBilalAshiq/grabzy/actions/workflows/tests.yml/badge.svg)](https://github.com/thecallmeBilalAshiq/grabzy/actions/workflows/tests.yml)
[![Docker](https://github.com/thecallmeBilalAshiq/grabzy/actions/workflows/docker.yml/badge.svg)](https://github.com/thecallmeBilalAshiq/grabzy/actions/workflows/docker.yml)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Platforms](https://img.shields.io/badge/works%20on-iPhone%20%C2%B7%20Android%20%C2%B7%20Mac%20%C2%B7%20Windows%20%C2%B7%20Linux-8b5cf6)
![License](https://img.shields.io/badge/license-All%20Rights%20Reserved-ff3b5c)

[**Features**](#-features) · [**Screenshots**](#-screenshots) · [**Quick start**](#-quick-start) · [**Self-hosting**](#-self-hosting-with-docker) · [**How it works**](#-how-it-works) · [**FAQ**](#-faq)

<br>

<img src="docs/screenshots/desktop-video.jpg" width="860" alt="Grabzy showing a video with quality and format options">

</div>

<br>

## ✨ Features

<table>
<tr>
<td width="50%" valign="top">

### 🎬 Video in every quality
144p all the way up to **4K and 8K**, as **MP4**, **MKV** or **WebM**. Grabzy only offers the qualities the video really has.

</td>
<td width="50%" valign="top">

### 🎵 Music in every format
Audio only, as **MP3**, **M4A**, **FLAC**, **WAV**, **Opus**, **AAC** or **OGG**, always at the best quality available.

</td>
</tr>
<tr>
<td valign="top">

### 📃 Whole playlists or just your picks
Load a playlist or channel, tick the items you want (or **Select all**) and get them in one tidy ZIP.

</td>
<td valign="top">

### 🔇 Silent video
Just the picture, no sound track. Perfect for edits, b-roll and wallpapers.

</td>
</tr>
<tr>
<td valign="top">

### 📱 Built for phones first
Large tap targets, a download button that stays in reach, and support for notched iPhones. It feels like an app.

</td>
<td valign="top">

### 💾 Saved on your device
Files go straight to your phone's or computer's **Downloads**. Nothing is kept: the server's copy is deleted within the hour.

</td>
</tr>
<tr>
<td valign="top">

### 🔒 Private by design
No accounts, no cookies, no analytics, no access logs, and no third-party scripts or fonts. Your downloads are visible only to you.

</td>
<td valign="top">

### ⚡ Fast
Full-speed downloads, files **remuxed, never re-encoded** (no quality loss), several downloads in parallel, and a page with no framework that loads instantly.

</td>
</tr>
</table>

## 📸 Screenshots

<div align="center">
<img src="docs/screenshots/desktop-home.jpg" width="860" alt="Grabzy home page on desktop">
<br><br>
<table>
<tr>
<td align="center"><img src="docs/screenshots/mobile-home.jpg" width="250" alt="Home on iPhone"><br><sub><b>Paste and go</b></sub></td>
<td align="center"><img src="docs/screenshots/mobile-playlist.jpg" width="250" alt="Playlist picker on iPhone"><br><sub><b>Pick from a playlist</b></sub></td>
<td align="center"><img src="docs/screenshots/mobile-downloading.jpg" width="250" alt="Live download progress on iPhone"><br><sub><b>Live progress</b></sub></td>
</tr>
</table>
<sub>Demo content: <i>Big Buck Bunny</i> and Blender Studio films, © Blender Foundation, CC BY.</sub>
</div>

## 🌐 Supported sites

| Video | Social | Music | And more |
|:--|:--|:--|:--|
| YouTube · Vimeo · Dailymotion · Twitch | TikTok · Instagram · Facebook · X (Twitter) · Reddit | SoundCloud · Bandcamp · Mixcloud | [1000+ sites](https://github.com/yt-dlp/yt-dlp/blob/master/supportedsites.md) |

## 🎛 Formats at a glance

| Mode | What you get | Formats | Quality |
|:--|:--|:--|:--|
| **Video** | Picture + sound | MP4 · MKV · WebM | Best, or pick 144p → 8K |
| **Music** | Audio only | MP3 · M4A · FLAC · WAV · Opus · AAC · OGG | Best available |
| **Silent** | Picture only | MP4 · MKV · WebM | Best, or pick 144p → 8K |

> **Tip:** MP4 plays everywhere (Grabzy prefers H.264 when it is available at your chosen quality). MKV and WebM keep the original streams exactly as the site serves them.

## 🚀 Quick start

**Requirements:** Python 3.10+ on macOS or Linux. On macOS, `ffmpeg` and `deno` are installed for you (Homebrew). On Linux, install them first, for example `sudo apt install ffmpeg` and the [Deno installer](https://docs.deno.com/runtime/getting_started/installation/).

```bash
git clone https://github.com/thecallmeBilalAshiq/grabzy.git
cd grabzy
./start.sh
```

That's it. Grabzy opens at **http://localhost:8000**. Running `./start.sh` again also updates the download engine, which keeps up with changes on the sites.

### 📱 Use it from your phone

Run Grabzy on your computer, then open it from any phone on the same Wi-Fi:

```bash
HOST=0.0.0.0 ./start.sh
```

Open `http://<your-computer's-IP>:8000` on the phone. On iPhone, tap **Share → Add to Home Screen** to use it like an app.

## 🐳 Self-hosting with Docker

```bash
docker build -t grabzy .
docker run -d -p 8000:8000 --name grabzy grabzy
```

| Variable | Default | Description |
|:--|:--|:--|
| `HOST` | `127.0.0.1` (`0.0.0.0` in Docker) | Address to listen on |
| `PORT` | `8000` | Port to listen on |
| `WORKERS` | `5` | Downloads that run at the same time |

> **Note:** Some sites (YouTube especially) limit downloads from cloud data centers. Home and office connections work best.
>
> **Serverless hosts don't work.** Vercel, Netlify and Cloudflare Workers stop the server between requests and have no FFmpeg. Use Docker on a host that keeps it running (Render, Railway, Fly.io, a VPS), or your own computer.

## 🧠 How it works

```mermaid
sequenceDiagram
    autonumber
    participant U as 📱 Your browser
    participant G as ⚡ Grabzy
    participant S as 🌐 Video site
    U->>G: Paste a link
    G->>S: Read title, thumbnail and qualities (yt-dlp)
    G-->>U: Show the preview and options
    U->>G: Download 1080p MP4
    G->>S: Fetch the best matching streams
    G->>G: Merge with FFmpeg (no re-encoding)
    G-->>U: Live progress
    G-->>U: Stream the file to your device
    Note over G: Server copy deleted after 1 hour
```

## 🛡 Privacy & security

- **Nothing to sign up for.** Grabzy never asks for a name, email or password.
- **No tracking.** No cookies, no analytics, no access logs, and no third-party scripts or fonts.
- **Your downloads are yours.** Each download has a random, unguessable ID that only your browser knows.
- **Nothing is kept.** Files are removed from the server one hour after they finish.
- **Hardened server.** Links to private or internal networks are refused, only real site extractors are used, and a strict Content-Security-Policy is sent with every page.

## 🗂 Project structure

```
grabzy/
├── app.py              # Server + download engine (Python standard library + yt-dlp)
├── index.html          # The whole web app: one fast, dependency-free page
├── test_app.py         # Offline self-checks (formats, safety, errors)
├── start.sh            # One-command setup and launch
├── Dockerfile          # Production image (Python + FFmpeg + Deno, non-root)
├── docs/               # Logo and screenshots
└── .github/workflows/  # Tests and Docker build on every pull request
```

## 🧪 Running the tests

```bash
.venv/bin/python test_app.py
```

The same tests run automatically on every pull request, along with a Docker build and start-up check.

## ❓ FAQ

<details>
<summary><b>Is Grabzy really free?</b></summary>
<br>
Yes. No premium plan, no limits, no ads.
</details>

<details>
<summary><b>Where do my files go on iPhone and Android?</b></summary>
<br>
On iPhone they appear in the <b>Files</b> app under <b>Downloads</b>. On Android they appear in the <b>Downloads</b> folder. On computers they go to your usual Downloads folder.
</details>

<details>
<summary><b>Why can't I download a certain video?</b></summary>
<br>
Videos that need a login on their site, private videos, and DRM-protected services (like Netflix or Spotify) can't be downloaded. Grabzy tells you why in plain words.
</details>

<details>
<summary><b>Why do playlists arrive as a ZIP?</b></summary>
<br>
Browsers, especially on phones, block a page from saving dozens of files at once. One ZIP always works.
</details>

<details>
<summary><b>A site suddenly stopped working. What now?</b></summary>
<br>
Sites change often. Run <code>./start.sh</code> again: it updates the download engine to the latest version.
</details>

## 🗺 Roadmap

- [ ] Subtitles download
- [ ] Cancel a download in progress
- [ ] Cover art embedded in MP3s
- [ ] Installable app (PWA) with offline shell
- [ ] Light theme

## ⚖️ License

**Copyright © 2026 Muhammad Bilal. All rights reserved.**

This repository is public **for viewing only**. You may not use, copy, modify, host or distribute this code, or use the Grabzy name or design, without written permission. See [LICENSE](LICENSE) for the full terms. Third-party tools (yt-dlp, FFmpeg, Deno) keep their own licenses.

**Responsible use:** only download content you own or have permission to download, and respect each website's terms of service.


## 👩‍💻 Developers

<div align="center">

<table>
<tr>
<td align="center" width="220">
<a href="https://github.com/thecallmeBilalAshiq"><img src="https://github.com/thecallmeBilalAshiq.png?size=200" width="100" alt="Muhammad Bilal Ashiq"><br><b>Muhammad Bilal Ashiq</b></a><br>
<sub>@thecallmeBilalAshiq</sub>
</td>
<td align="center" width="220">
<a href="https://github.com/T-A-Y-Y-A-B-A"><img src="https://github.com/T-A-Y-Y-A-B-A.png?size=200" width="100" alt="Tayyaba Imtiaz"><br><b>Tayyaba Imtiaz</b></a><br>
<sub>@T-A-Y-Y-A-B-A</sub>
</td>
</tr>
</table>

<br>

</div>
