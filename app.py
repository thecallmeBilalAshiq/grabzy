"""Grabzy: free video & music downloader for YouTube, TikTok, Instagram, X, Facebook and 1000+ sites.

The server downloads with yt-dlp into a temp folder, then streams the file to the visitor's browser,
so everything ends up on the visitor's own device. No accounts, no cookies, no tracking.
"""
import ipaddress
import json
import mimetypes
import os
import queue
import re
import shutil
import socket
import tempfile
import threading
import time
import uuid
import zipfile
from itertools import takewhile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlsplit

import yt_dlp

HERE = Path(__file__).parent
WORK_DIR = Path(tempfile.gettempdir()) / "grabzy"
HOST = os.environ.get("HOST", "127.0.0.1")
PORT = int(os.environ.get("PORT", 8000))
WORKERS = int(os.environ.get("WORKERS", 5))  # a 4K video can take minutes; enough slots that quick ones don't wait
FILE_TTL = 3600  # seconds a finished file stays on the server before it's deleted
MAX_ITEMS = 300  # most videos one job may contain; protects disk on a public server

MODES = {"video", "audio", "video_only"}
VIDEO_CONTAINERS = {"mp4", "mkv", "webm"}
AUDIO_FORMATS = {"mp3", "m4a", "opus", "flac", "wav", "aac", "vorbis"}
JOBS = {}  # job_id -> dict; shortcut: in-memory, lost on restart; use Redis if you run several server processes
QUEUE = queue.Queue()
STARTED = threading.Event()  # set when workers run; serverless hosts (Vercel) import app.py without ever starting them


class SilentLogger:
    def debug(self, msg): pass
    info = warning = error = debug


BASE_OPTS = {
    "quiet": True,
    "noprogress": True,
    "allowed_extractors": ["default", "-generic"],  # only real site extractors: no fetching arbitrary pages
    "concurrent_fragment_downloads": 4,
    "logger": SilentLogger(),  # privacy: never log visitors' links
}
HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Content-Security-Policy": "default-src 'self'; img-src 'self' https: data:; "
                               "style-src 'unsafe-inline'; script-src 'unsafe-inline'; frame-ancestors 'none'",
}


def friendly(err):
    """yt-dlp's developer-facing errors -> one sentence a visitor understands."""
    msg = re.sub(r"\x1b\[[0-9;]*m", "", str(err))
    if "No suitable extractor" in msg or "Unsupported URL" in msg:
        return "This website isn't supported, or the link isn't a video page."
    if "player response" in msg or "not a bot" in msg:  # YouTube blocks most cloud servers (Render, AWS...)
        return "YouTube is blocking this server right now. Try again later, or run Grabzy on your own computer."
    if "--cookies" in msg or "logged-in" in msg or "Sign in" in msg:
        return "This video needs a login on its website, so it can't be downloaded."
    if "Private video" in msg or "private" in msg.lower() and "video" in msg.lower():
        return "This video is private."
    if "unable to obtain file audio codec" in msg:
        return "This video has no sound, so there's no music to save."
    if "Conversion failed" in msg:
        return "This video can't be converted to that format. Try MP4."
    if "unavailable" in msg.lower() or "removed" in msg.lower() or "HTTP Error 404" in msg:
        return "This video is unavailable or was removed."
    return re.sub(r"^.*?ERROR:\s*(\[[\w:]+\]\s*[\w-]+:\s*)?", "", msg, flags=re.S)[:300]


def safe_folder(name):
    """Any title -> one safe file name component (no traversal, no separators)."""
    name = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "_", name or "").strip(". ")
    return name[:100]


def check_urls(urls):
    """Trust boundary: only public http(s) hosts, so the server can't be pointed at its own network."""
    parts = [urlsplit(u) for u in urls]
    if not all(p.scheme in ("http", "https") and p.hostname for p in parts):
        raise ValueError("Please paste a full link starting with https://")
    for host in {p.hostname for p in parts}:  # unique hosts only: a 300-video playlist is 1 lookup
        try:
            addrs = {a[4][0] for a in socket.getaddrinfo(host, None)}
        except socket.gaierror:
            raise ValueError("Can't reach that website. Check the link.")
        if not all(ipaddress.ip_address(a.split("%")[0]).is_global for a in addrs):
            raise ValueError("That link isn't allowed.")


