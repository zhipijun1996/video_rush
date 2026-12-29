"""Windchime Plains. Run python -m tools.ep019_job --record after setup."""

import argparse
import shutil
from pathlib import Path

from tools import ep019_capture as cap
from tools.ep019_titles import (
    CACHE,
    FONTS,
    EndTitle,
    boss_poster,
    fonts,
    portrait,
    poster,
)
from video_rush.common import ROOT, read, sha, write
from video_rush.gameplay import validate_gameplay
from video_rush.posting_policy import require_public_copy
from video_rush.trailer import encode_shot, mux, score, timeline

PROJECT = ROOT / "episodes/ep019.json"
OUT = ROOT / "build/episodes/ep019"


def verify_take(name, job):
    take = cap.OUT / name
    meta, raw = cap.inputs(name, job["captures"][name], name in job["hud"])
    if meta.get("pcm_from") and sha(cap.OUT / meta["pcm_from"] / "trace.json") != sha(take / "trace.json"):
        raise ValueError("Reused audio needs the original replay")
    if meta != read(take / "take.json") or raw != read(take / "input.keys"):
        raise ValueError(f"Unexpected recorded recipe {name}")
    if read(take / "report.json") != cap.verify(take, meta):
        raise ValueError(f"Changed recording {name}")
    return read(take / "trace.json")


def encode(c, out):
    title = c.get("overlay") == "title"
    return encode_shot(
        cap.OUT / c["take"],
        c,
        out / "cuts",
        EndTitle() if title else None,
        sha(ROOT / "tools/ep019_titles.py") if title else "1",
    )


def timed(seconds):
    ms = round(seconds * 1000)
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def check_beats(clips, traces):
    """Require the actual events the trailer promises, within the delivered cuts."""
    seen = {}
    for c in clips:
        rows = traces[c["take"]][c["tick"] : c["until"]]
        seen.setdefault(c["take"], []).extend(rows)
        c["events"] = [
            {
                "tick": row["t"],
                "at": round(c["timeline_start"] + (row["t"] - c["tick"]) / 60, 4),
                "name": event,
            }
            for row in rows
            for event in row["events"]
        ]

    def events(take, name):
        return [r["t"] for r in seen[take] if name in r["events"]]

    def changed(take, key):
        return seen[take][0][key] < seen[take][-1][key]

    boss = seen["q22"]
    rings = sorted({r["hook"] for r in seen["climb10"] if r["hook"]})
    checks = {
        "gun_picked_up": changed("through", "gun"),
        "first_shot_lifts_player": any(
            "shot" in r["events"] and r["vy"] < 0 for r in seen["through"] if r["room"] == "P01"
        ),
        "two_bridge_routes": all({row["room"] for row in seen[key]} == {"P04"} for key in ("q04", "under04"))
        and min(r["y"] for r in seen["q04"]) < min(r["y"] for r in seen["under04"]),
        "treasure_reward": changed("q17", "coins"),
        "nest_and_reward": any(r["ferry"] == "home" for r in seen["q06home"]) and changed("q06home", "coins"),
        "pulse_hits_bell": bool(events("q18", "bell_skill")),
        "guardian_dodge": bool(events("q21", "jump"))
        and min(r["hp"] for r in seen["q21"]) == seen["q21"][0]["hp"],
        "two_distinct_hooks": len(rings) == 2,
        "three_boss_phases": [
            next(r["boss"]["phase"] for r in boss if r["t"] == c["tick"]) for c in clips if c["take"] == "q22"
        ]
        == [1, 2, 3],
        "no_boss_defeat": all(r["boss"]["hp"] > 0 and not r["boss"]["defeated"] for r in boss),
    }
    missing = [name for name, ok in checks.items() if not ok]
    if missing:
        raise ValueError(f"Recheck action in picture edit: {missing}")
    return {"checks": checks, "hook_targets": rings, "boss_hp_at_cut": boss[-1]["boss"]["hp"]}


