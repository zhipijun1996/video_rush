"""Make a size-bounded phone cut and a small, portable trailer delivery bundle.

Keep the verified edit, full-quality sound, high-resolution PNGs and production
receipts in the bundle. Intermediate .mov files and stems stay in the project.
"""

import argparse
import shutil
import tempfile
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

from PIL import Image

from video_rush.common import digest, probe, read, run, sha, write

LIMIT = 7_900_000  # Decimal bytes. Some mobile clients refuse files over 8 MB.
PREVIEW = "540p-x264-2pass-aac96-v1"
EXPORT = (
    "final.mp4",
    "phone.mp4",
    "cover.png",
    "cover.jpg",
    "poster.jpg",
    "cover-sunrise.png",
    "bilibili.md",
)
NOTES = (
    "script.md",
    "script.json",
    "storyboard.json",
    "subtitles.srt",
    "sources.json",
    "report.json",
    "mix.json",
    "phone-review.md",
    "phone.json",
)


def preview_rate(duration):
    # Leave space for sample tables, AAC encoder overhead and cut complexity.
    if duration <= 0:
        raise ValueError("Expected positive duration")
    video = min(2600, int(7_470_000 * 8 / 1000 / duration - 96))
    if video < 415:
        raise ValueError("Use the long-form phone_review profile for this duration")
    return video


def encode_preview(movie, preview, bitrate, work):
    log = work / "phone"
    for n in (1, 2):
        cmd = [
            "ffmpeg",
            "-nostdin",
            "-y",
            "-v",
            "error",
            "-filter_threads",
            "1",
            "-threads",
            "2",
            "-i",
            movie,
            "-map",
            "0:v:0",
            "-map_metadata",
            "-1",
            "-vf",
            "scale=960:540:flags=lanczos,setsar=1",
            "-c:v",
            "libx264",
            "-threads",
            "3",
            "-preset",
            "medium",
            "-pix_fmt",
            "yuv420p",
            "-g",
            "60",
            "-profile:v",
            "high",
            "-level",
            "3.1",
            "-b:v",
            f"{bitrate}k",
            "-passlogfile",
            log,
            "-pass",
            n,
        ]
        if n == 1:
            cmd += ["-an", "-f", "null", "-"]
        else:
            cmd += [
                "-map",
                "0:a:0",
                "-c:a",
                "aac",
                "-b:a",
                "96k",
                "-ar",
                "48000",
                "-ac",
                "2",
                "-movflags",
                "+faststart",
                preview,
            ]
        run(cmd, timeout=1200)


def check_preview(path, frames, master_hash):
    run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-xerror",
            "-threads",
            "2",
            "-i",
            path,
            "-map",
            "0:v",
            "-map",
            "0:a",
            "-f",
            "null",
            "-",
        ],
        timeout=600,
    )
    v, a = probe(path)["streams"]
    duration = frames / 30
    if not (
        v["codec_name"] == "h264"
        and (v["width"], v["height"]) == (960, 540)
        and v["pix_fmt"] == "yuv420p"
        and v["avg_frame_rate"] == "30/1"
        and int(v["nb_frames"]) == frames
        and a["codec_name"] == "aac"
        and a["channels"] == 2
        and a["sample_rate"] == "48000"
        and path.stat().st_size < LIMIT
        and all(
            abs(float(s["duration"]) - duration) < 0.045 and abs(float(s["start_time"])) < 0.001
            for s in (v, a)
        )
    ):
        raise ValueError("Phone preview changed the edit or exceeded the size limit")
    return {
        "master_sha256": master_hash,
        "profile": PREVIEW,
        "bytes": path.stat().st_size,
        "sha256": sha(path),
        "frames": frames,
        "duration": duration,
        "full_av_decode": True,
    }


def phone(out, frames, master_hash):
    preview = out / "phone.mp4"
    receipt = out / "phone.json"
    if preview.is_file() and receipt.is_file():
        old = read(receipt)
        match = (old["master_sha256"], old["profile"], old["sha256"]) == (master_hash, PREVIEW, sha(preview))
        if match and check_preview(preview, frames, master_hash) == old:
            return old
    with tempfile.TemporaryDirectory(dir=out) as temp:
        work = Path(temp)
        tmp = work / preview.name
        rate = preview_rate(frames / 30)
        encode_preview(out / "final.mp4", tmp, rate, work)
        if tmp.stat().st_size >= LIMIT:
            encode_preview(out / "final.mp4", tmp, int(rate * 0.89), work)
        checked = check_preview(tmp, frames, master_hash)
        tmp.replace(preview)
        write(receipt, checked)
    return checked


def delivery(out, share=None):
    report = read(out / "report.json")
    sources = read(out / "sources.json")
    master_hash = sha(out / "final.mp4")
    if not (
        sources["mode"] == "gameplay_trailer"
        and report["technical"]["passed"]
        and report["movie_sha256"] == master_hash
        and report.get("sources_sha256") == sha(out / "sources.json")
        and all(sha(out / name) == h for name, h in sources["proof"].items())
    ):
        raise ValueError("Check or revalidate the verified master before exporting")
    with Image.open(out / "cover.png") as im:
        im.convert("RGB").save(out / "cover.jpg", quality=95, subsampling=0, optimize=True)
    preview = phone(out, report["technical"]["frames"], master_hash)
    print("Phone ready", preview, flush=True)
    # Never distribute build caches, audio stems, credentials or unrelated files.
    evidence = sorted(name for name in sources["proof"] if Path(name).parent == Path("evidence"))
    files = {name: sha(out / name) for name in (*EXPORT, *NOTES, *evidence)}
    manifest = out / "delivery.json"
    write(
        manifest,
        {
            "files": files,
            "id": digest(files),
            "scope": "Movies, covers, copy and provenance. Work prints and stems remain in Video Rush.",
        },
    )
    files[manifest.name] = sha(manifest)
    target = out / "delivery.zip"
    archive = target.with_suffix(".tmp")
    with ZipFile(archive, "w") as z:
        for name in files:
            z.write(
                out / name,
                name,
                ZIP_STORED if Path(name).suffix in {".mp4", ".jpg", ".png"} else ZIP_DEFLATED,
            )
    with ZipFile(archive) as z:
        if z.namelist() != list(files) or z.testzip() is not None:
            raise ValueError("Bad archive")
        import hashlib

        for path, expected in files.items():
            with z.open(path) as src:
                if hashlib.file_digest(src, "sha256").hexdigest() != expected:
                    raise ValueError(f"Archived file differs: {path}")
    archive.replace(target)
    files[target.name] = sha(target)
    if share is not None:
        share.mkdir(exist_ok=True, parents=True)
        for name in (*EXPORT, target.name, "report.json", "delivery.json", "script.md"):
            dest = share / name
            staged = dest.with_suffix(dest.suffix + ".tmp")
            shutil.copyfile(out / name, staged)
            if sha(staged) != files[name]:
                raise ValueError(f"Delivery copy differs: {name}")
            staged.replace(dest)
    print("Verified", len(files) - 1, "files", target, files[target.name])
    return files


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--share", type=Path, help="Copy verified standalone files to a separate directory")
    args = parser.parse_args()
    delivery(args.source.resolve(), args.share)
