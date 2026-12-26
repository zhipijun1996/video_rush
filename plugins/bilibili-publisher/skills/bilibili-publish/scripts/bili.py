"""Bilibili creator CLI. Read or plan by default. Only submit writes a video."""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.parse
import urllib.request

from posting_policy import require_public_copy

HOME = Path.home()/'.config/video-rush/bilibili'
COOKIE = HOME/'cookies.json'
BIN = HOME/'bin/biliup'
BJ = dt.timezone(dt.timedelta(hours=8))
HOST = 'https://member.bilibili.com'
ARCHIVE = 'https://github.com/biliup/biliup/releases/download/v1.3.4/biliupR-v1.3.4-x86_64-linux-musl.tar.xz'
DIGEST = '01c7898cc0ba917261f38043b672b5acfbb9780dc5a25151ed2ba2d36df2c7ef'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def digest(path):
    with Path(path).open('rb') as f:
        h = hashlib.sha256()
        for block in iter(lambda: f.read(1048576), b''):
            h.update(block)
        return h.hexdigest()


def setup():
    require(platform.system() == 'Linux' and platform.machine() == 'x86_64',
            '自动安装仅支持 Linux x86_64，其他系统请将 biliup 加入 PATH')
    BIN.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=BIN.parent) as temp:
        archive = Path(temp)/'release.tar.xz'
        with urllib.request.urlopen(ARCHIVE, timeout=90) as response, archive.open('wb') as out:
            shutil.copyfileobj(response, out)
        require(digest(archive) == DIGEST, '发行包摘要不符')
        exe = Path(temp)/'biliup'
        with tarfile.open(archive) as package, exe.open('wb') as out:
            member, = [m for m in package if m.isfile() and Path(m.name).name == 'biliup']
            shutil.copyfileobj(package.extractfile(member), out)
        exe.chmod(0o700)
        exe.replace(BIN)
    return {'installed': 'biliup 1.3.4', 'verified': True}


def cli():
    exe = str(BIN) if BIN.is_file() else shutil.which('biliup')
    require(exe, '请先执行 setup')
    return [exe, '-u', str(COOKIE), '--rust-log', 'error']


def login():
    # Interactive official biliup QR flow; never put login data in the project.
    (HOME/'qrcode.png').unlink(missing_ok=True)
    code = subprocess.call([*cli(), 'login'], cwd=HOME)
    require(code == 0 and COOKIE.is_file(), '登录未完成')
    COOKIE.chmod(0o600)
    return {'login': '请用 list 确认账号'}


def get(path, **params):
    require(COOKIE.is_file(), '尚未登录，请执行 login')
    data = read(COOKIE)['cookie_info']['cookies']
    cookie = '; '.join(c['name']+'='+c['value'] for c in data)
    req = urllib.request.Request(HOST+path+'?'+urllib.parse.urlencode(params), headers={
        'Referer': HOST+'/', 'User-Agent': 'Mozilla/5.0', 'Cookie': cookie})
    # Never forward authentication on redirects.
    handler = urllib.request.HTTPRedirectHandler()
    handler.redirect_request = lambda *args: None
    with urllib.request.build_opener(handler).open(req, timeout=20) as response:
        result = json.load(response)
    require(result['code'] == 0, '创作中心返回 '+str(result['code'])+'，请核对登录状态')
    return result['data']


def account():
    require(COOKIE.is_file(), '请先扫码登录')
    return int(next(c['value'] for c in read(COOKIE)['cookie_info']['cookies']
                    if c['name']=='DedeUserID'))


def archives(uid, pending=False, all_pages=False):
    require(account()==uid, '登录账号与指定 UID 不一致')
    page = 1
    items = []
    while True:
        data = get('/x/web/archives', pn=page, ps=30,
                   status='is_pubing' if pending else 'is_pubing,pubed,not_pubed')
        batch = [i['Archive'] for i in (data['arc_audits'] or [])]
        require(all(i['mid']==uid for i in batch), '账号不匹配')
        items.extend(batch)
        if not all_pages or len(items)>=data['page']['count']:
            return items
        require(batch and page<500, '稿件查重未完成')
        page += 1


