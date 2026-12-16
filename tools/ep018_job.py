"""Build the P06 comparison from the pinned experiments, with real Godot frames."""
import shutil
import subprocess
from pathlib import Path

import cairosvg
from PIL import Image
from video_rush.common import ROOT, read, write, sha, duration
from video_rush.pipeline import produce
from tools.phone_preview import make
from tools.ep017_job import make_score

BASE = ROOT/'build/recordings'
OUT = ROOT/'build/episodes/ep018'
GAME = ROOT/'build/game'
SPEC = read(ROOT/'episodes/ep018.json')
SCOPE = SPEC['research_scope']


def card(key, heading, lines):
    """Animate each decision separately; captions and source have reserved space."""
    gold, mint = '#ffd394', '#80e6ce'
    items=[dict(type='text',x=147,y=164,text=heading,color=gold,size=74,bold=True)]
    groups=[]
    for n,(left,right) in enumerate(lines):
        group='r'+str(n)
        y=325+168*n
        groups.append({'id':group,'start':[.08,.36,.63][n],'travel':.11,'fade':.04,'from':[90,0]})
        items.extend([
            dict(type='rect',bounds=[140,y,1630,135],stroke='#35505b',fill='#1b3343',group=group),
            dict(type='text',x=195,y=y+39,text=left,color=mint,size=52,width=395,bold=True,group=group),
            dict(type='text',x=665,y=y+42,text=right,color='#f8f3e7',size=50,width=1070,group=group)])
    return dict(id=key,kind='editorial_diagram',origin='editorial',display_label='制作笔记   /   流程示意',
                truth='Authored summary of PR 179 workflow; example intentions, not game footage.',
                rights='Original editorial graphics',graphic=dict(layout='diagram',background='#102332',elements=items,motion_groups=groups))


