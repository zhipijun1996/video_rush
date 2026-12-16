"""ep17 second edit. Workflow is the subject, room experiments supply evidence."""
import subprocess
import shutil
import cairosvg
from tools.ep018_job import ROOT, BASE, GAME, inputs, read, write, sha, make_score, produce

OUT=ROOT/'build/episodes/ep018-r2'
SPEC=read(ROOT/'episodes/ep018-r2.json')
REV=SPEC['research_scope']['workflow']
MINT='#8bf0d2'
GOLD='#ffcf82'
INK='#101c29'
WHITE='#fff6e4'
BLUE='#a8c9fd'
RED='#ff9983'


def chart(num, title, rows, layout='path', starts=(.06,.34,.64)):
    """One persistent navigation line, progressive disclosures keyed to the narration."""
    e=[]; groups=[]
    def txt(x,y,value,size,color=WHITE,width=1650,**kw):
        e.append(dict(type='text',x=x,y=y,text=value,size=size,bold=True,color=color,width=width,**kw))
    def rect(x,y,w,h,c,fill='#1c3443',**kw):
        e.append(dict(type='rect',bounds=[x,y,w,h],stroke=c,fill=fill,radius=24,**kw))
    def arrow(points,**kw):
        e.append(dict(type='line',points=points,width=5,arrow=True,color=BLUE,**kw))
    stage=0 if num<9 else 1 if num<13 else 2 if num<18 else 3 if num<23 else 4
    for j,name in enumerate(['出题','分工','选稿','试走与审核','美术']):
        active=j==stage
        x=115+j*342
        rect(x,144,304,68,MINT if active else '#294457',MINT if active else '#182b39')
        txt(x+28,160,f'0{j+1}    {name}',34,INK if active else '#9eb8c4',260)
    txt(118,274,title,69,GOLD)
    for i,(label,reason) in enumerate(rows):
        key='step'+str(i)
        groups.append({'id':key,'start':starts[i],'travel':.09,'fade':.03,'from':[0,54]})
        g={'group':key}
        col=[MINT,BLUE,GOLD][i]
        if layout=='split':
            x=110+870*i
            rect(x,425,816,302,col,**g)
            txt(x+45,488,label,57,col,730,**g)
            txt(x+45,611,reason,50,WHITE,730,**g)
        elif layout=='tree':
            y=398+163*i
            if not i:
                rect(115,537,466,162,GOLD)
                txt(161,589,'本轮任务',60,GOLD,390)
            arrow([(581,618),(686,618),(686,y+64),(794,y+64)],**g)
            rect(806,y,1000,130,col,**g)
            txt(846,y+39,label,48,col,290,**g)
            txt(1160,y+41,reason,44,WHITE,610,**g)
        elif layout=='path':
            x=110+580*i
            if i:arrow([(x-78,606),(x-10,606)],**g)
            rect(x,450,490,304,col,**g)
            txt(x+35,502,label,55,col,425,**g)
            txt(x+35,632,reason,42,WHITE,425,**g)
        else:
            y=405+158*i
            rect(115,y,1688,127,col,**g)
            txt(166,y+39,label,46,col,444,**g)
            txt(658,y+39,reason,46,WHITE,1100,**g)
    return dict(id=f'flow{num}',origin='editorial',kind='editorial_diagram',truth='流程解读与假设例子，非游戏画面或原始对话。',
                display_label='我的制作流程   /   示意',rights='Video Rush original',
                graphic=dict(layout='diagram',background=INK,elements=e,motion_groups=groups))


