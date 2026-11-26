"""Prior-delivery reuse validates the exact source, not an arbitrary new edit."""
import hashlib,json,zipfile
from pathlib import Path
import pytest
from PIL import Image
from video_rush.episode_media import collect
from video_rush.common import sha


def fixture(tmp_path,monkeypatch,*,corrupt=False,unsafe=False):
    image=tmp_path/'source.png';Image.new('RGB',(20,12),'red').save(image);raw=image.read_bytes();h=sha(image)
    prior={'id':'source','local_path':'/original-run/media/source.png','sha256':h,'kind':'original_game_screenshot','commit':'a'*40,'source_url':'https://example.invalid/pinned-original'}
    cache=tmp_path/'cache';cache.mkdir();zpath=cache/'source.zip'
    with zipfile.ZipFile(zpath,'w') as z:
        z.writestr('sources.json',json.dumps({'assets':[prior]}));z.writestr('media/source.png',b'bad bytes' if corrupt else raw)
        if unsafe:z.writestr('../escape.txt','must not extract')
    zh=sha(zpath);zpath.rename(cache/(zh+'.zip'));monkeypatch.setenv('VIDEO_RUSH_EPISODE_ARCHIVES',str(cache))
    delivery={'repository':'owner/production','artifact_id':1,'sha256':zh,'episode':'previous'}
    asset=dict(prior,id='reuse',origin='episode_artifact',source_asset='source')
    output=tmp_path/'output'/'media';output.mkdir(parents=True)
    return asset,delivery,output,h


def test_reuses_original_bytes_and_preserves_provenance(tmp_path,monkeypatch):
    a,d,out,h=fixture(tmp_path,monkeypatch)
    r=collect(a,d,out)
    assert sha(r['local_path'])==h and r['prior_delivery']['source_asset']=='source'
    assert r['source_url']=='https://example.invalid/pinned-original'
    assert (out.parent/'source-evidence/delivery-previous-sources.json').exists()


def test_rejects_other_commit(tmp_path,monkeypatch):
    a,d,out,h=fixture(tmp_path,monkeypatch);a['commit']='b'*40
    with pytest.raises(ValueError,match='provenance mismatch'):collect(a,d,out)


def test_rejects_corrupt_member_even_in_correctly_hashed_archive(tmp_path,monkeypatch):
    a,d,out,h=fixture(tmp_path,monkeypatch,corrupt=True)
    with pytest.raises(ValueError,match='member hash mismatch'):collect(a,d,out)


def test_rejects_path_escape_even_if_not_selected(tmp_path,monkeypatch):
    a,d,out,h=fixture(tmp_path,monkeypatch,unsafe=True)
    with pytest.raises(ValueError,match='Unsafe delivery member'):collect(a,d,out)


def native_fixture(tmp_path,monkeypatch):
    import subprocess
    movie=tmp_path/'native.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=blue:s=64x36:r=30:d=1','-c:v','libx264',str(movie)],check=True)
    h=sha(movie);cache=tmp_path/'cache';cache.mkdir()
    root='episodes/previous'
    cap=dict(stage='route',commit='a'*40,movie_sha256=h,delivered_recording='recordings/route/gameplay.mp4')
    zpath=cache/'source.zip'
    with zipfile.ZipFile(zpath,'w') as z:
        z.writestr(root+'/sources.json',json.dumps(dict(repository='owner/game',captures=[cap])))
        z.writestr(root+'/recordings/route/gameplay.mp4',movie.read_bytes())
        z.writestr(root+'/recordings/route/trace.json','{"actual_input":true}')
    zh=sha(zpath);zpath.rename(cache/(zh+'.zip'));monkeypatch.setenv('VIDEO_RUSH_EPISODE_ARCHIVES',str(cache))
    a=dict(id='route',origin='episode_artifact',source_asset='route',commit='a'*40,sha256=h,kind='original_game_recording')
    d=dict(repository='owner/production',artifact_id=1,sha256=zh,episode='previous',format='gameplay_captures_v1',root=root)
    out=tmp_path/'output'/'media';out.mkdir(parents=True)
    return a,d,out


def test_native_archive_uses_raw_capture_and_preserves_trace(tmp_path,monkeypatch):
    a,d,out=native_fixture(tmp_path,monkeypatch);r=collect(a,d,out)
    assert sha(r['local_path'])==a['sha256']
    assert r['original_capture']['stage']=='route'
    assert json.loads((out.parent/'recording-evidence/previous/route/trace.json').read_text())['actual_input']


def test_native_capture_cannot_be_relabelled_as_another_commit(tmp_path,monkeypatch):
    a,d,out=native_fixture(tmp_path,monkeypatch);a['commit']='b'*40
    with pytest.raises(ValueError,match='provenance mismatch'):collect(a,d,out)


def test_nested_delivery_cannot_escape_root(tmp_path,monkeypatch):
    a,d,out=native_fixture(tmp_path,monkeypatch);d['root']='../previous'
    with pytest.raises(ValueError,match='Unsafe prior delivery root'):collect(a,d,out)
