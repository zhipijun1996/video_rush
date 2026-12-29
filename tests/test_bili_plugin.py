import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT/'plugins/bilibili-publisher/skills/bilibili-publish/scripts'


@pytest.fixture
def plugin(monkeypatch, tmp_path):
    monkeypatch.syspath_prepend(str(SCRIPTS))
    import bili
    monkeypatch.setattr(bili, 'HOME', tmp_path)
    monkeypatch.setattr(bili, 'account', lambda: 123)
    monkeypatch.setattr(bili, 'cli', lambda: ['mock-biliup'])
    monkeypatch.setattr(bili.time, 'sleep', lambda n: None)
    return bili


def test_policy_matches_repo():
    assert (ROOT/'video_rush/posting_policy.py').read_bytes() == (SCRIPTS/'posting_policy.py').read_bytes()


def test_empty_pending(plugin, monkeypatch):
    monkeypatch.setattr(plugin, 'get', lambda *args, **kwargs: {'page':{'count':0},'arc_audits':None})
    assert plugin.archives(123, pending=True)==[]
    with pytest.raises(ValueError):
        plugin.archives(124)


def test_beijing(plugin):
    assert plugin.schedule('now')==0
    assert plugin.schedule('2099-01-01 18:00')==4070944800
    with pytest.raises(ValueError):
        plugin.schedule('2020-01-01 18:00')


@pytest.fixture
def plan(plugin, tmp_path, monkeypatch):
    job=dict(videos=['片一.mp4','片二.mp4'],cover='cover.png',uid=123,title='已审核标题',
             description='内容介绍',topic=dict(id=10,name='活动'),tags=['活动','开发'],
             tid=17,when='2099-01-01 18:00',ai=True,self_produced=True)
    for f in [*job['videos'],job['cover']]:
        (tmp_path/f).write_text(f)
    path=tmp_path/'job.json'
    path.write_text(json.dumps(job))
    monkeypatch.setattr(plugin.subprocess, 'check_output', lambda *a,**k:
                        b'{"streams":[{"codec_type":"video"}],"format":{"duration":5}}')
    return plugin.plan(path)


def test_no_publish_without_matching_plan(plan, plugin, monkeypatch):
    token=plugin.fingerprint(plan)
    plan['desc']='改动'
    with pytest.raises(ValueError,match='变化'):
        plugin.submit(plan,token)
    monkeypatch.setattr(plugin,'archives',lambda *a,**kw:[dict(title=plan['title'])])
    with pytest.raises(ValueError,match='同名'):
        plugin.submit(plan,plugin.fingerprint(plan))


def test_timeout_no_retry(plan,plugin,monkeypatch):
    calls=[]
    monkeypatch.setattr(plugin,'archives',lambda *a,**kw:[])
    def timeout(args,**kw):
        calls.append(args)
        raise plugin.subprocess.TimeoutExpired('mock',1)
    monkeypatch.setattr(plugin.subprocess,'run',timeout)
    for reason in ['未确认','提交记录']:
        with pytest.raises(ValueError,match=reason):
            plugin.submit(plan,plugin.fingerprint(plan))
    assert len(calls)==1


@pytest.mark.parametrize('topic_id', [0,10])
def test_readback(plan,plugin,monkeypatch,topic_id):
    calls=[]
    def archives(*a,**kw):
        return [dict(aid=1,title=plan['title'])] if calls else []
    def detail(*args):
        return (dict(title=plan['title'],tag='活动,开发',topic_id=topic_id,topic_name='活动',
                     dtime=plan['dtime'],tid=17,desc=plan['desc'],is_only_self=0,
                     creation_statement={'id':1}), ['片一','片二'],False)
    monkeypatch.setattr(plugin,'archives',archives)
    monkeypatch.setattr(plugin,'detail',detail)
    monkeypatch.setattr(plugin.subprocess,'run',lambda args,**kw:calls.append(args))
    receipt=plugin.submit(plan,plugin.fingerprint(plan))
    assert receipt['verified']==(topic_id==10)
    args,=calls
    assert args[args.index('--dtime')+1]==str(plan['dtime'])
    assert json.loads(args[args.index('--extra-fields')+1])['topic_id']==10


def test_account_bootstrap_is_portable(tmp_path):
    import os
    import re
    import shutil
    import subprocess

    text = (SCRIPTS.parent / 'SKILL.md').read_text()
    init = re.findall(r'```bash\n(.*?)\n```', text, flags=re.S)[0]
    home = tmp_path / 'empty home'
    repo = tmp_path / 'unrelated'
    repo.mkdir()
    src = tmp_path / 'package'
    src.mkdir()
    for name in ('bili.py', 'posting_policy.py'):
        shutil.copyfile(SCRIPTS / name, src / name)
    env = dict(os.environ, HOME=str(home), BILI_SCRIPTS=str(src))

    def run():
        return subprocess.run(['bash', '-ec', init], cwd=repo, env=env, text=True, capture_output=True)

    first = run()
    assert first.returncode == 0, first.stderr
    script = Path(first.stdout.strip().removeprefix('BILI='))
    assert script.is_relative_to(home) and script.read_bytes() == (src/'bili.py').read_bytes()
    policy = script.with_name('posting_policy.py')
    original = (src / policy.name).read_bytes()
    (src / policy.name).write_bytes(b'invalid')
    assert run().returncode == 0  # cached, no source access required
    policy.write_bytes(b'corrupt')
    failed = run()
    assert failed.returncode and 'SHA-256 mismatch' in failed.stderr
    assert policy.read_bytes() == b'corrupt'
    (src / policy.name).write_bytes(original)
    assert run().returncode == 0 and policy.read_bytes() == original
    assert not list(repo.iterdir())
    assert not (home / '.config/video-rush/bilibili/cookies.json').exists()