def brief(a):
    result = {k:a.get(k) for k in ('aid','bvid','title','state','state_desc','tid','dtime',
                                   'duration','is_only_self','topic_id','topic_name','tag')}
    if a.get('dtime'):
        result['beijing'] = dt.datetime.fromtimestamp(a['dtime'], BJ).isoformat()
    return result


def detail(uid, aid):
    require(uid==account(), '登录账号不一致')
    data = get('/x/vupre/web/archive/view', aid=aid)
    a = data['archive']
    require(a['mid']==uid and a['aid']==aid, '稿件不属于当前账号')
    return a, [v['title'] for v in data['videos']], data.get('in_season')


def schedule(value):
    if value=='now':
        return 0
    stamp = int(dt.datetime.strptime(value, '%Y-%m-%d %H:%M').replace(tzinfo=BJ).timestamp())
    require(stamp>time.time(), '北京时间已过，请明确新时间，不会自动改为立即发布')
    return stamp


def plan(path):
    path = path.resolve()
    config = read(path)
    directory = path.parent
    if 'episode' in config:
        directory = (directory/config['episode']).resolve()
        delivery = read(directory/'delivery.json')['files']
        for name in ('final.mp4','cover.png','report.json'):
            require(delivery[name]==digest(directory/name), '交付物校验失败 '+name)
        report = read(directory/'report.json')
        require(report['technical']['passed'] and report['content']['structural_pass']
                and report['final']['sha256']==delivery['final.mp4'], '视频未通过校验')
        spec = read(directory/'script.json')
        config.setdefault('title',spec['title'])
        config.setdefault('description',spec.get('bilibili_body',''))
        config.update(videos=['final.mp4'],cover='cover.png')
    videos = [(directory/f).resolve() for f in config['videos']]
    cover = (directory/config['cover']).resolve()
    title, desc = config['title'].strip(), config['description'].strip()
    tags = config['tags']
    require(videos and len(set(videos))==len(videos) and title and desc, '缺少标题、简介或视频重复')
    require(isinstance(tags,list) and 1<=len(tags)<=10 and all(
        isinstance(t,str) and t.strip() and ',' not in t for t in tags), '需要 1–10 个独立标签')
    require_public_copy(title,desc,*tags,*(v.stem for v in videos))
    require(cover.stat().st_size and cover.suffix.lower() in ('.jpg','.jpeg','.png'), '封面无效')
    topic = config.get('topic')
    if topic is not None:
        require(isinstance(topic['id'],int) and topic['id']>0 and topic['name'] in tags,
                '须核实活动 topic ID 并带上活动标签')
    require(type(config['ai']) is bool and type(config['uid']) is int and
            type(config['tid']) is int and min(config['uid'],config['tid'])>0,'请明确账号、分区和 AI 声明')
    require(config.get('self_produced') is True, '仅支持已确认的自制稿件')
    parts=[]
    for v in videos:
        meta=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries',
            'stream=codec_type:format=duration','-of','json',v],stderr=subprocess.DEVNULL))
        require(any(x['codec_type']=='video' for x in meta['streams']) and
                float(meta['format']['duration'])>0,'视频无效')
        parts.append(dict(path=str(v),sha256=digest(v),seconds=float(meta['format']['duration'])))
    return dict(uid=config['uid'],title=title,desc=desc,tags=tags,tid=config['tid'],
                ai=config['ai'],topic=topic,parts=parts,cover=str(cover),cover_sha256=digest(cover),
                dtime=schedule(config['when']),when=config['when'])


def fingerprint(p):
    return hashlib.sha256(json.dumps(p,sort_keys=True).encode()).hexdigest()


def command(p):
    extra={}
    if p['ai']:
        extra.update(is_aigc=1,creation_statement={'id':1,'content':'含AI生成内容'})
    if p['topic']:
        extra.update(topic_id=p['topic']['id'],topic_name=p['topic']['name'])
        extra['topic_detail']=dict(topic_id=extra['topic_id'],topic_name=extra['topic_name'])
    args=[*cli(),'upload','--submit','web','--copyright','1','--tid',str(p['tid']),
          '--cover',p['cover'],'--title',p['title'],'--desc',p['desc'],'--tag',','.join(p['tags']),
          '--extra-fields',json.dumps(extra,ensure_ascii=False)]
    if p['dtime']:
        args.extend(['--dtime',str(p['dtime'])])
    return args+[v['path'] for v in p['parts']]