def inputs():
    assets=[]
    def capture(key,file,driver,label,rev='pr179',kind='experimental_reconstruction'):
        commit=SCOPE[rev]
        blob=subprocess.check_output(['git','-C',GAME,'rev-parse',commit+':'+driver],text=True).strip()
        f=BASE/file
        if f.suffix=='.png':
            with Image.open(f) as im: im.verify()
        assets.append(dict(id=key,origin='experiment_capture',capture=file,path=driver,
                           kind=kind,commit=commit,producer_blob=blob,sha256=sha(f),display_label=label,
                           truth=label+'。本次按历史版本重新采集，运行使用自动输入；图稿与原始素材单独标注。',
                           rights=SPEC['rights']['project']))
    def still(key,path,label,rev='pr179',kind='concept_art'):
        assets.append(dict(id=key,commit=SCOPE[rev],path=path,kind=kind,display_label=label,
                           truth=label,rights=SPEC['rights']['project']))
    for key in ['canal','mill','station']:
        still(key,'tools/v46_art/sources/'+key+'.png','V46   /   项目气氛稿 · 非网传游戏','v46')
    capture('old','pr/old/P06.mp4','art/rooms/P06/play.gd','旧版 P06 回顾   /   自动重录 · 非首次生成','main')
    capture('millmap','pr/old/P06.png','art/rooms/plains_intro/v29/overview.gd','旧版 P06   /   整房取景','main')
    capture('high','v/sunset/high.mp4','tools/v46_afterwind/bell/main.gd','V46 风歇之时   /   独立样板 · 自动重录','v46')
    capture('road','v/road/road.mp4','tools/v46_motion/route.gd','V46 运粮场   /   旧规则跨房试装 · 自动重录','v46')
    for key in ['01','02','03','04','revision']:
        file='experiments/space2/study/'+key+'.svg'
        out='pr/'+key+'.png'
        cairosvg.svg2png(url=str(BASE/'pr'/file),write_to=str(BASE/out),output_width=1920,output_height=1106)
        capture('revise' if key=='revision' else 'draft'+key[-1],out,file,
                'P06   /   '+('04 二创' if key=='revision' else '匿名原稿 '+key)+' · 空间草图',kind='design_sketch')
    for key,take in [('direct','forward'),('grey','rescue'),('chase','chase')]:
        capture(key,'pr/build/space2/evidence/'+take+'.mp4','experiments/space2/capture.gd','P06 双铃渡   /   隔离灰盒 · 自动重录')
    subprocess.run(['ffmpeg','-y','-v','error','-ss','1.33','-i',BASE/'pr/build/space2/evidence/rescue.mp4','-frames:v','1',BASE/'pr/entry.png'],check=True)
    capture('birdgrey','pr/entry.png','experiments/space2/capture.gd','灰盒   /   归巢路线 1.33s 截帧')
    for key,label in zip('abcd',['晨潮','候鸟的织风谷','燕剪金','飞絮邮航']):
        capture(key,'pr/build/art1/'+key+'/review/0547.png','experiments/art1/'+key+'/look.gd',
                'A1 同机位 0547   /   '+key.upper()+'  '+label+' · 实验截图')
    capture('painted','pr/build/art1/a/review/1930.png','experiments/art1/a/look.gd','A1 晨潮   /   代码绘制 · 实验截图')
    still('goal','experiments/art15/goal/1930.png','A1.5   /   归巢概念稿 · 非实机')
    still('parts','experiments/art15/v4/props/meadow.png','A1.5   /   分层合成用物件图集',kind='source_art')
    for key,part,label in [('dawn','film/rescue.mp4','自动重录'),('world','atlas/atlas.png','整房取景'),
                           ('claw','film/0080.png','返工后 · 入口'),('hit','film/0564.png','返工后 · 击铃'),
                           ('ride','film/1620.png','登篮截帧'),('home','film/1930.png','归巢截帧')]:
        capture(key,'pr/build/art2/'+part,'experiments/art2/render.gd','P06 晨潮   /   A2 视觉实验 · '+label)
    assets.extend([
        card('question','我把两件事混在了一起',[('想让人体验什么','走过去就好，还是值得回头？'),('我给的提示','运粮场、吊盘、两杆秤'),('先留个空白','把「怎么做」留给设计者')]),
        card('mission','01    先把镜头拉远一点',[('上一间','刚连续跳完一段险路'),('这一间','直走能过，岔路值得探一探'),('下一间','走过岔路的人，会多看懂什么？')]),
        card('roles','02    分开开工，谁也别偷看答案',[('主助手','拆任务、派工、核对版本'),('Subagent','构思、首遇、复审各开新会话'),('按需交接','每次只带一份流程和一个 Skill')]),
        card('brief','03    第一轮，连房间名也藏起来',[('留下','入口、出口、玩家已有能力'),('只说意图','让人愿意自己去探索'),('暂时拿掉','房名、旧地图、机关名、参考答案')])])
    return dict(repository=SPEC['repository'],assets=assets)


def main():
    evidence=OUT/'source-evidence'
    evidence.mkdir(parents=True,exist_ok=True)
    for file in ['pr/build/art2/film/rescue.csv','pr/build/art2/film/source.sha','pr/build/art2/film/frames.ndjson',
                 'pr/build/space2/evidence/forward.csv','pr/build/space2/evidence/chase.csv',
                 'pr/old/P06-sources.json','v/road/trace.csv','v/sunset/high/log']:
        shutil.copyfile(BASE/file,evidence/file.replace('/','-'))
    if sha(BASE/'pr/build/art2/film/rescue.csv')!='052a6a0bc3b869202382e159c78906b96c4774c9b2afc48554f1e07d5893871e':
        raise ValueError('A2 replay differs from the published reference')
    if 'AFTERWIND high ok=true' not in (BASE/'v/sunset/high/log').read_text():
        raise ValueError('V46 route incomplete')
    write(ROOT/SPEC['asset_spec'],inputs())
    music=evidence/'piano.wav'
    if not music.exists(): make_score(music,310)
    produce(ROOT/'episodes/ep018.json',GAME,output=OUT,music=str(music),
            music_license='Video Rush original synthesized piano, tools.ep017_job.make_score, 76 BPM. No samples.')
    make(OUT,ROOT/'build/phone-ep018/ep17.mp4',copy_audio=True)


if __name__=='__main__': main()