def diagrams():
    return [
        chart(6,'谁在什么时候，应该知道什么？',[('构思时','先收起旧答案'),('选定后','再给区域资料'),('验收时','分开看体验和需求')]),
        chart(7,'一份旧文档，拆成三份不同的东西',[('硬要求','必须做的事'),('体验设想','允许被替换'),('过去的做法','留到后面比较')],'tree'),
        chart(8,'拿一间连战房试试',[('一定要保留','第一波结束，两扇门仍然关闭'),('可以商量','希望玩家感到紧张'),('先不给作者','旧敌群、坐标、镜头倍率')],'rows',(.09,.43,.72)),
        chart(9,'主助手负责派活，谁来做决定？',[('主助手','拆任务、派活、收结果'),('创意总监','选方案、决定是否返工'),('独立审核','另找没参与创作的助手')],'tree',(.05,.47,.72)),
        chart(10,'新开对话，不把整段历史搬过去',[('给谁','每位作者独立开工'),('带什么','一份流程、一个 Skill、必要事实'),('缺资料怎么办','说清缺什么、影响什么，按需补充')],'rows',(.02,.32,.72)),
        chart(12,'按需要开工，一人想完整间房',[('一稿','方向已经清楚'),('两稿','试两种不同想法'),('四稿','分头探索，互不看稿')],'tree',(.04,.34,.5)),
        chart(14,'先记下第一眼，再揭晓说明',[('第一眼','我会往哪里走？'),('封存判断','暂时不看攻略'),('揭示意图','知道后就回不去了')],'path',(.02,.23,.53)),
        chart(15,'两位顾问各看各的，先不对答案',[('空间顾问','从这里看得到出口吗？'),('玩法顾问','掉下去还能怎么选？')],'split',(.13,.54)),
        chart(19,'审核同一间房，为什么要给两份资料？',[('无提示首遇','只看玩家看得到的东西'),('特殊职责复核','拿原始需求，逐项找证据')],'split',(.19,.56)),
        chart(20,'假如连战房变成了一条风景小路……',[('只看眼前','这条路走得真舒服'),('再看原题','我那两波怪呢？')],'split',(.28,.67)),
        chart(22,'一条退稿意见，怎样才算处理完？',[('记录问题','时刻、影响、复测条件'),('原作者修','换人独立复查'),('重新验证','改动影响到哪一步？')],'path',(.02,.42,.67)),
        chart(23,'正式美术，等这一版灰盒过审再开工',[('先收证据','实走、首遇、专审'),('总监裁决','核对当版授权'),('再画细节','先试关键机位')],'path',(.01,.22,.47)),
        chart(27,'我现在给自己留了两句提醒',[('出题','别把答案塞进去'),('验收','别忘了原来的题目')],'split',(.16,.41))
    ]


def main():
    spec=inputs()
    used={k for s in SPEC['shots'] for k in s['assets']} | set(SPEC['cover_assets'])
    art=[a for a in spec['assets'] if a['id'] in used]
    art.extend(diagrams())
    for name in ['01','02','revision']:
        path='experiments/crosswind/study/'+name+'.svg'
        key='p07_'+name
        raw=subprocess.check_output(['git','-C',GAME,'show',REV+':'+path])
        out=BASE/(key+'.png')
        cairosvg.svg2png(bytestring=raw,write_to=str(out),output_width=1920,output_height=856)
        art.append(dict(id=key,origin='experiment_capture',commit=REV,path=path,capture=out.name,
                        producer_blob=subprocess.check_output(['git','-C',GAME,'rev-parse',REV+':'+path],text=True).strip(),
                        kind='design_sketch',sha256=sha(out),display_label='P07   /   '+('改稿' if name=='revision' else '初稿 '+name)+' · 空间草图',
                        truth='P07 匿名阶段实际草图，不证明新版连战要求已实现。',rights=SPEC['rights']['project']))
    assert {a['id'] for a in art}==used
    write(ROOT/SPEC['asset_spec'],dict(repository=SPEC['repository'],assets=art))
    evidence=OUT/'source-evidence'
    evidence.mkdir(parents=True,exist_ok=True)
    for file in ['pr/build/art2/film/rescue.csv','v/road/trace.csv','v/sunset/high/log']:
        shutil.copyfile(BASE/file,evidence/file.replace('/','-'))
    if sha(BASE/'pr/build/art2/film/rescue.csv')!='052a6a0bc3b869202382e159c78906b96c4774c9b2afc48554f1e07d5893871e':
        raise ValueError('A2 trace mismatch')
    music=evidence/'piano.wav'
    if not music.exists():
        prior=ROOT/'build/episodes/ep018/source-evidence/piano.wav'
        if prior.exists():shutil.copyfile(prior,music)
        else:make_score(music,310)
    produce(ROOT/'episodes/ep018-r2.json',GAME,output=OUT,music=str(music),
            music_license='Original Video Rush procedural piano, tools.ep017_job.make_score, no samples.')


if __name__=='__main__':main()
