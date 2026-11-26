"""Demo retrospective: testimony, original captures and animated design thinking.

Run after restoring the hash-pinned ep016-r2 archive. Never touches the game.
"""
import copy
import hashlib
import json
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[1]
MAIN='2b8be9a98a6d96a04ab14148214145e148fad882'
MECH='ce560e46bd90503c8f905849002d0ac97c145267'
OLD='baaf1dbb1828582a6c6aece891b2595f9089b60c'
ARCHIVE='3d6ce10ba0abcd08ab1a8512aea6ef1b0b9b1099fedf205f828c0f48e9dc122e'
BG,WHITE,MUTED,CYAN,GOLD,RED='#101b2b','#edf2f7','#9eafbd','#82dcca','#f5c879','#ee8a87'


def save(path,x):
    p=ROOT/path;p.parent.mkdir(exist_ok=True,parents=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')


def text(x,y,value,size=40,color=WHITE,group=None,width=1700):
    return dict(type='text',x=x,y=y,text=value,size=size,color=color,width=width,bold=size>=50,**({'group':group} if group else {}))


def rect(x,y,w,h,color=CYAN,group=None,fill='#1d3044',radius=18):
    return dict(type='rect',bounds=[x,y,w,h],color=color,fill=fill,radius=radius,stroke_width=3,**({'group':group} if group else {}))


def line(points,color=CYAN,group=None,width=5,arrow=False):
    return dict(type='line',points=points,color=color,width=width,arrow=arrow,**({'group':group} if group else {}))


def circle(x,y,r,color=GOLD,group=None):
    return dict(type='circle',bounds=[x-r,y-r,r*2,r*2],color=color,fill=color,**({'group':group} if group else {}))


def move(g,name,start=.05,travel=.18,offset=(0,30),to=(0,0),end=1):
    g['motion_groups'].append(dict(id=name,start=start,end=end,travel=travel,fade=.025,**{'from':list(offset),'to':list(to)}))


def page(title,sub='个人复盘 / 设计思路示意'):
    return dict(layout='diagram',background=BG,elements=[text(92,168,title,67),text(96,270,sub,31,MUTED)],motion_groups=[])


def card(g,x,y,w,h,title,body,group,color=CYAN):
    g['elements'] += [rect(x,y,w,h,color,group),text(x+25,y+27,title,48,color,group,w-45),text(x+25,y+100,body,33,WHITE,group,w-45)]


def complaints():
    g=page('做出来了，但玩起来问题很多','朋友内测 + 自己反复试玩 · 开发者亲述，非聊天截图')
    for i,(a,b) in enumerate([('卡死 Bug','最基本的顺畅游玩也没保证'),('画面不协调','素材放在一起，还是不舒服'),('难度与引导','跳不过去，还不知道该往哪走')]):
        card(g,95+i*580,385,550,240,a,b,'c'+str(i),RED if i==0 else GOLD);move(g,'c'+str(i),.04+i*.20)
    g['elements'] += [text(100,768,'迷路 ≠ 探索感',63,GOLD,'end'),text(750,785,'卡住 ≠ 有挑战',46,RED,'end')];move(g,'end',.72)
    return g


def foundation():
    g=page('我当时太急着把 Demo 做出来','现在回头看：内容往上加，基础没有跟上')
    for i,(a,b,w,x) in enumerate([('世界路线','目标、线索、回环',1580,170),('房内规则','玩法、难度、失败恢复',1320,300),('Demo 内容','平原、战斗、两个 Boss',1020,450)]):
        y=730-i*180;group='f'+str(i)
        g['elements'] += [rect(x,y,w,130,CYAN if i<2 else GOLD,group),text(x+35,y+23,a,49,WHITE,group,430),text(x+520,y+38,b,36,MUTED,group,900)]
        move(g,group,.05+(2-i)*.16,travel=.3,offset=(55 if i else -45,0))
    return g


def two_layers():
    g=page('先拆成两层，重新想清楚','世界负责探索；房间负责具体怎么玩')
    card(g,125,395,770,300,'第一层：房间之间','往哪走？为什么走？怎样回来？','world',GOLD)
    card(g,1025,395,770,300,'第二层：房间里面','看懂规则，再用动作解决问题','room',CYAN)
    move(g,'world',.05,offset=(-100,0));move(g,'room',.43,offset=(100,0))
    g['elements'] += [line([[895,550],[1025,550]],MUTED,'join',arrow=True),text(555,808,'路线和挑战，得放在一起考虑',43,WHITE,'join',1150)];move(g,'join',.74)
    return g


def route():
    g=page('想让玩家有选择，也能找到方向','示例关系图 · 不代表最终世界地图或实机路线')
    nodes=[(130,540,'出发'),(550,540,'地标'),(1000,540,'新能力'),(1510,540,'目标'),(560,340,'支路奖励'),(1030,740,'旧路捷径')]
    for i,(x,y,label) in enumerate(nodes):
        group='n'+str(i);g['elements'] += [rect(x,y,260,95,GOLD if i==4 else CYAN,group),text(x+25,y+27,label,37,WHITE,group,220)];move(g,group,.03+i*.07)
    for i,(a,b,pts) in enumerate([(0,1,[[390,587],[550,587]]),(1,2,[[810,587],[1000,587]]),(2,3,[[1260,587],[1510,587]]),(1,4,[[680,540],[680,435]]),(2,5,[[1130,635],[1130,740]]),(5,1,[[1030,787],[490,787],[490,620],[550,620]])]):
        group='e'+str(0 if i==1 else i);g['elements'] += [line(pts,GOLD if i==3 else CYAN,group,arrow=True)]
        if i!=1:move(g,group,.15+i*.10,offset=(0,0),travel=.07)
    g['elements'] += [circle(230,515,12,GOLD,'player')];move(g,'player',.53,travel=.4,offset=(0,0),to=(920,0))
    return g


def world_atlas(data):
    g=page('最近在重新梳理整个世界的房间连接','实际设计数据重绘 · 310 个规划房间 / 不是 310 个可玩房间')
    rooms=[r for r in data['rooms'] if r['map_layer']=='world']
    xs=[r['rect'][0] for r in rooms];ys=[r['rect'][1] for r in rooms]
    x0,y0=min(xs),min(ys);x1=max(r['rect'][0]+r['rect'][2] for r in rooms);y1=max(r['rect'][1]+r['rect'][3] for r in rooms)
    scale=min(1150/(x1-x0),530/(y1-y0)); palette=[CYAN,GOLD,'#a5a0e6','#b2c47b','#e39aa2','#8ab6d9']
    regions={r['id']:i for i,r in enumerate(data['regions'])}
    for r in rooms:
        x,y,w,h=r['rect'];ident='region'+str(regions[r['region']]//2);co=palette[regions[r['region']]%len(palette)]
        for chamber in r.get('navigation',{}).get('chambers',[]) or [{'rect':[x,y,x+w,y+h]}]:
            a,b,c,d=chamber['rect'];g['elements'].append(rect(100+(a-x0)*scale,340+(b-y0)*scale,max(2,(c-a)*scale),max(2,(d-b)*scale),co,ident,fill='#203347',radius=1))
    for ident in sorted({e.get('group') for e in g['elements'] if e.get('group')}):move(g,ident,.03+int(ident[6:])*.085,offset=(0,12),travel=.16)
    for i,(title,sub) in enumerate([('连接','入口与出口要对得上'),('引导','让人记住目标和地标'),('回访','新能力打开旧地方')]):
        card(g,1320,340+i*175,480,150,title,sub,'legend'+str(i),palette[i]);move(g,'legend'+str(i),.1+i*.23)
    return g


def return_path():
    g=page('“以后再回来”，也得有理由','设计目标 · 看见去不了的地方 → 获得能力 → 开出近路')
    for i,(x,label,co) in enumerate([(150,'第一次：先记住',MUTED),(720,'获得新能力',GOLD),(1290,'回访：开捷径',CYAN)]):
        group='step'+str(i);card(g,x,395,470,240,label,['高处入口暂时到不了','多一种跨越障碍的方法','认出旧地方，找到新路线'][i],group,co);move(g,group,.05+i*.25)
        if i:g['elements'].append(line([[x-85,510],[x-10,510]],co,group,arrow=True))
    g['elements'] += [line([[1525,670],[1525,795],[385,795],[385,670]],CYAN,'loop',arrow=True),text(700,820,'回头不是白跑一趟',43,CYAN,'loop',800)];move(g,'loop',.76,offset=(0,0),travel=.1)
    return g


def library():
    g=page('房间里，先做一套“机关库”','借鉴马里奥制造的编辑思路 · 下方为原理示意，不是游戏画面')
    for i,(name,desc) in enumerate([('射击风铃','打中 → 发出信号'),('移动载台','沿固定路径运行'),('机关门','收到信号 → 打开'),('安全恢复点','失败 → 就近重试')]):
        x=110+i*450;group='part'+str(i);card(g,x,400,420,260,name,desc,group,[GOLD,CYAN,GOLD,CYAN][i]);move(g,group,.02+i*.17,offset=(0,70))
    g['elements'] += [text(260,790,'每件先把行为、反馈和失败后的恢复讲清楚',44,WHITE,'rule',1540)];move(g,'rule',.72)
    return g


def bell_demo():
    g=page('比如：先让人看懂“打中，就会打开”','机关联动示意 · 实际关卡还需真实操作验证')
    g['elements'] += [rect(100,730,710,55,MUTED,fill='#26354b'),rect(1270,730,540,55,MUTED,fill='#26354b'),
        text(130,365,'安全观察点',37,MUTED),text(800,365,'射击风铃',37,GOLD),text(1400,365,'看得见的结果',37,CYAN),
        circle(300,660,23,CYAN),line([[300,680],[300,728]],CYAN,width=7),
        rect(905,485,75,110,GOLD,fill='#665234'),rect(1430,485,100,245,GOLD,'door',fill='#705633'),
        circle(380,600,12,GOLD,'bullet'),line([[980,540],[1340,540]],GOLD,'signal',arrow=True),
        text(820,805,'同一个画面里，看清原因和结果',42,WHITE,'end',1000)]
    move(g,'bullet',.06,travel=.22,offset=(0,0),to=(555,-45),end=.35)
    move(g,'signal',.35,travel=.08,offset=(0,0))
    move(g,'door',.01,travel=.05,offset=(0,0),end=.52)
    g['elements'] += [rect(1430,485,100,245,GOLD,'open',fill='#705633')];move(g,'open',.52,travel=.20,offset=(0,0),to=(0,-190))
    move(g,'end',.76)
    return g


def progression():
    g=page('同一套规则，再长出不同的挑战','教学 → 加一点时机 → 和动作组合 · 这是关卡设计目标')
    for i,(label,body) in enumerate([('先学会','安全位置射击，看到门打开'),('再变化','加入移动载台，选出手时机'),('再组合','跳跃、反冲和机关一起用')]):
        x=105+i*580;group='stage'+str(i);card(g,x,380,550,230,label,body,group,[CYAN,GOLD,RED][i]);move(g,group,.02+i*.21)
        g['elements'] += [rect(x+50,700,190,22,CYAN,'platform'+str(i),fill='#547d85')];move(g,'platform'+str(i),.1+i*.2,travel=.35,offset=(0,0),to=(180 if i else 0,-55 if i==2 else 0))
    g['elements'] += [text(300,825,'难度来自规则的变化，而不是突然换一套规则',43,GOLD,'end',1500)];move(g,'end',.76)
    return g


def consistency():
    g=page('我希望复用的是规则，不是复制房间','机关保持相同行为 · 地形、美术、节奏围绕区域做变化')
    for i,(name,co) in enumerate([('风铃平原',GOLD),('荆棘森林',CYAN),('齿轮工城','#ada7e7')]):
        x=105+i*580;group='region'+str(i);card(g,x,385,550,270,name,'相同操作 → 相同反馈',group,co)
        g['elements'] += [rect(x+50,620,450,35,co,group,fill='#2b4148'),circle(x+180,530,35,GOLD,group),line([[x+225,530],[x+390,530]],GOLD,group,arrow=True)]
        move(g,group,.05+i*.21,offset=(0,40))
    g['elements'] += [text(250,780,'不用每换一间房，玩家和 AI 都重新猜规则',42,WHITE,'end',1500)];move(g,'end',.75)
    return g


def status():
    g=page('已经开始重做，但远没到“做好了”','截至本期取材：main + 尚未合入的机关库分支')
    card(g,120,390,800,310,'现在有了什么','世界连接设计 / 基础机关与测试场景','now',CYAN)
    card(g,1000,390,800,310,'仍然缺什么','正式新关卡 / 连续试玩 / 体验打磨','later',GOLD)
    move(g,'now',.05);move(g,'later',.4)
    g['elements'] += [text(460,815,'测试能运行，不等于关卡已经好玩',49,RED,'end',1350)];move(g,'end',.74)
    return g


def next_step():
    g=page('下一步，先认真做一小段','先检验体验，再决定怎么继续往外扩')
    for i,(a,b) in enumerate([('走得明白','线索、地标、分支和回来的路'),('玩得顺畅','规则一致、难度递进、失败能重试'),('真的想继续','请人试玩，再看哪里还不舒服')]):
        card(g,150,365+i*170,1620,150,a,b,'n'+str(i),[GOLD,CYAN,RED][i]);move(g,'n'+str(i),.06+i*.25,offset=(65,0))
    return g


def document(repo,commit,path,id,quotes=()):
    raw=subprocess.check_output(['git','-C',str(repo),'show',commit+':'+path]);blob=subprocess.check_output(['git','-C',str(repo),'rev-parse',commit+':'+path],text=True).strip()
    return dict(id=id,repository='zhipijun1996/gunman-rush',commit=commit,path=path,blob_sha=blob,sha256=hashlib.sha256(raw).hexdigest(),url=f'https://raw.githubusercontent.com/zhipijun1996/gunman-rush/{commit}/{path}',verified_quotes=list(quotes))


def main():
    repo=ROOT/'build/source';prior=json.loads((ROOT/'build/historical-demo/episodes/ep016-r2/sources.json').read_text())
    world=json.loads((ROOT/'build/research/ep017/world-content.json').read_text())['data']
    assets=[]
    for stage in ['p10','patrol','broken_bridge','dual_carriers','clockheart','repair','street']:
        c=next(c for c in prior['captures'] if c['stage']==stage)
        assets.append(dict(id=stage,origin='episode_artifact',delivery_id='demo',source_asset=stage,commit=OLD,sha256=c['movie_sha256'],kind='original_game_recording',
            display_label='上一版 Demo · 原始录屏选段 / 自动操作',truth='Original November 13 capture; independent room start and legal Router inputs. Not a newly recorded failed playtest or the rebuilt world.',rights='User-owned project; original Underworld/Asouris notices retained. Old game audio muted in this narration edit.'))
    for id,fn in [('problems',complaints),('foundation',foundation),('layers',two_layers),('route',route),('atlas',lambda:world_atlas(world)),('revisit',return_path),('library',library),('bell',bell_demo),('progression',progression),('consistency',consistency),('status',status),('next',next_step)]:
        assets.append(dict(id=id,origin='editorial',kind='explanatory_diagram',display_label='设计思路示意 · 非实机',graphic=fn(),rights='Original Video Rush vector graphics, Noto CJK SIL OFL.',truth='Editorial explanation of personal intentions. Not a simulated gameplay result.'))
    next(a for a in assets if a['id']=='atlas')['truth']='Redrawn exact room chambers from pinned world-room-model-22 design data. Planning units, not game collision or completed rooms.'
    docs=[document(repo,MAIN,'docs/project/current_state.md','current',['零个已发布房间']),document(repo,MAIN,'docs/data/world/content_channel.md','channel',['地图坐标是规划单位']),document(repo,MECH,'docs/data/失序之钟_基本机关库.md','mechanisms',['失败重试']),document(repo,MECH,'docs/project/worklines/mechanism_libraries/scope.md','mechanism-status',['正式世界内容由房间设计工作线独立交付'])]
    content_path='production/config/imported_world/releases/4dedbd583e39be42d43f63c40eda7665db15d743d7e763d6a1356d5e8a8595af/content.json'
    docs.append(document(repo,MAIN,content_path,'world-data'))
    save('episodes/ep017-assets.json',dict(repository='zhipijun1996/gunman-rush',assets=assets,documents=docs,source_deliveries={'demo':dict(repository='zhipijun1996/video_rush',artifact_id=14013879848,sha256=ARCHIVE,episode='ep016-r2',format='gameplay_captures_v1',root='episodes/ep016-r2')}))
    rows=[]
    def shot(title,voice,ids,evidence,**kw):
        if isinstance(ids,str):ids=[ids]
        s=dict(id=f's{len(rows)+1:02}',chapter=str(1+len(rows)//6),title=title,narration=voice,assets=ids,offsets=[0]*len(ids),prs=[],evidence=evidence,transition='cut',claim_type='developer_testimony_and_personal_design_reflection',fact_check='User testimony for experience and causes; exact source for implementation state. No fabricated playtest quotes, bug footage or claim that the rebuild is fun/finished.')
        if all(next(a for a in assets if a['id']==id)['origin']=='editorial' for id in ids):s['presentation']='animated_diagram'
        elif len(ids)>1:s.update(presentation='montage',montage_weights=[1/len(ids)]*len(ids))
        s.update(kw);rows.append(s)
    shot('好久没更新了','好久没更新了。之前我做出了一个 Demo。结果朋友玩完，我自己又反复玩了几遍，越玩越觉得：不对，地基好像没打好。',['broken_bridge','patrol'],['user','historical-demo'],emphasis='Demo 做出来了，我却想停下来')
    shot('当时以为，终于有样子了','风铃平原，一个完整区域，加上两个 Boss。当时想着，终于能拿给别人玩了。但真的让人进来，问题一下就暴露出来了。',['dual_carriers','clockheart'],['user','historical-demo'],emphasis='有内容了，不代表体验完整了')
    shot('试玩之后的问题','卡死的 Bug 很多，美术放在一起不协调。跳跃难度太大，路线又没什么引导。朋友容易迷路，我自己熟悉地图，反而不容易发现他们会卡在哪里。','problems',['user'])
    shot('难，不应该难在看不懂','我想做的是反冲跳跃，是跨过难关之后的爽感。但如果连下一步往哪跳、走错了怎么回来都不清楚，那不一定是挑战，也可能只是我没把关卡讲明白。',['p10','street'],['user','historical-demo'],montage_weights=[.65,.35])
    shot('现在回头看','现在回头看，我有点为了做出 Demo，急着把内容往里塞。房间接上了，Boss 加上了，就觉得快成了。基础没稳，最后拼出来的，还是一个自己都不满意的低质量 Demo。','foundation',['user'])
    shot('先把问题拆开','所以这次，我想先停下来重新想。最重要的两件事：房间之间，玩家为什么要往前走；房间里面，到底有什么值得玩的。','layers',['user'])
    shot('先重想整个世界','路线的问题，光在某个路口加个箭头，恐怕不够。最近我一直在重新设计整个世界的房间连接：从哪进，通向哪，什么时候绕回来，沿途能看见什么。','atlas',['user','world-data','channel'])
    shot('引导不等于只留一条路','我也不想把探索做成跟着箭头走。希望主路有能记住的目标，支路有值得绕过去的东西。玩家可以自己选，但至少知道，自己在为什么探索。','route',['user','design-goal'])
    shot('回访也得有意思','有些地方，第一次先看见，暂时过不去。拿到新能力，再回来开出一条近路。我希望玩家能认出：哦，原来这里是通的。而不是又在同一片地方迷路。','revisit',['user','design-goal'])
    shot('再回到房间里面','但世界图画得再完整，也不等于里面的房间好玩。这回我想借鉴一点马里奥制造的思路：先设定一套机关库，再用这些机关组合玩法和关卡。','library',['user','mechanisms'])
    shot('先做清楚一条规则','比如射击风铃，门就打开。先让玩家在安全的位置，看清楚打哪儿、什么东西发生变化。失败之后怎么重试，也跟机关本身一起设计。','bell',['mechanisms','design-goal'])
    shot('再变化和组合','懂了这个规则，再加一个移动平台，或者让它和反冲跳跃配合。难度一点点往上长，而不是每进一间房，就突然换一套完全不一样的规则。','progression',['mechanisms','design-goal'])
    shot('一致，不等于重复','这样我希望，同样的机关，不管换到哪个区域，基本反应都一致。变化放在空间、组合和节奏里。玩家不用重新猜规则，我和 AI 也有同一套依据。','consistency',['user','mechanisms'])
    shot('不是换个库，就自动好玩','当然，做个机关库，不会自动长出好关卡。平台怎么摆，怎么引导，哪里该紧张，哪里能歇一下，还是得我自己设计，再进游戏里一遍遍试。','next',['user','mechanisms'])
    shot('现在还在重做','现在，基础机关已经有了能运行的测试场景，世界连接也在重新梳理。但重做版的正式新关卡，还在起步。能运行，和玩起来舒服，真的是两回事。','status',['current','mechanism-status'])
    shot('先认真做好一小段','接下来我不想再急着把整张图铺满。先认真做一小段，让人走得明白，玩得顺畅，再请朋友来试。哪里不舒服，就回去改，别急着给自己判定完成。',['repair','broken_bridge'],['user','historical-demo'],offsets=[3,7],montage_weights=[.72,.28])
    shot('这次先把地基补上','之前做的东西，要推翻，肯定舍不得。但我还是想把这个游戏做好。现在也没想明白所有答案，先往下试试。如果你也做过关卡，或者玩我的 Demo 迷过路，欢迎给我点建议。',['dual_carriers','patrol'],['user','historical-demo'],offsets=[10,7],emphasis='这次，先把地基补上')
    title='两个 Boss 都做了，我却决定先停下来 | 【失序之钟】独游折腾记 ep16【B站AI创造公开赛】'
    spec=dict(schema_version=2,episode='ep017',title=title,title_candidates=['Demo 做完才发现：我把地基给忘了 | 【失序之钟】独游折腾记 ep16【B站AI创造公开赛】'],repository='zhipijun1996/gunman-rush',asset_spec='episodes/ep017-assets.json',story_ids=['S_DEMO_FOUNDATION_01'],voice='zh-CN-YunxiNeural',rate='+5%',playback_speed=1.02,display_chapters=False,target_duration=[180,300],game_audio_gain=0,music_gain=.13,editorial_status='source_checked_human_phone_review_pending',shots=rows,
      evidence=[dict(id='user',kind='user_testimony',text='2026-11-26 user: Demo had two bosses and Plains; friends and repeated personal play exposed softlocks, incoherent art, excessive difficulty, poor guidance and getting lost. Rushed a low-quality Demo; reconsider world connections and use mechanism-library-first room design. These are testimony, not independently reproduced bug reports.'),dict(id='historical-demo',kind='verified_prior_native_captures',commit=OLD,artifact_id=14013879848,archive_sha256=ARCHIVE,text='Raw recordings from production ep016-r2 / public ep15. Exact source file hashes, native traces and source receipts preserved. Independent room starts; no new bug reproduction implied.'),dict(id='design-goal',kind='editorial_interpretation',text='Concrete examples explain intended approach, not documented private epiphanies or proof of implemented fun.')]+[dict(d,kind='pinned_repository_document') for d in docs],
      research_scope=dict(repository='zhipijun1996/gunman-rush',main_commit=MAIN,mechanism_branch='feat/basic-mechanism-library',mechanism_commit=MECH,mechanism_pr=165,mechanism_pr_status='open_not_merged_at_research',inspected_prs=[154,155,156,157,158,159,162,163,164,165],coverage='Targeted continuation research of current main, recent PRs, important open world/art/editor branches and exact library documents; not a fresh full-history scan.',limitations=['Subjective feedback and Demo bug frequency supplied by developer, not reproduced here.','Old recordings are not current rebuilt rooms.','PR165 is an open branch; test scenes are not a finished new world.']),
      cover_assets=['p10','patrol'],cover=dict(layout='diagram',background=BG,elements=[text(110,150,'失序之钟 · 独游折腾记 ep16',42,CYAN),text(100,300,'Demo 做出来了',113),text(100,480,'地基却没打好',117,GOLD),text(110,720,'两个 Boss 之后，决定先停下来',49,WHITE),text(110,860,'内测复盘 / 世界路线 / 机关库',37,MUTED)]),
      comparison='Original old Demo clips versus labelled current planning diagrams. No matched before/after, reproduced bugs, completed rooms or successful experiential acceptance implied.',comparison_review='是否像一次真实个人复盘；是否分清用户反馈、旧Demo、世界规划、机关测试；规则统一是否讲清；结尾不把重做说成成功。',
      bilibili_body='好久没更新了。\n\n之前做出了包含风铃平原和两个 Boss 的 Demo，但朋友内测和自己反复试玩后，发现卡死、美术不协调、难度和路线引导都有很多问题。现在回头看，是地基还没打好，就急着想把 Demo 做出来。\n\n这期聊聊我的反思，以及最近准备怎么改：重新梳理整个世界的房间连接，房间里借鉴马里奥制造的编辑思路，先做机关库，再组合玩法与关卡。\n\n目前仍在重做和试验，尚未做出满意的新关卡。画面包含上一版 Demo 的原始录屏选段，以及明确标注的规划与原理示意；不把示意图当实机。\n\n如果你也做过关卡，或者试玩时迷过路，欢迎给我点建议。AI辅助开发和视频制作，中文AI配音。\n\n#B站AI创造公开赛# #独立游戏# #类银河恶魔城# #Godot# #失序之钟#',
      rights=dict(project='User-owned game; original Underworld Tileset / Asouris notice retained, project use authorized.',diagrams='Original editorial vectors; not Mario footage or gameplay.',narration='Microsoft Edge Yunxi, synthetic voice; service terms apply.',font='Noto Sans CJK, SIL OFL',music='Original procedural score, no external samples; provenance generated by tools/ep017_job.py.'))
    save('episodes/ep017.json',spec)
    stories=json.loads((ROOT/'research/stories.json').read_text());stories=[s for s in stories if s['id']!='S_DEMO_FOUNDATION_01']
    stories.append(dict(id='S_DEMO_FOUNDATION_01',event='Demo内测后回头补世界与机关基础',date='2026-11-26',background='Previous public Demo contains Plains and two bosses.',conflict='Scope reached before experience was satisfactory; developer reports softlocks, art and navigation/difficulty problems.',attempts='Reconsider whole-world connections; define consistent mechanism library before composing rooms.',result='Rebuild underway; no new finished room or experiential pass claimed.',truth_status='developer_testimony_and_work_in_progress',evidence_status='testimony_and_pinned_main_open_pr_documents',commit=MAIN,base_commit=OLD,pr=[163,164,165],branch='feat/basic-mechanism-library',associated_media='ep016-r2 native captures, authored animated SVGs',recordability='original_demo_recordings_recovered',video_potential='Specific confession and two-level design shift; unfinished result retained.'))
    save('research/stories.json',stories)
    print('Authored',len(rows),'shots;',sum(len(s['narration']) for s in rows),'Chinese text characters')


if __name__=='__main__':main()
