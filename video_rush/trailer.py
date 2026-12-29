"""Frame-accurate montage of 60 Hz Godot follow captures. No narration/TTS."""

from __future__ import annotations

import inspect
import re
import subprocess
import wave

import numpy as np
from PIL import Image

from .common import digest, probe, read, run, sha, write

FPS = 30
RATE = 48000
SPF = RATE // FPS
SAMPLES_PER_TICK = RATE // 60


def timeline(shots):
    """Use half-open native ticks throughout. No implicit speed changes."""
    result = []
    start = 0
    for i, shot in enumerate(shots):
        end, t = shot["end"], shot["tick"]
        if type(t) is not int or t < 0 or t % 2 or type(end) is not int or end <= start:
            raise ValueError(f"Bad frame or tick for shot {i}")
        result.append(
            dict(
                shot,
                index=i,
                start=start,
                frames=end - start,
                timeline_start=start / FPS,
                timeline_end=end / FPS,
                until=t + 2 * (end - start),
                speed=1,
            )
        )
        start = end
    if not result:
        raise ValueError("No shots")
    return result


def read_pcm(path, tick, frames):
    # Movie Maker includes a setup frame. In the pinned replay both the
    # first shot and first jump transients occur one audio block after tick.
    with wave.open(str(path), "rb") as w:
        if (w.getframerate(), w.getnchannels(), w.getsampwidth()) != (RATE, 2, 2):
            raise ValueError("Expected stereo 48 kHz 16-bit PCM")
        w.setpos((tick + 1) * SAMPLES_PER_TICK)
        b = w.readframes(SPF * frames)
    if len(b) != 4 * SPF * frames:
        raise ValueError("Truncated native sound")
    return b


def shot_files(take, clip):
    report = read(take / "report.json")
    files = [take / "frames" / f"{i:06d}.jpg" for i in range(clip["tick"], clip["until"], 2)]
    for path in [*files, take / "trace.json", take / "take.json", take / "sfx.wav"]:
        if sha(path) != report["sha256"].get(path.relative_to(take).as_posix()):
            raise ValueError(f"Missing or changed shot source {path}")
    return files


def frames_for(clip, files, overlay):
    zoom_a, zoom_b = clip.get("zoom", (1.0, 1.0))
    if min(zoom_a, zoom_b) < 1 or max(zoom_a, zoom_b) > 1.5:
        raise ValueError("Invalid framing")
    for j, path in enumerate(files):
        with Image.open(path) as original:
            if original.size != (1920, 1080):
                raise ValueError("Expected a full-resolution frame")
            im = original.convert("RGB")
        u = j / max(1, len(files) - 1)
        z = zoom_a + (zoom_b - zoom_a) * (0.5 - 0.5 * np.cos(np.pi * u))
        if z != 1:
            # Fractional edges avoid a one-pixel jump each time a crop rounds.
            x, y = clip.get("center", [0.5, 0.5])
            w, h = 1920 / z, 1080 / z
            left, top = (1920 - w) * x, (1080 - h) * y
            im = im.resize(im.size, Image.Resampling.BICUBIC, (left, top, left + w, top + h))
        if overlay:
            im = overlay(im, j / FPS)
        if clip.get("fade_out") and len(files) - j <= clip["fade_out"]:
            f = (len(files) - j - 1) / clip["fade_out"]
            im = im.point(lambda v, f=f: v * (0.5 - 0.5 * np.cos(np.pi * f)))
        yield im


