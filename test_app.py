"""Offline self-check. Run: .venv/bin/python test_app.py"""
from app import build_opts, check_urls, public, safe_folder

o = build_opts("video", 1080, "mp4", "/tmp/x")
assert o["format"] == "bv*+ba/b" and o["merge_output_format"] == "mp4/mkv"
assert o["format_sort"] == ["res:1080", "ext:mp4:m4a", "vcodec:h264"]
assert o["outtmpl"].startswith("/tmp/x/") and o["allowed_extractors"] == ["default", "-generic"]

o = build_opts("video", None, "mkv", "/tmp/x")
assert o["format_sort"] == ["res"]

o = build_opts("audio", None, "mp3", "/tmp/x")
assert o["format"] == "ba/b" and o["postprocessors"][0]["preferredcodec"] == "mp3"

o = build_opts("video_only", 720, "webm", "/tmp/x")
assert o["format"] == "bv/bv*" and o["postprocessors"][0] == {"key": "FFmpegVideoConvertor", "preferedformat": "webm"}
assert build_opts("video_only", None, "mp4", "/tmp/x")["postprocessors"][0]["key"] == "FFmpegVideoRemuxer"
# WebM can't hold H.264 (Instagram, TikTok), so it's converted; other containers are only remuxed.
assert build_opts("video", None, "webm", "/tmp/x")["postprocessors"][0]["key"] == "FFmpegVideoConvertor"
assert build_opts("video", None, "mkv", "/tmp/x")["postprocessors"][0] == {"key": "FFmpegVideoRemuxer", "preferedformat": "mkv"}

for bad in [("video", None, "exe"), ("audio", None, "mp4"), ("hack", None, "mp4")]:
    try:
        build_opts(*bad, "/tmp/x")
        raise AssertionError(f"accepted {bad}")
    except ValueError:
        pass

# The server must refuse links into its own machine or network.
for bad in ["file:///etc/passwd", "http://127.0.0.1:8000/", "http://localhost/", "http://169.254.169.254/latest",
            "http://10.0.0.1/", "http://[::1]/", "javascript:alert(1)", "notaurl"]:
    try:
        check_urls([bad])
        raise AssertionError(f"accepted {bad}")
    except ValueError:
        pass
check_urls(["https://8.8.8.8/watch"])  # a public IP literal passes without DNS

assert safe_folder("../../etc/passwd") == "_.._etc_passwd"
assert "/" not in safe_folder("a/b\\c") and safe_folder("..") == ""

job = {"id": "x", "dir": "/secret", "file": "/secret/a.mp4", "finished_at": 1, "label": "a"}
assert public(job) == {"id": "x", "label": "a", "ready": True}
from app import JOBS
JOBS.update({k: {"id": k, "stage": st} for k, st in [("a", "downloading"), ("b", "queued"), ("c", "queued")]})
assert public(JOBS["b"])["ahead"] == 0 and public(JOBS["c"])["ahead"] == 1 and "ahead" not in public(JOBS["a"])
JOBS.clear()
from app import start_job
try:  # imported without starting workers, as Vercel does: refuse instead of queueing forever
    start_job({"urls": ["https://8.8.8.8/x"], "mode": "video", "format": "mp4"})
    raise AssertionError("queued a job with no workers")
except ValueError as e:
    assert "Vercel" in str(e)
print("all checks passed")

from app import friendly
assert friendly("ERROR: No suitable extractor found for URL x").startswith("This website isn't supported")
assert friendly("ERROR: [vimeo] 1: The web client only works when logged-in. Use --cookies").startswith("This video needs a login")
assert friendly("ERROR: [youtube] abc: Video unavailable") == "This video is unavailable or was removed."
assert friendly("ERROR: [youtube] abc: Something odd") == "Something odd"
assert friendly("ERROR: Postprocessing: WARNING: unable to obtain file audio codec with ffprobe").startswith("This video has no sound")
assert friendly("ERROR: Postprocessing: Conversion failed!").endswith("Try MP4.")
assert friendly("ERROR: [youtube] x: Failed to extract any player response; please report this issue").startswith("YouTube is blocking")
assert friendly("ERROR: [youtube] x: Sign in to confirm you\u2019re not a bot. Use --cookies").startswith("YouTube is blocking")
print("friendly errors ok")