def materials(job, clips, out):
    md = [
        "# 失序之钟 · 风铃平原",
        "",
        "无口播。原速实机，保留动作声，使用区域探索曲与战斗曲。",
        "",
        "| 时间 | 房间 | 画面 |",
        "|---|---|---|",
    ]
    md.extend(f"| {timed(c['timeline_start'])[3:8]} | {c['room']} | {c['beat']} |" for c in clips)
    (out / "script.md").write_text("\n".join(md) + "\n")
    c = clips[-1]
    (out / "subtitles.srt").write_text(
        f"1\n{timed(c['timeline_start'] + 1.24)} --> {timed(c['timeline_end'] - 0.6)}\n失序之钟 · 风铃平原\n"
    )
    title = "枪口朝下，起飞！风铃平原实机预告"
    other = "这把枪最顺手的用法，居然是赶路！"
    suffix = f" | 【失序之钟】独游折腾记 ep{job['public_episode']}【B站AI创造公开赛】"
    desc = """捡到一把枪，你会先打怪，还是先朝脚下开一枪？

《失序之钟》是我一个人用 Godot 和 AI 在做的类银河恶魔城游戏。我最喜欢那种一连串操作刚好接上、一口气跳过整段难关的爽感。于是，我把枪做成了赶路的工具。朝下开火，靠反冲跳上高台，半空中再接个钩索，落地之前还能拐个弯。

这次带大家逛逛刚做好的风铃平原。走到 00:14 这座桥，你会贴着刺轮往上跳，还是干脆翻下去，看看桥底通到哪儿？

想听听大家的建议！哪一段让你最想自己上手试试？有没有哪一跳看不清落脚点，或者落地后不知道该往哪走？欢迎在评论区带个时间戳，我挨个回去看。

开发中试玩版实机录制，使用自动操作回放、分段剪辑和局部放大。部分镜头隐藏了状态栏，含获得新能力后回访的画面。游戏开发和视频制作使用了 AI。配乐《Where the Path Bends》和《Across the Wooden Sails》由我用 Gemini 生成。

#B站AI创造公开赛# #失序之钟# #独立游戏# #类银河恶魔城# #Godot#"""
    require_public_copy(title, other, suffix, desc)
    copy = f"""# B站投稿资料

## 推荐标题

{title + suffix}

## 备选标题

{other + suffix}

## 简介（可复制）

{desc}

## 分区和标签

游戏 / 单机游戏

B站AI创造公开赛、失序之钟、独立游戏、类银河恶魔城、平台跳跃、国产独立游戏、游戏开发、Godot、实机演示
"""
    (out / "bilibili.md").write_text(copy)
    (out / "phone-review.md").write_text("""# 手机审片清单

- 开头不看简介，能否看出主角是用后坐力登高？
- 在手机上能否追得上主角，尤其是刺轮和三座平台？
- 铃声、雏鸟和枪声能否听清，战斗切入是否自然？
- 最想亲手试哪一段？最后的游戏名字有足够时间看清吗？

手机观看感受留给本人和观众判断。作者已确认两首配乐由本人用 Gemini 生成，可用于本片的 B 站投稿。活动资格由平台判定。
""")