def encode_shot(take, clip, folder, overlay=None, revision="1"):
    """One lossy video encode. Master remuxes the verified picture packets."""
    folder.mkdir(exist_ok=True, parents=True)
    src = shot_files(take, clip)
    wav = take / "sfx.wav"
    audio = read_pcm(wav, clip["tick"], clip["frames"])
    target = folder / f"{clip['index']:02d}-{clip['take']}.mov"
    receipt = target.with_suffix(".json")
    image_plan = {k: v for k, v in clip.items() if k not in ("sfx", "beat")}
    key = digest(
        {
            "shot": image_plan,
            "source": sha(take / "report.json"),
            "renderer": [inspect.getsource(fn) for fn in (encode_shot, frames_for, read_pcm)],
            "revision": revision,
        }
    )
    if target.is_file() and receipt.exists():
        check = read(receipt)
        if check["input"] == key and check["sha256"] == sha(target):
            return target
    # The work print retains the exact synchronous stereo PCM before the score.
    raw = target.with_suffix(".pcm")
    raw.write_bytes(audio)
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-nostdin",
        "-y",
        "-filter_threads",
        "1",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s:v",
        "1920x1080",
        "-framerate",
        "30",
        "-i",
        "pipe:0",
        "-f",
        "s16le",
        "-ar",
        str(RATE),
        "-ac",
        "2",
        "-i",
        raw,
        "-vf",
        "scale=in_range=full:out_range=tv:out_color_matrix=bt709:flags=accurate_rnd+bilinear,format=yuv420p,setsar=1",
        "-colorspace",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-color_range",
        "tv",
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-profile:v",
        "high",
        "-level:v",
        "4.1",
        "-threads",
        "3",
        "-crf",
        "17",
        "-maxrate",
        "11M",
        "-bufsize",
        "19M",
        "-g",
        "60",
        "-video_track_timescale",
        "90000",
        "-c:a",
        "pcm_s16le",
        target,
    ]
    print("Encode", target.name, clip["frames"], flush=True)
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        try:
            for frame in frames_for(clip, src, overlay):
                proc.stdin.write(frame.tobytes())
        finally:
            proc.stdin.close()
        if proc.wait():
            raise RuntimeError(f"Failed encode: {target}")
    info = probe(target)["streams"]
    if int(info[0]["nb_frames"]) != clip["frames"] or int(info[1]["nb_frames"]) != clip["frames"] * SPF:
        raise ValueError("Work print frame or PCM length mismatch")
    raw.unlink()
    write(receipt, {"input": key, "sha256": sha(target)})
    return target


def signal(path, start=0, duration=None):
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-i", path, "-ss", str(start)]
    if duration is not None:
        cmd += ["-t", str(duration)]
    cmd += ["-map", "0:a:0", "-f", "f32le", "-ar", str(RATE), "-ac", "2", "-"]
    return np.frombuffer(subprocess.check_output(cmd), "<f4").reshape(-1, 2)


def ramp(x, start, end):
    for edge, n in [(x, round(start * RATE)), (x[::-1], round(end * RATE))]:
        if n:
            n = min(len(x), n)
            edge[:n] *= (0.5 - 0.5 * np.cos(np.linspace(0, np.pi, n)))[:, None]


def gain(db):
    return 10 ** (db / 20)


def stats(x):
    return {
        "peak": round(float(20 * np.log10(max(1e-8, np.max(np.abs(x))))), 2),
        "rms": round(float(10 * np.log10(max(1e-12, np.mean(x**2)))), 2),
    }