def build_opts(mode, quality, fmt, out_dir):
    """Map UI choices to yt-dlp options. quality: max height as int, or None for best."""
    if mode not in MODES:
        raise ValueError(f"bad mode {mode!r}")
    tag = {"audio": "", "video": "%(height& {}p|)s", "video_only": "%(height& {}p|)s video-only"}[mode]  # no "NAp" when unknown
    opts = {
        **BASE_OPTS,
        "outtmpl": str(Path(out_dir) / f"%(title).150B [%(id)s]{tag}.%(ext)s"),
        "noplaylist": True,  # we always pass single-video URLs
        "postprocessors": [{"key": "FFmpegMetadata"}],
    }
    sort = [f"res:{quality}" if quality else "res"]  # resolution first, so "Best" never loses to codec or container

    if mode == "audio":
        if fmt not in AUDIO_FORMATS:
            raise ValueError(f"bad audio format {fmt!r}")
        opts["format"] = "ba/b"
        opts["postprocessors"].insert(0, {
            "key": "FFmpegExtractAudio", "preferredcodec": fmt, "preferredquality": "0"})
        return opts

    if fmt not in VIDEO_CONTAINERS:
        raise ValueError(f"bad container {fmt!r}")
    # Prefer streams already in the target container so ffmpeg only remuxes, never re-encodes.
    if fmt == "mp4":
        sort += ["ext:mp4:m4a", "vcodec:h264"]  # H.264 plays everywhere; res still ranks first
    elif fmt == "webm":
        sort.append("ext:webm:webm")
    opts["format_sort"] = sort
    if mode == "video":
        opts["format"] = "bv*+ba/b"
        opts["merge_output_format"] = f"{fmt}/mkv"  # e.g. VP9+AAC can't merge into WebM; MKV holds anything, then converted below
    else:  # video_only
        opts["format"] = "bv/bv*"
    # Sites that serve one ready-made file (TikTok, Instagram) skip the merge, so convert the container here;
    # both steps skip files already in it. WebM only holds VP8/VP9/AV1, so H.264-only sources get re-encoded.
    key = "FFmpegVideoConvertor" if fmt == "webm" else "FFmpegVideoRemuxer"
    opts["postprocessors"].insert(0, {"key": key, "preferedformat": fmt})
    return opts


def entry_thumb(e):
    if e.get("thumbnails"):
        return e["thumbnails"][-1].get("url")
    if e.get("ie_key") == "Youtube" and e.get("id"):
        return f"https://i.ytimg.com/vi/{e['id']}/mqdefault.jpg"
    return None


def get_info(url):
    check_urls([url])
    with yt_dlp.YoutubeDL({**BASE_OPTS, "extract_flat": "in_playlist", "skip_download": True}) as ydl:
        info = ydl.extract_info(url, download=False)
    entries = [e for e in info.get("entries") or [] if e]
    # Real playlists list links to video pages. A multi-video post (Instagram carousel) lists the media files
    # themselves, which can't be fetched on their own, so it's offered as one item that downloads them all.
    if info.get("_type") == "playlist" and any(e.get("_type") in ("url", "url_transparent") for e in entries):
        return {
            "type": "playlist",
            "title": info.get("title") or "Playlist",
            "site": info.get("extractor_key"),
            "entries": [
                {"title": e.get("title") or e.get("id"), "url": e.get("url") or e.get("webpage_url"),
                 "duration": e.get("duration"), "thumb": entry_thumb(e)}
                for e in entries if e.get("url") or e.get("webpage_url")
            ],
        }
    heights = sorted({f["height"] for x in entries or [info] for f in x.get("formats") or []
                      if f.get("height") and f.get("vcodec") not in (None, "none")}, reverse=True)
    return {
        "type": "video",
        "title": info.get("title"),
        "url": info.get("webpage_url") or url,
        "site": info.get("extractor_key"),
        "thumbnail": info.get("thumbnail") or entry_thumb(entries[0] if entries else {}),
        "duration": info.get("duration"),
        "uploader": info.get("uploader") or info.get("channel"),
        "heights": heights,
    }


def run_job(job, urls, opts):
    def on_progress(d):
        if d["status"] == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            job["percent"] = round(100 * d.get("downloaded_bytes", 0) / total, 1) if total else 0
            job["speed"] = d.get("_speed_str", "").strip()
            job["eta"] = d.get("_eta_str", "").strip()
            job["current"] = d.get("info_dict", {}).get("title", job["current"])
        elif d["status"] == "finished":
            job["percent"] = 100

    def on_post(d):
        job["stage"] = "converting" if d["status"] == "started" else "downloading"

    out = Path(job["dir"])
    opts = {**opts, "progress_hooks": [on_progress], "postprocessor_hooks": [on_post]}
    with yt_dlp.YoutubeDL(opts) as ydl:
        for url in urls:  # one at a time so a bad video doesn't kill the whole playlist
            job.update(percent=0, speed="", eta="", stage="downloading")
            before = set(out.iterdir())
            try:
                ydl.download([url])
            except Exception as e:  # yt-dlp raises DownloadError for private/removed videos etc.
                job["errors"].append(friendly(e))
                for p in set(out.iterdir()) - before:  # never hand over a half-made file (e.g. a silent .mp4 for MP3)
                    p.unlink(missing_ok=True)
            job["done"] += 1

    files = sorted(p for p in out.iterdir() if p.is_file() and not p.name.endswith((".part", ".ytdl")))
    if len(files) == 1:
        job["file"] = str(files[0])
    elif files:
        job["stage"] = "zipping"
        zip_path = out / f"{safe_folder(job['folder'] or job['label']) or 'Grabzy'}.zip"
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_STORED) as z:  # media is already compressed
            for f in files:
                z.write(f, f.name)
                f.unlink()  # keep disk use at ~1x while zipping
        job["file"] = str(zip_path)
    if job.get("file"):
        job["filename"] = Path(job["file"]).name
    job["stage"] = "finished"
    job["finished_at"] = time.time()


