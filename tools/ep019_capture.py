"""Record selected 30 fps follow frames and the original 60 tick sound mix.

Use only in an archived production tree. The game's sunrise observer takes
the frames, Movie Maker supplies the offline PCM clock, and journey.json
supplies the reference SHA for the entire replay (including discarded ticks).
"""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import time
import wave
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "build/recordings/ep19"
SOURCE = ROOT / "build/game"
OUT = ROOT / "build/ep19/film"
REV = "241729e49a11493f5d35e446d8b66fd94f51d77c"
TOOL = "tools/room_play"
PLAN = f"{TOOL}/sunrise/journey.json"


def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read(p):
    return json.loads(p.read_bytes())


def write(p, data):
    p.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def git(*args):
    return subprocess.check_output(["git", "-C", SOURCE, *args]).decode().strip()


def verified(path):
    blob = git("rev-parse", REV + ":" + path)
    if git("hash-object", SNAPSHOT / path) != blob:
        raise ValueError(f"Changed snapshot {path}")
    return blob


def check_snapshot():
    """Match every tracked game script, asset and replay file in the archive."""
    rows = git("ls-tree", "-rz", REV, "--", "production", TOOL, "docs/project/worklines/plains_dawn").split(
        "\0"
    )
    files = {}
    for line in rows:
        if line:
            meta, path = line.split("\t", 1)
            files[path] = meta.split()[-1]
    paths = [str(SNAPSHOT / p) for p in files]
    result = (
        subprocess.check_output(
            ["git", "-C", SOURCE, "hash-object", "--no-filters", "--stdin-paths"],
            input=("\n".join(paths) + "\n").encode(),
        )
        .decode()
        .splitlines()
    )
    different = [p for p, got in zip(files, result, strict=True) if got != files[p]]
    if different:
        raise ValueError(f"Rebuild snapshot, source drift: {different[:4]}")
    # Godot creates import caches and editor sidecars. No extra code may
    # participate in script loading or resource lookup.
    extra = [
        str(p.relative_to(SNAPSHOT))
        for p in (SNAPSHOT / "production").rglob("*")
        if ".godot" not in p.parts
        and p.suffix in {".gd", ".tres", ".tscn", ".gdshader", ".json"}
        and p.relative_to(SNAPSHOT).as_posix() not in files
    ]
    if extra:
        raise ValueError(f"Unexpected production files {extra[:4]}")
    return {
        "commit": REV,
        "tracked_files": len(files),
        "production_tree": git("rev-parse", REV + ":production"),
    }