def score(out, clips, takes, sounds, cues):
    """Mix continuous music and air with genuine contact sounds at their native timestamps."""
    n = clips[-1]["end"] * SPF
    direct = np.zeros((n, 2), np.float32)
    music = np.zeros_like(direct)
    room = np.zeros_like(direct)
    meters = []
    for c in clips:
        b = read_pcm(takes / c["take"] / "sfx.wav", c["tick"], c["frames"])
        dry = np.frombuffer(b, "<i2").reshape(-1, 2).astype(np.float32) / 32768
        ramp(dry, 0.012, 0.026)
        meters.append({"index": c["index"], "dry": stats(dry), "gain_db": c.get("sfx", 0)})
        direct[c["start"] * SPF : c["end"] * SPF] = dry * gain(c.get("sfx", 0))
    for cue in cues:
        i = round(cue["at"] * RATE)
        size = min(n - i, round(cue.get("seconds", n / RATE) * RATE))
        if i < 0 or size <= 0:
            raise ValueError("Score cue outside timeline")
        x = signal(sounds[cue["id"]], cue.get("in", 0), size / RATE).copy()[:size]
        if cue.get("loop") and len(x) < size:
            x = np.tile(x, (size // len(x) + 1, 1))[:size]
        if "seconds" in cue and len(x) < size - 2:
            raise ValueError(f"Short sound: {cue['id']}")
        ramp(x, *cue.get("fade", [0.009, 0.03]))
        x *= gain(cue.get("db", 0))
        bus = music if cue.get("music") else room
        bus[i : i + len(x)] += x
    # Use a single linked stereo envelope. Broad transients dip music by
    # at most 3 dB, with a short look-ahead and a smooth release.
    blocks = np.pad(direct, ((0, -n % 480), (0, 0))).reshape(-1, 480, 2)
    env = np.sqrt(np.mean(blocks**2, axis=(1, 2)))
    env = np.clip((env - 0.018) * 19, 0, 1)
    for k in range(1, len(env)):
        env[k] = max(env[k], env[k - 1] * 0.958)
    for k in range(len(env) - 2, -1, -1):
        env[k] = max(env[k], env[k + 1] * 0.84)
    music *= np.interp(np.arange(n), np.arange(len(env)) * 480, gain(-3 * env))[:, None]
    mix = direct + music + room
    ramp(mix, 0.006, 0.23)
    # Smoothly catch coincident peaks before final mastering. Keep quiet passages linear.
    ceiling = 0.55
    high = np.abs(mix) > ceiling
    mix[high] = np.sign(mix[high]) * (ceiling + 0.34 * np.tanh((np.abs(mix[high]) - ceiling) / 0.34))
    path = out / "mix.wav"
    with wave.open(str(path), "wb") as w:
        w.setparams((2, 2, RATE, 0, "NONE", "not compressed"))
        w.writeframes((mix * 32767).round().astype("<i2").tobytes())
    write(
        out / "mix.json",
        {
            "takes": meters,
            "game": stats(direct),
            "music": stats(music),
            "bed": stats(room),
            "before_master": stats(mix),
            "samples": n,
            "cues": cues,
        },
    )
    return path


def concat_seconds(clip):
    # ffconcat stores each duration in whole microseconds. Quantize the
    # cumulative marks first so rounding cannot accumulate across the edit.
    a = round(clip["start"] * 1_000_000 / FPS)
    b = round(clip["end"] * 1_000_000 / FPS)
    return f"{(b - a) / 1_000_000:.6f}"


def mux(out, clips, files, mix, gain_db):
    if len(files) != len(clips):
        raise ValueError("Missing cut")
    playlist = out / "pictures.ffconcat"
    playlist.write_text(
        "ffconcat version 1.0\n"
        + "".join(
            f"file '{p.relative_to(out)}'\nduration {concat_seconds(c)}\n" for c, p in zip(clips, files)
        )
    )
    run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            playlist,
            "-i",
            mix,
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-c:v",
            "copy",
            "-video_track_timescale",
            "90000",
            "-af",
            f"volume={gain_db}dB,alimiter=limit=0.806:attack=5:release=80:level=false:latency=true",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-ar",
            "48000",
            "-movflags",
            "+faststart",
            out / "final.mp4",
        ],
        log=out / "logs/mux.log",
        timeout=600,
    )


def meters(path):
    """Measure the encoded stream, including possible AAC overshoots."""
    import json

    p = subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-hide_banner",
            "-nostats",
            "-i",
            path,
            "-vn",
            "-af",
            "loudnorm=I=-15:TP=-1.5:LRA=10:print_format=json",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        check=True,
        text=True,
    )
    m, _ = json.JSONDecoder().raw_decode(p.stderr[p.stderr.rindex("{") :])
    return {
        k: float(m[v])
        for k, v in [
            ("integrated_lufs", "input_i"),
            ("true_peak_dbtp", "input_tp"),
            ("range_lu", "input_lra"),
        ]
    }


def decoded_hashes(options):
    result = run(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-xerror",
            "-threads",
            "2",
            *options,
            "-map",
            "0:v:0",
            "-fps_mode",
            "passthrough",
            "-f",
            "framemd5",
            "-",
        ],
        timeout=900,
    )
    return [
        line.rsplit(",", 1)[1].strip() for line in result.splitlines() if line and not line.startswith("#")
    ]


