"""Small native clock fixtures. The real Godot selection is exercised by ep019."""

import json
import struct
import wave

import pytest

from tools.ep019_capture import fingerprint
from video_rush.common import ROOT
from video_rush.trailer import SPF, read_pcm, timeline


def test_exact_ticks_and_partial_ranges():
    cuts = timeline([{"take": "first", "tick": 122, "end": 83}, {"take": "second", "tick": 1820, "end": 99}])
    assert cuts[0]["until"] == 288
    assert cuts[0]["timeline_end"] == cuts[1]["timeline_start"]
    assert cuts[1]["frames"] == 16
    assert cuts[1]["until"] == 1852
    with pytest.raises(ValueError):
        timeline([{"tick": 1, "end": 90}])
    with pytest.raises(ValueError):
        timeline([{"tick": 10, "end": 90}, {"tick": 16, "end": 90}])


def test_one_tick_movie_maker_offset(tmp_path):
    wav = tmp_path / "sfx.wav"
    with wave.open(str(wav), "wb") as w:
        w.setparams((2, 2, 48000, 0, "NONE", "no compression"))
        for tick in range(7):
            w.writeframes(struct.pack("<hh", tick, -tick) * 800)
    data = read_pcm(wav, 2, 2)
    assert len(data) == 2 * SPF * 4
    assert [struct.unpack_from("<hh", data, 800 * 4 * i) for i in range(4)] == [
        (3, -3),
        (4, -4),
        (5, -5),
        (6, -6),
    ]
    with pytest.raises(ValueError):
        read_pcm(wav, 4, 2)


def test_actions_change_gameplay_fingerprint():
    ordinary = [{"t": 0, "x": 100, "view": "formal", "hp": 5}]
    assert fingerprint(ordinary) == fingerprint([{"t": 0, "hp": 5, "x": 100, "view": "geometry"}])
    assert fingerprint(ordinary) != fingerprint([{"t": 0, "hp": 4, "x": 100, "view": "formal"}])


def test_plains_timeline_uses_captured_ticks_exactly_once():
    spec = json.loads((ROOT / "episodes/ep019.json").read_text())
    clips = timeline(spec["shots"])
    seen = set()
    for clip in clips:
        assert any(
            start <= clip["tick"] < clip["until"] <= end for start, end in spec["captures"][clip["take"]]
        )
        ticks = {(clip["take"], t) for t in range(clip["tick"], clip["until"], 2)}
        assert not ticks.intersection(seen)
        seen.update(ticks)
    assert len(seen) == clips[-1]["end"]
    assert spec["on_screen_only"] and clips[-1]["overlay"] == "title"
    assert all(cue["id"] in spec["sounds"] and cue["at"] < clips[-1]["timeline_end"] for cue in spec["cues"])


def test_only_title_cue_inside_last_shot(tmp_path):
    from tools.ep019_job import timed
    from video_rush.trailer import title_bounds

    end_card = {"overlay": "title", "timeline_start": 62.86, "timeline_end": 68.733}
    path = tmp_path / "subtitles.srt"
    for start, end, wanted in [(64, 68.134, True), (60, 67, False), (66, 69, False), (65, 63, False)]:
        path.write_text(f"1\n{timed(start)} --> {timed(end)}\n失序之钟\n")
        assert title_bounds(path, end_card) == wanted
    path.write_text("1\n01:63:00,111 --> 01:04:00,000\n错误格式\n")
    assert not title_bounds(path, end_card)


def test_trailer_phone_budget_and_unverified_delivery(tmp_path):
    from tools.trailer_delivery import LIMIT, delivery, preview_rate
    from video_rush.common import sha, write

    duration = 2062 / 30
    assert 700 < preview_rate(duration) < 800
    assert (preview_rate(duration) + 96) * duration * 1000 / 8 < LIMIT
    with pytest.raises(ValueError):
        preview_rate(180)
    tmp_path.joinpath("final.mp4").touch()
    write(
        tmp_path / "report.json", {"technical": {"passed": True}, "movie_sha256": sha(tmp_path / "final.mp4")}
    )
    write(tmp_path / "sources.json", {"mode": "gameplay_trailer"})
    with pytest.raises(ValueError, match="revalidate"):
        delivery(tmp_path)


def test_concat_does_not_round_each_shot_independently():
    from decimal import Decimal

    from video_rush.trailer import concat_seconds

    spec = json.loads((ROOT / "episodes/ep019.json").read_text())
    elapsed = Decimal(0)
    for c in timeline(spec["shots"]):
        elapsed += Decimal(concat_seconds(c))
        assert round(elapsed * 90_000) == c["end"] * 3000