def make_sources(job, snapshot, clips, prints, sounds, out):
    evidence = out / "evidence"
    evidence.mkdir(exist_ok=True)
    takes = {}
    records = []
    for key in sorted({s["take"] for s in clips}):
        d = cap.OUT / key
        for name in ["take.json", "input.keys", "report.json", "trace.json", "bridge.gd", "schedule.json"]:
            dest = evidence / f"{key}-{name}"
            shutil.copyfile(d / name, dest)
            records.append(dest)
        meta = read(d / "take.json")
        takes[key] = {
            "input": meta["input"]["input"],
            "flags": meta["input"]["flags"],
            "hud": meta["hud"],
            "recipe": f"evidence/{key}-take.json",
            "gameplay_sha256": meta["input"]["gameplay"],
            "original_frames_and_pcm": f"evidence/{key}-report.json",
            "engine_display": next(
                line for line in (d / "godot.log").read_text().splitlines() if "Godot Engine" in line
            ),
        }
    art = {
        "cover": "q22 @1298, one frame cropped below the HUD and lettered",
        "cover-sunrise": "through @754, actual game frame, editorial crop, clock and lettering",
        "poster": "q22 @1298, vertical crop and lettering",
        "title": "horizon, same P01 keys through tick 805 then 390 ticks idle, original title animation",
    }
    sound_refs = {
        k: {
            "path": "production/" + job["sounds"][k],
            "sha256": sha(p),
            "blob": cap.verified("production/" + job["sounds"][k]),
        }
        for k, p in sounds.items()
    }
    proof_paths = [
        "production/assets/audio/bgm/provenance.json",
        "production/rooms/plains/audio/README.md",
        "config/audio_director/ambience/sources.json",
        "assets/audio/ambience_v1/manifest.json",
        "docs/project/worklines/plains_dawn/scope.md",
    ]
    rights = {
        "footage": "Developer's own game, fresh native Godot recordings. No third-party gameplay.",
        "score": "On 2026-12-29 the creator confirmed generating both tracks with Gemini and authorized their use in this trailer on Bilibili. This declaration supplements the game asset record. No standalone redistribution rights inferred.",
        "air_chime": "Source ledger lists CC0-1.0. Production duplicates the plains A assets.",
        "gust": "Project-synthesized CC0-1.0 effect from rooms/plains/audio.",
        "fonts": {
            p: {
                "sha256": h,
                "license": "SIL OFL 1.1",
                "url": "https://raw.githubusercontent.com/google/fonts/main/ofl/" + p,
            }
            for p, h in FONTS.values()
        },
    }
    for p, _ in FONTS.values():
        filename = p.split("/")[0] + ".OFL"
        shutil.copyfile(CACHE / "fonts" / filename, evidence / filename)
        records.append(evidence / filename)
    proof_docs = {p: cap.git("rev-parse", cap.REV + ":" + p) for p in proof_paths}
    for p in proof_paths:
        if p.startswith(("production/", "docs/")):
            shutil.copyfile(cap.SNAPSHOT / p, evidence / Path(p).name)
            records.append(evidence / Path(p).name)
    files = [
        *sorted(records),
        *(
            out / p
            for p in (
                "cover.png",
                "cover-sunrise.png",
                "poster.jpg",
                "mix.wav",
                "mix.json",
                "script.json",
                "script.md",
                "phone-review.md",
                "storyboard.json",
                "subtitles.srt",
                "bilibili.md",
                "pictures.ffconcat",
            )
        ),
    ]
    stages = [
        {
            "take": c["take"],
            "room": c["room"],
            "native_ticks": [c["tick"], c["until"]],
            "delivered_recording": str(p.relative_to(out)),
            "movie_sha256": sha(p),
        }
        for c, p in zip(clips, prints)
    ]
    return {
        "mode": job["mode"],
        "repository": job["project"],
        "commit": job["commit"],
        "pr": job["pr"],
        "evidence_url": f"https://github.com/{job['project']}/pull/{job['pr']}",
        "snapshot": snapshot,
        "seed": 86,
        "physics": 60,
        "fps": 30,
        "scripted": True,
        "narration": False,
        "captures": stages,
        "recordings": takes,
        "art": art,
        "sounds": sound_refs,
        "documents": proof_docs,
        "rights": rights,
        "proof": {str(p.relative_to(out)): sha(p) for p in files},
        "limitations": [
            "Fresh automated excerpts in the production unified playtest, not a continuous human run.",
            "W / D / H use only official memory-session revisit flags. No physics edits.",
            "P15 replays the complete original route. The clock runs for 12 extra ticks after the scene is freed to release audio resources. Two full and two shortened Movie Maker takes with shutdown errors are excluded.",
            "No claim about campaign release, playable build availability, independent legal review or audience response.",
        ],
    }


def build(job, out, record=False, warm=False):
    if job["commit"] != cap.REV:
        raise ValueError("Update route references for the requested game version")
    fonts()
    snapshot = cap.check_snapshot()
    out.mkdir(exist_ok=True, parents=True)
    clips = timeline(job["shots"])
    traces = {}
    prints = []
    for c in clips:
        key = c["take"]
        if key not in traces:
            if record:
                cap.record(key, job["captures"][key], key in job["hud"])
            if warm and not (cap.OUT / key / "report.json").exists():
                continue
            traces[key] = verify_take(key, job)
        rows = traces[key][c["tick"] : c["until"]]
        if len(rows) != 2 * c["frames"] or any(
            row["room"] != rows[0]["room"] or row["crossing"] or row["hp"] <= 0 for row in rows
        ):
            raise ValueError(f"Unexpected transfer or death {key} {c['tick']}")
        c["room"] = rows[0]["room"]
        prints.append(encode(c, out))
    if warm:
        print("Ready", len(prints), "of", len(clips))
        return
    action_evidence = check_beats(clips, traces)
    write(out / "script.json", job)
    write(out / "storyboard.json", clips)
    materials(job, clips, out)
    poster(cap.OUT / "through/frames/000754.jpg", out / "cover-sunrise.png")
    boss_poster(cap.OUT / "q22/frames/001298.jpg", out / "cover.png")
    portrait(cap.OUT / "q22/frames/001298.jpg", out / "poster.jpg")
    sounds = {key: cap.SNAPSHOT / "production" / path for key, path in job["sounds"].items()}
    mix = score(out, clips, cap.OUT, sounds, job["cues"])
    mux(out, clips, prints, mix, job["gain_db"])
    sources = make_sources(job, snapshot, clips, prints, sounds, out)
    sources["actions"] = action_evidence
    write(out / "sources.json", sources)
    result = validate_gameplay(out)
    if not result["technical"]["passed"]:
        raise ValueError(result["technical"]["checks"])
    print(result["technical"]["master"], "\n", out / "final.mp4")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--record", action="store_true", help="Capture missing shots in the prepared X11 session"
    )
    parser.add_argument("--warm", action="store_true", help="Encode available takes only, without delivery")
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    build(read(PROJECT), args.out.resolve(), args.record, args.warm)
