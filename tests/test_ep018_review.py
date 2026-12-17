import pytest
from tools.ep018_silent_take import check


def test_only_complete_route_with_exit_only_resource_error(tmp_path):
    success='AFTERWIND high ok=true t=2075 flags=15 seeds=1 shots=8 hits=2 falls=0 dead=1\n'
    error='ERROR: 10 resources still in use at exit (run with --verbose for details).\n'
    for n in range(1,1038):
        (tmp_path/f'{n:05d}.jpg').touch()
    for invalid in [success, error+success, success+error+'ERROR: scene', error]:
        (tmp_path/'log').write_text(invalid)
        with pytest.raises(ValueError):
            check(tmp_path)
    (tmp_path/'log').write_text(success+error)
    check(tmp_path)
    (tmp_path/'00333.jpg').unlink()
    with pytest.raises(ValueError):
        check(tmp_path)


def test_ep17_approved_read_and_map():
    from tools.ep018_mind import JOB, ROOT, read, mind
    from video_rush.animation import tracks
    episode = read(JOB)
    approved = (ROOT/'docs/ep018-r4-script.md').read_text().split('## 00:00')[1]
    lines = [line for line in approved.splitlines()[1:] if line and not line.startswith('#')]
    spoken = [s['narration'].replace('六点三','6.3').replace('V 四十六','V46')
              for s in episode['shots']]
    assert spoken == lines
    assert episode['target_duration'][1] == 120
    assert episode['music_asset']['source_path'].endswith('/the_kindred_hearth.mp3')
    for shot in episode['shots']:
        if shot.get('presentation') == 'animated_diagram':
            asset = mind(int(shot['id'][1:]))
            assert [asset['id']] == shot['assets']
            assert tracks(asset['graphic'])