def title_bounds(path, last):
    """Parse the companion SRT and ensure its sole cue stays on the title card."""
    cues = path.read_text().strip().splitlines()
    if len(cues) != 3 or cues[0] != "1" or not cues[2].strip():
        return False
    mark = r"(\d{2}):([0-5]\d):([0-5]\d),(\d{3})"
    cue = re.fullmatch(mark + " --> " + mark, cues[1])
    if not cue:
        return False

    def seconds(h, m, s, ms):
        return 3600 * h + 60 * m + s + ms / 1000

    parts = list(map(int, cue.groups()))
    return last.get("overlay") == "title" and (
        last["timeline_start"] <= seconds(*parts[:4]) < seconds(*parts[4:]) <= last["timeline_end"]
    )


def audit_trailer(out, clips, sources, report):
    """Recheck the master against the retained picture and sound edits."""
    movie = out / "final.mp4"
    a = decoded_hashes(["-i", movie])
    b = decoded_hashes(["-f", "concat", "-safe", "0", "-i", out / "pictures.ffconcat"])
    expected = clips[-1]["end"] * SPF
    mix = signal(out / "mix.wav")
    rendered = signal(movie)
    analysis = meters(movie)
    correlations = []
    for c in clips:
        x, y = c["start"] * SPF, c["end"] * SPF
        i, j = mix[x:y], rendered[x:y]
        if len(i) == len(j) and np.max(np.abs(i)) > 1e-5:
            norm = (np.sum(i * i) * np.sum(j * j)) ** 0.5
            rho = float(np.sum(i * j) / max(norm, 1e-9))
        else:
            rho = 0
        correlations.append(round(rho, 5))
    media = report["technical"]["media"]["streams"]
    with Image.open(out / "cover.png") as im:
        cover_ok = im.size == (1920, 1080) and im.format == "PNG"
        im.verify()
    pts = (
        run(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "packet=pts",
                "-of",
                "csv=p=0",
                movie,
            ]
        )
        .strip()
        .splitlines()
    )
    checks = report["technical"]["checks"]
    checks.update(
        video_pts=media[0]["time_base"] == "1/90000"
        and sorted(map(int, pts)) == [n * (90000 // FPS) for n in range(clips[-1]["end"])],
        subtitle_file_bounds=title_bounds(out / "subtitles.srt", clips[-1]),
        scripted_cuts=all(
            c["take"] == rec["take"]
            and c["room"] == rec["room"]
            and [c["tick"], c["until"]] == rec["native_ticks"]
            and c["speed"] == 1
            and c["frames"] == c["end"] - c["start"]
            for c, rec in zip(clips, sources["captures"], strict=True)
        ),
        exact_frame_count=len(a) == len(b) == clips[-1]["end"],
        same_decoded_frames=a == b,
        same_mix_length=len(mix) == expected and abs(len(rendered) - expected) <= 1024,
        track_sync=min(correlations) > 0.96 and all(abs(float(s["start_time"])) < 0.001 for s in media),
        true_peak=analysis["true_peak_dbtp"] <= -1,
        loudness=-17.5 <= analysis["integrated_lufs"] <= -12.5,
        source_evidence=all(sha(out / p) == value for p, value in sources["proof"].items()),
        picture_order=[r["delivered_recording"] for r in sources["captures"]]
        == [
            s.split("'")[1]
            for s in (out / "pictures.ffconcat").read_text().splitlines()
            if s.startswith("file ")
        ],
        continuous_cut_list=all(
            c["start"] == (clips[k - 1]["end"] if k else 0)
            and c["until"] - c["tick"] == 2 * (c["end"] - c["start"])
            for k, c in enumerate(clips)
        ),
        cover=cover_ok,
    )
    report["technical"].update(
        master=analysis,
        frames=len(a),
        zero_lag_correlations=correlations,
        decoded_pictures_sha256=digest(a),
        passed=all(checks.values()),
    )
    report["sources_sha256"] = sha(out / "sources.json")
    report["mode"] = "gameplay_trailer"
    report["content"]["room_ids"] = sorted({c["room"] for c in clips})
    report["technical"]["audio"]["source_type"] = (
        "native game SFX with editorial game score and ambience, no narration"
    )
    report["content"].pop("random_clear", None)
