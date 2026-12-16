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
