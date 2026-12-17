"""Two-minute ep17. Voice script approved before production, version four."""
import shutil
import subprocess
from PIL import ImageFont
from video_rush.graphics import font
from tools.ep018_job import ROOT, BASE, GAME, inputs, read, write, sha, produce

JOB = ROOT/'episodes/ep018-r4.json'
OUT = ROOT/'build/episodes/ep018-r4'
INK, WHITE, MINT, GOLD, GRAY = '#101d2a', '#eff4f5', '#78ead0', '#ffcd82', '#aac1d5'


def mind(number):
    """One visual grammar, full map → branches → full map → decision sequence."""
    elements, groups = [], []
    def group(start, dx=0):
        name = 'node'+str(len(groups))
        groups.append(dict(id=name,start=start,travel=.078,fade=.035,**{'from':[dx,0 if dx else 30]}))
        return dict(group=name)
    def text(cx,y,value,size=46,c=WHITE,**kwargs):
        width = ImageFont.truetype(font(True),size).getlength(value)
        elements.append(dict(type='text',x=round(cx-width/2),y=y,text=value,size=size,
                             width=round(width)+6,bold=True,color=c,**kwargs))
    def line(points,color,**kwargs):
        elements.append(dict(type='line',points=points,width=5,color=color,**kwargs))
    def box(cx,cy,w,h,c,**kwargs):
        elements.append(dict(type='rect',bounds=[cx-w//2,cy-h//2,w,h],radius=24,
                             fill=c,stroke=c,**kwargs))
    def leaves(cx,y,side,c,rows,times):
        end=cx+side*110
        for i,((title,sub),start) in enumerate(zip(rows,times)):
            ty=y+(i-1)*198
            g=group(start,-side*42) if start is not None else {}
            line([(cx,y),(end,y),(end,ty),(end+side*60,ty)],c,**g)
            box(end,ty,18,18,c,**g)
            text(end+side*316,ty-59,title,46,c,**g)
            text(end+side*316,ty+14,sub,36,WHITE,**g)
    if number in (5,10):
        text(960,153,'怎么让 AI 想得开，又做得像同一个游戏？',61)
        for side,c,title,sub,rows,ts in [
            (-1,MINT,'01   发散','独立构思',[('保留条件','门在哪儿？'),('隔离旧图','先不看旧解法'),('同题四稿','各画一整间房')],[.18,.26,.34]),
            (1,GOLD,'02   收束','统一取舍',[('区域节奏','上一间玩了什么？'),('先看图','不看作者解释'),('实际验证','放回游戏里试')],[.58,.67,.76])]:
            x=960+side*267
            g=group(ts[0]-.09,-side*28) if number==5 or side>0 else {}
            line([(960,555),(x,555)],c,**g)
            box(x,555,215,88,c,**g)
            text(x,533,title,41,INK,**g)
            text(x,638,sub,38,c,**g)
            leaves(x+side*105,555,side,c,rows,ts if number==5 or side>0 else [None]*3)
        box(960,555,265,150,WHITE)
        text(960,500,'同一道题',48,INK)
        text(960,580,'分配上下文',34,INK)
    elif number==8:
        text(960,148,'四个独立会话，互相看不到答案',62)
        box(960,336,504,106,MINT)
        text(960,308,'同一份房间要求',53,INK)
        for i in range(4):
            x=313+431*i
            g=group(.08+.112*i)
            line([(960,389),(960,463),(x,463),(x,569)],MINT,**g)
            box(x,607,286,88,'#204542',**g)
            text(x,584,f'助手   0{i+1}',45,MINT,**g)
            text(x,717,f'整房草图   {i+1}',40,WHITE,**group(.63+.05*i))
    else:
        heading,root,caption,c,rows,ts={
            7:('构思时，给它看多少资料？','主助手','拆出必要信息',MINT,
               [('要解决的问题','为什么愿意绕远路？'),('必须保留','房间尺寸、出入口、玩家能力'),('暂时收起','旧地图、机关清单、聊天记录')],[.07,.28,.57]),
            11:('为什么要留一份长期记忆？','区域总监','同一区域持续跟进',GOLD,
                [('设计师独立想','总监记住相邻房间'),('假设上一间刚爬完塔','下一间还要爬吗？'),('放回整段路线里选','避免重复同一种挑战')],[.09,.47,.73]),
            12:('把选稿顺序写进 Skill','选稿','保留第一反应',GOLD,
                [('01    只看无字草图','不提前透露玩法'),('02    记下第一眼','我想往哪儿走？'),('03    再看设计说明','和作者的预期一样吗？')],[.27,.50,.72])
        }[number]
        text(960,154,heading,62)
        box(445,551,432,131,c)
        text(445,520,root,60,INK)
        text(445,674,caption,38,c)
        for i,((a,b),time) in enumerate(zip(rows,ts)):
            y=343+210*i
            g=group(time,-48)
            line([(661,551),(821,551),(821,y),(939,y)],c,**g)
            box(821,y,20,20,c,**g)
            text(1339,y-60,a,52,c,**g)
            text(1339,y+26,b,44,WHITE,**g)
    return dict(id='mind'+str(number),origin='editorial',kind='editorial_diagram',
                truth='流程示意，爬塔为假设',display_label='创作流程   /   示意',
                rights='Video Rush original',graphic=dict(layout='diagram',background=INK,
                                                         elements=elements,motion_groups=groups))


def main():
    spec=read(JOB)
    music=spec['music_asset']
    song=ROOT/music['path']
    song.write_bytes(subprocess.check_output(['git','-C',GAME,'show',music['commit']+':'+music['source_path']]))
    if sha(song)!=music['sha256']:
        raise ValueError('Wrong V45 BGM')
    used=set(spec['cover_assets']).union(*(s['assets'] for s in spec['shots']))
    assets=[a for a in inputs()['assets'] if a['id'] in used]
    assets.extend(mind(n) for n in [5,7,8,10,11,12])
    if used!={a['id'] for a in assets}:
        raise ValueError('Missing media')
    write(ROOT/spec['asset_spec'],dict(repository=spec['repository'],assets=assets))
    evidence=OUT/'source-evidence'
    evidence.mkdir(parents=True,exist_ok=True)
    for f in ['pr/build/art2/film/rescue.csv','v/road/trace.csv','v/sunset/high/log']:
        shutil.copyfile(BASE/f,evidence/f.replace('/','-'))
    if sha(BASE/'pr/build/art2/film/rescue.csv')!='052a6a0bc3b869202382e159c78906b96c4774c9b2afc48554f1e07d5893871e':
        raise ValueError('A2 trace mismatch')
    produce(JOB,GAME,output=OUT)


if __name__=='__main__':
    main()