def start_job(body):
    if not STARTED.is_set():
        raise ValueError("Downloads can't run on this host. Grabzy needs a server that stays on, not a serverless one like Vercel.")
    urls = [u for u in body.get("urls") or [] if isinstance(u, str)]
    if not urls:
        raise ValueError("Pick at least one video.")
    if len(urls) > MAX_ITEMS:
        raise ValueError(f"Up to {MAX_ITEMS} videos per download, please.")
    check_urls(urls)
    quality = int(body["quality"]) if str(body.get("quality") or "").isdigit() else None
    job_id = uuid.uuid4().hex  # unguessable: the id is the only key to a visitor's file
    out = WORK_DIR / job_id
    opts = build_opts(body.get("mode"), quality, body.get("format"), out)
    out.mkdir(parents=True)
    JOBS[job_id] = {"id": job_id, "label": str(body.get("label") or urls[0])[:200], "thumb": str(body.get("thumb") or ""),
                    "folder": str(body.get("folder") or ""), "total": len(urls), "done": 0, "percent": 0,
                    "speed": "", "eta": "", "stage": "queued", "current": "", "errors": [], "dir": str(out)}
    QUEUE.put((JOBS[job_id], urls, opts))
    return public(JOBS[job_id])


def public(job):
    """What the browser may see: never server paths."""
    extra = {"ready": bool(job.get("file"))}
    if job.get("stage") == "queued":  # how many downloads are in line before this one
        extra["ahead"] = sum(1 for j in takewhile(lambda j: j is not job, list(JOBS.values())) if j["stage"] == "queued")
    return {k: v for k, v in job.items() if k not in ("dir", "file", "finished_at")} | extra


def worker():
    while True:
        job, urls, opts = QUEUE.get()
        try:
            run_job(job, urls, opts)
        except Exception as e:  # never let one job kill the worker thread
            job["errors"].append(friendly(e))
            job["stage"] = "finished"
            job["finished_at"] = time.time()


def janitor():
    while True:
        time.sleep(300)
        for job_id, job in list(JOBS.items()):
            if time.time() - job.get("finished_at", time.time()) > FILE_TTL:
                shutil.rmtree(job["dir"], ignore_errors=True)
                JOBS.pop(job_id, None)


class Handler(BaseHTTPRequestHandler):
    def send(self, code, data, ctype="application/json"):
        body = data if isinstance(data, bytes) else json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for k, v in HEADERS.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        url = urlsplit(self.path)
        if url.path == "/":
            self.send(200, (HERE / "index.html").read_bytes(), "text/html; charset=utf-8")
        elif url.path == "/api/jobs":  # only the jobs this visitor started (they hold the ids)
            ids = parse_qs(url.query).get("ids", [""])[0].split(",")
            self.send(200, [public(JOBS[i]) for i in ids if i in JOBS])
        elif url.path.startswith("/api/file/"):
            job = JOBS.get(url.path.rsplit("/", 1)[-1])
            if not job or not job.get("file") or not Path(job["file"]).exists():
                return self.send(404, {"error": "File expired or not found. Download it again."})
            self.send_file(Path(job["file"]))
        else:
            self.send(404, {"error": "not found"})

    def send_file(self, path):
        name = path.name
        ascii_name = name.encode("ascii", "ignore").decode().replace('"', "") or "download"
        self.send_response(200)
        self.send_header("Content-Type", mimetypes.guess_type(name)[0] or "application/octet-stream")
        self.send_header("Content-Length", str(path.stat().st_size))
        self.send_header("Content-Disposition", f"attachment; filename=\"{ascii_name}\"; filename*=UTF-8''{quote(name)}")
        for k, v in HEADERS.items():
            self.send_header(k, v)
        self.end_headers()
        with path.open("rb") as f:
            shutil.copyfileobj(f, self.wfile, 1024 * 1024)

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
            if length > 1_000_000:
                raise ValueError("Request too large.")
            body = json.loads(self.rfile.read(length) or b"{}")
            if self.path == "/api/info":
                self.send(200, get_info(str(body.get("url", "")).strip()))
            elif self.path == "/api/download":
                self.send(200, start_job(body))
            else:
                self.send(404, {"error": "not found"})
        except Exception as e:
            self.send(400, {"error": friendly(e)})

    def handle_one_request(self):
        try:
            super().handle_one_request()
        except (BrokenPipeError, ConnectionResetError):  # visitor cancelled a download mid-stream
            pass

    def log_message(self, *args):
        pass  # privacy: no access logs


if __name__ == "__main__":
    shutil.rmtree(WORK_DIR, ignore_errors=True)  # leftovers from a previous run
    WORK_DIR.mkdir(parents=True)
    for _ in range(WORKERS):
        threading.Thread(target=worker, daemon=True).start()
    threading.Thread(target=janitor, daemon=True).start()
    STARTED.set()
    print(f"Grabzy running at http://{'localhost' if HOST == '127.0.0.1' else HOST}:{PORT}")
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