def submit(p, approval):
    require(approval==fingerprint(p),'投稿内容已变化，请重新核对方案')
    uid=p['uid']
    existing=archives(uid,all_pages=True)
    require(not any(a['title']==p['title'] for a in existing),'已有同名稿件，停止提交')
    args=command(p)
    require(schedule(p['when'])==p['dtime'],'请重新检查时间')
    ledger=HOME/'attempts'/str(uid)
    ledger.mkdir(parents=True,exist_ok=True)
    key=hashlib.sha256(''.join(v['sha256'] for v in p['parts']).encode()).hexdigest()
    marker=ledger/(key+'.json')
    require(not marker.exists(),'同一组视频已有提交记录，请回查，不要重投')
    with marker.open('x') as f:
        json.dump({'started':time.time(),'fingerprint':approval},f)
    try:
        subprocess.run(args,cwd=HOME,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                       timeout=3600,check=False)
    except (OSError,subprocess.TimeoutExpired):
        pass
    for seconds in (2,5,12,20):
        time.sleep(seconds)
        matches=[a for a in archives(uid) if a['title']==p['title']]
        if len(matches)!=1:
            continue
        a,parts,season=detail(uid,matches[0]['aid'])
        topic=p['topic']
        checks=dict(title=a['title']==p['title'],description=a['desc']==p['desc'],
                    category=a['tid']==p['tid'],schedule=(a.get('dtime') or 0)==p['dtime'],
                    public=a.get('is_only_self')==0,tags=set(p['tags'])<=set(a['tag'].split(',')),
                    topic=not topic or (a.get('topic_id')==topic['id'] and a.get('topic_name')==topic['name']),
                    parts=parts==[Path(v['path']).stem for v in p['parts']],
                    ai_notice=not p['ai'] or (a.get('creation_statement') or {}).get('id')==1)
        receipt=dict(archive=brief(a),checks=checks,parts=parts,in_season=season,
                     verified=all(checks.values()),fingerprint=approval)
        (ledger/(key+'.receipt.json')).write_text(json.dumps(receipt,ensure_ascii=False))
        return receipt
    raise ValueError('未确认提交结果，已锁定本次尝试。请查创作中心，不要重复上传')


def main():
    os.umask(0o077)
    parser=argparse.ArgumentParser(description='B站自制稿件投稿助手')
    commands=parser.add_subparsers(dest='action', required=True)
    for name in ('setup','login'):
        commands.add_parser(name)
    ls=commands.add_parser('list')
    ls.add_argument('--pending',action='store_true')
    ls.add_argument('--limit',type=int,default=5)
    show=commands.add_parser('show')
    show.add_argument('aid',type=int)
    for name in ('plan','submit'):
        sub=commands.add_parser(name)
        sub.add_argument('job',type=Path)
        if name=='submit':
            sub.add_argument('--approved',required=True)
    args=parser.parse_args()
    HOME.mkdir(mode=0o700,parents=True,exist_ok=True)
    if args.action=='setup':
        return setup()
    if args.action=='login':
        return login()
    if args.action=='list':
        uid=account()
        return dict(uid=uid,items=[brief(a) for a in archives(uid,args.pending)[:args.limit]])
    if args.action=='show':
        a,parts,season=detail(account(),args.aid)
        return dict(archive=brief(a),parts=parts,in_season=season)
    p=plan(args.job)
    if args.action=='plan':
        return dict(plan=p,fingerprint=fingerprint(p))
    return submit(p,args.approved)


if __name__=='__main__':
    try:
        result=main()
        print(json.dumps(result,ensure_ascii=False,indent=2))
        if result.get('verified') is False:
            sys.exit(2)
    except ValueError as exc:
        print(str(exc) if type(exc) is ValueError else '数据格式异常，请核对配置',file=sys.stderr)
        sys.exit(1)
    except Exception as exc:
        print('执行未确认，请先检查登录、网络及稿件列表。',type(exc).__name__,file=sys.stderr)
        sys.exit(1)