def fingerprint(rows):
    normalized = [{k: v for k, v in row.items() if k != "view"} for row in rows]
    return hashlib.sha256(json.dumps(normalized, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def inputs(key, spans, hud):
    verified(PLAN)
    base = {"horizon": "through", "q06home": "q06"}.get(key, key)
    job = next(j for j in read(SNAPSHOT / PLAN) if j["key"] == base)
    path = f"{TOOL}/{job['input']}"
    source = SNAPSHOT / path
    raw = read(source)
    if isinstance(raw, dict):
        if raw["entry"] != job["entry"]:
            raise ValueError("Entry mismatch")
        raw = raw["keys"]
    if sha(source) != job["keys_sha256"] or sum(k[0] for k in raw) != job["ticks"]:
        raise ValueError("Wrong key stream")
    if key == "horizon":
        # Same P01 route, release right on the floating platform. The only
        # addition is an idle input. Reference from an independent headless run.
        if sum(s[0] for s in raw[:13]) != 772 or raw[13] != [137, "R"]:
            raise ValueError("Recheck the P01 edge")
        raw = raw[:13] + [[34, "R"], [390, ""]]
        job = {
            "key": key,
            "input": job["input"],
            "keys_sha256": job["keys_sha256"],
            "room": "P01",
            "entry": "wake",
            "flags": [],
            "route": "P01",
            "ticks": 1196,
            "recipe": "through t0:806 then 390 ticks idle, video_rush input",
            "gameplay": "f73389ac1a2889e7bbc31302d171790734938f11fb8d9becfb7c84ba3bd67538",
        }
    touch = any(k[1].startswith("@") for k in raw)
    assets = [PLAN, path, f"{TOOL}/sunrise/watch.gd", "production/game/room_play/run.gd"]
    if touch:
        assets.append(f"{TOOL}/p08/capture.gd")
    prev = -1
    for a, b in spans:
        if not (prev <= a < b <= job["ticks"]) or a < 0 or a % 2:
            raise ValueError(f"Invalid span {a}..{b}")
        prev = b
    meta = {
        "commit": REV,
        "input": job,
        "blobs": {p: verified(p) for p in assets},
        "spans": spans,
        "hud": hud,
        "touch": touch,
        "seed": 86,
        "physics_hz": 60,
        "fps": 30,
        "size": [1920, 1080],
        "scripted": True,
    }
    if key == "q15":
        # Let Movie Maker release the final native sound players before exit.
        # The extra clock ticks follow replay.finish(), outside the game trace.
        meta["audio_release_ticks"] = 12
    if key == "q06home":
        # The original offline recording keeps the *entire* 2,160-tick PCM.
        # Extra pictures may reuse it only with byte-identical gameplay traces.
        meta["pcm_from"] = "q06"
    return meta, raw


def prepare(d, meta, raw):
    d.mkdir(parents=True)
    (d / "frames").mkdir()
    write(d / "input.keys", raw)
    write(d / "take.json", meta)
    write(d / "schedule.json", {"clips": meta["spans"], "samples": {}, "maps": {}})
    job = meta["input"]
    source_gd = SNAPSHOT / TOOL / "sunrise/watch.gd"
    main, host = "res://game/room_play/run.gd", "stage"
    args = [job["room"], job["entry"], d / "input.keys", d / "trace.json", "world", "capture", *job["flags"]]
    if meta["touch"]:
        main, host = str(SNAPSHOT / TOOL / "p08/capture.gd"), "host"
        args = [d / "input.keys", d / "trace.json", "", job["room"], job["entry"], "", ""]
    ui = "" if meta["hud"] else f'\n\t{host}.get_node("PlayHud").visible = false'
    # This only hides the noninteractive status overlay for selected takes.
    # Room effects, aiming, physics, enemies, buttons and camera stay untouched.
    (d / "bridge.gd").write_text(f"""extends {json.dumps(main)}
func _start() -> void:
\tsuper._start()
\tif not {host} or not {host}.active or not record: return
\trecord.process_mode = Node.PROCESS_MODE_ALWAYS{ui}
\tvar observer = preload({json.dumps(str(source_gd))}).new()
\t{host}.add_child(observer)
\tobserver.attach({host})
""")
    if tail := meta.get("audio_release_ticks"):
        # The stock runner in server mode first commits the full trace,
        # disconnects its sensors and frees the scene, then invokes _poll.
        # End there after the audio thread has had time to drop its handles.
        with (d / "bridge.gd").open("a") as bridge:
            bridge.write(f"""
\tserver = "trailer audio tail"

func _poll() -> void:
\tRenderingServer.render_loop_enabled = false
\tfor i in range({tail}):
\t\tawait process_frame
\tquit()
""")
    audio = ["--audio-driver", "Dummy"] if "pcm_from" in meta else ["--write-movie", d / "audio-clock.avi"]
    return [
        "godot",
        "--fixed-fps",
        "60",
        "--resolution",
        "1920x1080",
        "--path",
        SNAPSHOT / "production",
        "--display-driver",
        "x11",
        "--rendering-driver",
        "opengl3",
        "--disable-vsync",
        *audio,
        "--script",
        d / "bridge.gd",
        "--",
        *args,
    ]


def verify(d, meta):
    job = meta["input"]
    rows = read(d / "trace.json")
    if len(rows) != job["ticks"] or fingerprint(rows) != job["gameplay"]:
        raise ValueError(f"Gameplay changed in {d}")
    if any(row["t"] != i or row["view"] != "formal" or row.get("error") for i, row in enumerate(rows)):
        raise ValueError(f"Not the production view in {d}")
    files = [d / "frames" / f"{t:06d}.jpg" for a, b in meta["spans"] for t in range(a, b, 2)]
    if set(files) != set((d / "frames").glob("*.jpg")):
        raise ValueError(f"Frame sequence differs in {d}")
    for p in files:
        with Image.open(p) as im:
            if im.size != (1920, 1080):
                raise ValueError((p, im.size))
            im.verify()
    wav = d / "sfx.wav"
    with wave.open(str(wav)) as w:
        samples = w.getnframes()
        if (w.getnchannels(), w.getframerate(), w.getsampwidth()) != (2, 48000, 2):
            raise ValueError(f"Unexpected PCM in {d}")
        expected = len(rows) + meta.get("audio_release_ticks", 0)
        if not 0 <= samples - expected * 800 <= 1600:
            raise ValueError(f"Missing PCM in {d}")
    files.extend(d / n for n in ("trace.json", "sfx.wav", "input.keys", "bridge.gd", "take.json"))
    return {
        "gameplay": job["gameplay"],
        "frames": len(files) - 5,
        "samples": samples,
        "sha256": {str(p.relative_to(d)): sha(p) for p in files},
    }


def record(key, spans, hud=False, name=None):
    meta, raw = inputs(key, spans, hud)
    d = OUT / (name or key)
    report = d / "report.json"
    if d.exists():
        if read(d / "take.json") == meta and report.exists() and verify(d, meta) == read(report):
            print("Verified cached take", d.name)
            return
        raise FileExistsError(f"Keep partial take in {d}, supply a fresh --name")
    cmd = list(map(str, prepare(d, meta, raw)))
    env = dict(os.environ, DAWN22_DIR=str(d), LIBGL_ALWAYS_SOFTWARE="1", GODOT_SILENCE_ROOT_WARNING="1")
    for var in ("HOME", "XDG_CONFIG_HOME", "XDG_DATA_HOME"):
        (d / var).mkdir()
        env[var] = str(d / var)
    write(d / "cmd.json", cmd)
    start = time.monotonic()
    print("Recording", key, spans, flush=True)
    with (d / "godot.log").open("wb") as f:
        subprocess.run(cmd, cwd=SNAPSHOT, stdout=f, stderr=subprocess.STDOUT, env=env, check=True)
    log = (d / "godot.log").read_text()
    reuse = meta.get("pcm_from")
    if "ERROR:" in log or (not reuse and "Movie Maker mode enabled" not in log) or "4.7.2." not in log:
        raise RuntimeError(f"Check {d}/godot.log")
    movie = d / "audio-clock.avi"
    if reuse:
        original = OUT / reuse
        if (
            sha(original / "trace.json") != sha(d / "trace.json")
            or sha(original / "sfx.wav") != read(original / "report.json")["sha256"]["sfx.wav"]
        ):
            raise ValueError("The extended shot does not match the original recording")
        shutil.copyfile(original / "sfx.wav", d / "sfx.wav")
    else:
        subprocess.run(
            ["ffmpeg", "-v", "error", "-nostdin", "-i", movie, "-map", "0:a", "-c", "copy", d / "sfx.wav"],
            check=True,
        )
    result = verify(d, meta)
    write(report, result)
    if movie.exists():
        movie.unlink()  # Only the redundant MJPEG clock, after verifying the retained material.
    print("OK", key, result["frames"], "frames,", round(time.monotonic() - start, 2), "s", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("key")
    ap.add_argument("spans", nargs="+", help="half-open range of 60 Hz physics ticks, e.g. 120:240")
    ap.add_argument("--hud", action="store_true")
    ap.add_argument("--name")
    a = ap.parse_args()
    record(a.key, [list(map(int, r.split(":"))) for r in a.spans], a.hud, a.name)
