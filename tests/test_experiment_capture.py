import pytest

from video_rush import footage
from video_rush.common import sha


def test_experiment_capture_binds_driver_and_media(tmp_path, monkeypatch):
    monkeypatch.setattr(footage, 'ROOT', tmp_path)
    monkeypatch.setattr(footage, 'git', lambda repo, *args: 'a' * 40)
    folder = tmp_path / 'build/recordings'
    folder.mkdir(parents=True)
    source = folder / 'atlas.png'
    from PIL import Image
    Image.new('RGB', (80, 45)).save(source)
    item = dict(id='frame', capture='atlas.png', origin='experiment_capture',
                sha256=sha(source), commit='b' * 40, path='experiments/render.gd',
                producer_blob='a' * 40)

    def collect(**changes):
        return footage.collect(tmp_path, dict(repository='fixture/game',
                               assets=[item | changes]), tmp_path/'out')

    result = collect()[0]
    assert result['sha256'] == sha(tmp_path / 'out/frame.png')
    assert result['source_url'].endswith('/experiments/render.gd')
    for invalid in [dict(capture='../atlas.png'), dict(id='../escape'),
                    dict(sha256='0' * 64), dict(producer_blob='0' * 40)]:
        with pytest.raises(ValueError):
            collect(**invalid)
