"""Draw the page fault lesson at 1600×900. All diagrams are original vector primitives."""
from functools import lru_cache
from math import sin, cos, pi, hypot, atan2
from pathlib import Path
import json
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from lesson import CHAPTERS, LINES, FPS, display_line

W,H = 1600,900
WHITE, SOFT, DIM = "#f6faf5","#aec7d1","#587a86"
Y,G,BLUE,RED = "#ffcf67","#60f3c1","#8acaff","#ff897b"
INK,DEEP,TEAL = "#102433","#091924","#164c4c"
KAI="fontroot/usr/share/fonts/truetype/arphic/ukai.ttc"
SANS="fontroot/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"
NUM="/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
timeline=json.loads(Path("timeline.json").read_text()) if __name__=="__main__" else []
total=sum(n for _,n in timeline)

def board():
    y,x=np.mgrid[:H,:W]
    light=np.exp(-((x-780)**2/920**2+(y-320)**2/560**2))
    noise=np.random.default_rng(7).normal(0,.82,(H,W))
    data=np.stack([base+gain*light+noise for base,gain in [(9,9),(23,21),(33,24)]],axis=-1)
    im=Image.fromarray(np.uint8(data.clip(0,255)))
    pen=ImageDraw.Draw(im)
    for r in range(103,746,32):
        for c in range(31,W,32):
            pen.ellipse((c,r,c+1,r+1),fill="#29434e")
    pen.rectangle((0,750,W,H),fill="#081722")
    return im

paper=board()

def unit(v):
    return max(0,min(1,v))

def ease(v):
    v=unit(v)
    return v*v*(3-2*v)

def at(start,duration=.55):
    return ease((t-start)/duration)

@lru_cache(maxsize=500)
def label(s,size,color,face):
    font=ImageFont.truetype(face,size)
    width=round(font.getlength(s))+12
    im=Image.new("RGBA",(width,size*2))
    pen=ImageDraw.Draw(im)
    pen.text((6,size),s,anchor="lm",font=font,fill=color,stroke_width=1 if face==KAI and size>=39 else 0)
    return im.crop(im.getbbox())

def text(x,y,s,size=44,c=WHITE,face=KAI,p=1):
    if p<=0:return
    tile=label(str(s),size,c,face)
    left=round(x-tile.width/2)
    if p<1:
        tile=tile.crop((0,0,max(1,round(p*tile.width)),tile.height))
        dot(left+tile.width,y+size*.33,4,c)
    im.paste(tile,(left,round(y-tile.height/2)),tile)

def box(x,y,w,h,fill,edge=None,r=12,width=3):
    d.rounded_rectangle((x,y,x+w,y+h),r,fill,edge,width)

def line(x,y,a,b,c=WHITE,w=4):
    d.line((x,y,a,b),fill=c,width=w)

def dot(x,y,r,c):
    d.ellipse((x-r,y-r,x+r,y+r),fill=c)

def mark(x,y,w,c,p):
    if p>0:
        path=[(x+w*j/90,y+2*sin(j*.15)-4*sin(j*pi/90)) for j in range(1+round(p*90))]
        d.line(path,fill=c,width=5)
        dot(*path[-1],4,c)

def arrow(points,p,c=Y,flow=0):
    if p<=0:return
    lengths=[hypot(b[0]-a[0],b[1]-a[1]) for a,b in zip(points,points[1:])]
    total=sum(lengths)
    def locate(s):
        for i,l in enumerate(lengths):
            a,b=points[i:i+2]
            if s<=l or i==len(lengths)-1:
                return (a[0]+(b[0]-a[0])*s/l,a[1]+(b[1]-a[1])*s/l,atan2(b[1]-a[1],b[0]-a[0]))
            s-=l
    end=total*p
    for a in range(0,int(end),28 if c==Y else 6):
        b=min(a+(17 if c==Y else 7),end)
        line(*locate(a)[:2],*locate(b)[:2],c,5 if c==Y else 7)
    x,y,r=locate(end)
    for q in [-.55,.55]:
        line(x,y,x-21*cos(r+q),y-21*sin(r+q),c,6)
    if flow and p==1:
        for j in range(3 if c==G else 1):
            x,y,_=locate(total*((flow+j/3)%1))
            dot(x,y,12,c)
            dot(x,y,6,WHITE)

def ring(x,y,w,h,p,c=Y):
    if p<=0:return
    path=[]
    for j in range(round(p*132)+1):
        r=j*pi/62-.45
        path.append((x+cos(r)*(w+2*sin(r*5)),y+sin(r)*(h+2*sin(r*3))-cos(r)*5))
    d.line(path,fill=c,width=5)
    if p<1:dot(*path[-1],6,WHITE)

def cpu(x,y,reg=None):
    # Package, pins and exposed heat spreader.
    for i in range(-100,101,20):
        for side in [-1,1]:
            line(x+i,y+side*80,x+i,y+side*102,"#d9b56e",9)
    for i in range(-60,61,20):
        for side in [-1,1]:
            line(x+side*128,y+i,x+side*149,y+i,"#d9b56e",9)
    box(x-133,y-84,266,178,"#071824","#42728b",16)
    box(x-132,y-89,264,174,"#244460","#93bac9",15)
    for i in range(-3,4):
        dot(x+i*22,y-76,3,BLUE)
    box(x-111,y-62,222,126,"#aec9d4","#dcf5fb",9)
    box(x-104,y-55,208,112,"#d1e2e5","#f5fefb",7,2)
    text(x,y-26,"CPU",41,INK,NUM)
    box(x-94,y+2,188,46,INK,None,6)
    label_text = "地址翻译" if reg is None else "可调度" if reg=="…" else "寄存器  "+str(reg)
    text(x,y+25,label_text,30,G if reg is not None else WHITE,SANS)

def ram(x,y,loaded=False):
    box(x-215,y-59,430,122,"#123939","#58bb9d",6)
    for j in range(38):
        if j!=17:line(x-201+j*11,y+44,x-201+j*11,y+62,"#d8b468",8)
    for i in range(8):
        a=x-197+i*50
        box(a,y-39,40,66,"#18333a" if not loaded else "#144e48",G if loaded else "#759e9c",4,2)
        for z in range(3):
            line(a+9,y-19+9*z,a+29,y-19+9*z,"#568488" if not loaded else G,2)
    for a in [x-207,x+207]:dot(a,y,4,INK)

def disk(x,y):
    box(x-127,y-76,254,162,"#122638","#7d96ae",18)
    box(x-127,y-84,254,161,"#36516a","#b5cdd8",17)
    box(x-106,y-65,212,113,"#174954","#7799a3",8)
    for k in range(3):
        box(x-94+64*k,y-52,54,58,"#0c202f","#7a9ba9",5,2)
    for a in [-1,1]:
        for b in [-1,1]:dot(x+a*113,y+b*66,4,"#e0e8ed")
    text(x,y+27,"SSD",28,WHITE,NUM)
    for k in range(13):line(x-76+12*k,y+60,x-76+12*k,y+76,Y,7)

def folder(x,y):
    box(x-74,y-53,68,35,"#ca9145",Y,9)
    box(x-74,y-38,148,90,"#cb924a",Y,9)
    box(x-53,y-55,106,87,WHITE,"#cff0fa",5)
    for row in range(3):line(x-36,y-42+row*12,x+30,y-42+row*12,DIM,3)
    box(x-76,y-10,152,70,Y,"#ffe4a7",9)
    text(x,y+24,"文件",34,INK)

def kernel(x,y):
    # A gear cut into a blue enamel medallion.
    pts=[]
    for j in range(48):
        a=j*pi/24
        r=79 if j%4 in (1,2) else 65
        pts.append((x+r*cos(a),y+r*sin(a)))
    d.polygon(pts,fill="#295274",outline=BLUE,width=3)
    dot(x,y,49,DEEP)
    text(x,y,"内核",36,WHITE)

def page(x,y,zoom=1):
    # A 64 x 64 grid; each cell represents one byte.
    u=6*zoom
    box(x-10,y-10,64*u+20,64*u+20,"#143e42",G,13)
    for i in range(65):
        c="#43847e" if i%8==0 else "#235856"
        line(x+i*u,y,x+i*u,y+64*u,c,1)
        line(x,y+i*u,x+64*u,y+i*u,c,1)
    box(x+12*u,y,u,u,Y,None,1)

def stripe(y,pick=False,value=False):
    x=200
    for i in range(16):
        a=x+i*66
        chosen=i==12 and pick
        box(a,y,61,78,"#14534f" if chosen else "#152f40",G if chosen else "#638596",5,3)
        if chosen or i in [0,1,2,11,13,15]:text(a+30,y+105,i,29,Y if chosen else SOFT,NUM)
        if chosen:text(a+30,y+38,"42" if value else "?",35,G,NUM)
    text(1308,y+38,"…",44,SOFT)
    box(1350,y,61,78,"#152f40","#638596",5,3)
    text(1380,y+105,"4095",28,SOFT,NUM)

def frame(title):
    text(800,150,title,61)
    mark(710,194,180,G,1)

def intro():
    frame("只读 1 个字节，为什么要搬一整页？")
    page(225,267)
    text(420,705,"一页 ＝ 4096 字节",43,G)
    if t<1:
        ring(301,271,29,28,at(.1,.22))
        arrow([(342,265),(710,265),(936,415)],at(.2,.4),G)
        box(989,342,216,205,"#12463f",G,14)
        text(1097,446,"?",128,Y,NUM)
        text(1097,620,"我要的 1 个字节",46,Y)
        ring(1097,445,145,143,at(.61,.36))
    else:
        cpu(1150,402,"?")
        text(1150,567,"读指令",52)
        text(1150,646,"等这个字节",41,Y,p=at(1.2))
        arrow([(613,416),(977,416)],at(1.12,.56),G,t*1.85)
        if t>=2:
            text(809,363,"数据流",38,G)
            arrow([(974,500),(926,500),(730,580),(626,580)],at(2.04,.35),Y,t*1.5)
            text(798,623,"控制流",38,Y)

def split():
    frame("虚拟地址里，藏着两个数")
    for j in range(4):
        x=200+307*j
        hit=j==1 and t>=4
        box(x,260,285,122,"#14534f" if hit else "#183647",G if hit else DIM)
        for i in range(5):
            line(x+22+28*i,280,x+36+28*i,280,G if hit else DIM,3)
        text(x+140,325,"虚拟页 "+str(j+4),43,G if hit else WHITE)
    if t<4:
        line(510,425,790,425,Y)
        for x in [510,790]:line(x,412,x,437,Y)
        text(650,486,"4096 字节",47,Y,p=at(3.08,.38))
        text(800,622,"每一页，都从偏移 0 开始数",50,p=at(3.45,.44))
    elif t<5:
        line(507,389,200,473,G,3)
        line(792,389,1411,473,G,3)
        stripe(476,t>4.28)
        ring(1022,521,48,67,at(4.27,.32))
        text(1023,669,"偏移 12",48,Y,p=at(4.52,.26))
    else:
        text(307,508,"虚拟地址",45,SOFT)
        text(483,510,"=",58,WHITE,NUM)
        text(575,510,"5",72,BLUE,NUM,p=at(5,.15))
        text(803,510,"× 4096",64,WHITE,NUM,p=at(5.08,.23))
        text(1020,510,"+",60,WHITE,NUM,p=at(5.29,.11))
        text(1131,510,"12",68,Y,NUM,p=at(5.35,.14))
        text(1356,510,"= 20492",52,WHITE,NUM,p=at(5.52,.3))
        if t>=6:
            ring(575,511,57,66,at(6,.28),BLUE)
            text(575,650,"页号 → 页框号",44,BLUE,p=at(6.06,.29))
            ring(1132,511,75,66,at(6.35,.3))
            text(1132,650,"偏移不变",44,Y,p=at(6.54,.3))


def machine():
    updated=t>=16.62
    loaded=t>=14.82
    cpu(275,261,"…" if 13.48<t<17.5 else None)
    text(274,407,"进程等待" if 13.48<t<17.5 else "读虚拟页 5",38,SOFT)
    box(987,144,532,225,"#132e3e",DIM,15)
    text(1253,186,"页 表",44)
    line(1010,220,1496,220,DIM,2)
    for x,title,val in [(1076,"页号","5"),(1254,"存在位","1" if updated else "0"),(1429,"页框","3" if t>=16.32 else "–")]:
        text(x,255,title,33,SOFT)
        text(x,320,val,55,BLUE if x==1076 else RED if val=="0" else G if val!="–" else SOFT,NUM)
    if t<9 or t>=17.5:
        arrow([(452,251),(957,251)],at(7,.5),Y,t*1.5)
        text(708,200,"快表没命中，查页表" if t<8 else "找不到映射" if t<9 else "重试读指令",41,Y,p=at(7.04,.41))
        if 8<=t<9:
            ring(1253,321,63,47,at(8.03,.35),RED)
            text(711,349,"页不在内存",51,RED,p=at(8.38,.38))
    if t>=9:
        kernel(275,590)
        if t<11:
            arrow([(275,444),(275,495)],at(9,.3),Y,t)
            text(641,510,"缺页异常",55,RED,p=at(9,.48))
            text(689,615,"交给内核处理",45,p=at(9.5,.38))
            if t>=10:
                text(1237,480,"地址合法？",44)
                text(1237,568,"允许读取？",44,p=at(10.15,.26))
                text(1237,668,"无权限 → 报错",40,RED,p=at(10.57,.28))
                mark(1132,605,208,Y,at(10.31,.24))
        else:
            text(276,707,"操作系统",35,SOFT)
            disk(760,585)
            text(760,710,"文件所在的磁盘",35,SOFT)
            if t>=12:
                ram(1270,582,loaded)
                text(1270,710,"物理内存",35,SOFT)
                text(1270,463,"3 号页框已装入" if loaded else "预留 3 号页框",40,G if loaded else Y,p=at(12,.35))
            if t<13:
                text(696,285,"合法，允许读",47,G,p=at(11,.32))
                text(697,376,"这一页在哪？" if t<12 else "先找空闲页框",45,p=at(11.28,.33))
                if t<12:
                    ring(761,582,170,116,at(11.53,.39))
                    folder(1238,513)
                    text(1241,651,"还在磁盘上",48,Y,p=at(11.48,.27))
                else:
                    arrow([(800,416),(931,454),(1024,540)],at(12.35,.45),Y)
            if 13<=t<14:
                arrow([(381,577),(601,577)],at(13,.45),Y,t*1.4)
                text(494,516,"请求读页",37,Y)
                text(704,253,"进程暂时阻塞",47,p=at(13.29,.32))
                text(704,350,"CPU 可做别的事",41,BLUE,p=at(13.58,.29))
            if 14<=t<15:
                text(704,244,"DMA 传输",48,G)
                text(704,333,"4096 字节",51,G,p=at(14.03,.38))
                arrow([(904,588),(1038,588)],at(14,.24),G,t*2.8)
                for k in range(8):
                    if t>14.24+.07*k:
                        box(1076+50*k,547,34,58,"#36b697",G,4)
            if 15<=t<16:
                arrow([(614,570),(382,570)],at(15,.35),Y,t*1.7)
                text(497,504,"完成中断",40,Y)
                text(700,248,"设备发出通知",46,Y,p=at(15,.4))
                text(700,345,"数据已经到达",43,G,p=at(15.52,.31))
            if 16<=t<17:
                arrow([(376,551),(539,385),(772,385),(955,304)],at(16,.4),Y,t*1.6)
                text(700,240,"更新页表",51,Y)
                ring(1429,320,50,46,at(16.3,.19),G)
                ring(1254,320,52,46,at(16.62,.23),G)
            if t>=17:
                arrow([(410,620),(482,610),(482,337),(432,337)],at(17,.52),Y,t*1.8)
                text(690,416,"恢复现场",44,Y,p=at(17,.28))

def result():
    frame("同一条读指令，再试一次")
    text(220,280,"虚拟页",42,SOFT)
    box(320,228,214,104,"#204264",BLUE)
    text(427,278,"5",68,BLUE,NUM)
    arrow([(560,280),(733,280)],at(18,.33),Y)
    text(646,235,"查页表",33,Y)
    box(763,228,214,104,TEAL,G)
    text(870,277,"3",68,G,NUM,p=at(18.21,.25))
    text(1095,278,"页框号",42,G)
    text(1360,275,"偏移  "+("?" if t<19 else "12"),44,Y,p=at(18.49,.26))
    ring(1360,277,121,62,at(18.55,.24))
    if t<20:
        text(800,425,"页内偏移是多少？" if t<19 else "物理地址 ＝ 3 × 4096 ＋ 12 ＝ 12300",49,Y if t<19 else WHITE,p=at(18.32 if t<19 else 19.02,.5))
        stripe(526,t>=19)
        if t>=19:ring(1022,569,52,60,at(19,.22))
    else:
        cpu(290,552,"42" if t>20.77 else "?")
        ram(1220,561,True)
        text(1220,437,"地址 12300",43,G)
        text(1220,688,"页框 3" if t<21 else "一页 4096 字节",38,SOFT)
        text(715,463,"只取 1 字节",44,G,p=at(20,.35))
        arrow([(972,564),(469,564)],at(20.1,.51),G)
        if t<=20.77:
            x=950-at(20.17,.6)*471
            box(x-50,518,100,86,G,WHITE,12)
            text(x,561,"42",48,INK,NUM)
        else:
            ring(285,577,125,47,at(20.77,.22),G)
            text(715,649,"结果 ＝ 42",48,Y,p=at(20.74,.17))
        if t>=21:
            mark(580,507,266,G,at(21.41,.36))

def review():
    if t<24:
        frame("再读同一个地址，还需要磁盘吗？")
        cpu(260,388,"42" if t>23.48 else "?")
        ram(800,390,True)
        disk(1322,396)
        text(260,553,"处理器",42)
        text(800,551,"页框 3",42,G)
        text(1322,553,"磁盘",42,SOFT)
        text(800,647,"映射没变，页还在内存里",45,BLUE,p=at(22.24,.38))
        if t<23:
            text(1105,396,"?",73,Y,NUM,p=at(22.56,.19))
        else:
            arrow([(556,390),(428,390)],at(23.07,.26),G,t*1.7)
            line(1190,292,1452,490,RED,10)
            line(1452,292,1190,490,RED,10)
            text(800,236,"不缺页，不读盘",55,G,p=at(23,.53))
    elif t<26:
        frame("缺页，就一定要读磁盘吗？")
        kernel(268,418)
        text(268,554,"缺页异常",46)
        if t<25:
            disk(1311,414)
            text(1311,554,"读盘？",46,Y)
            arrow([(393,419),(666,419)],at(24,.38),Y)
            text(814,414,"?",117,Y,NUM,p=at(24.29,.3))
            text(815,625,"先看这一页的内容从哪来",44,SOFT,p=at(24.52,.37))
        else:
            text(802,260,"新匿名页 · 首次读取",46,BLUE)
            arrow([(394,415),(539,415)],at(25,.35),Y)
            for j in range(6):
                box(567+j*78,369,72,90,TEAL,G,8)
                text(603+j*78,412,"0",48,G,NUM,p=at(25.13+.05*j,.15))
            text(797,548,"只读零页",41,G)
            arrow([(1055,415),(1133,415)],at(25.4,.28),G)
            cpu(1320,417,"0" if t>=25.64 else "?")
            text(800,665,"可以直接映射零页，无需读盘",45,G,p=at(25.53,.4))
    else:
        frame("跟住两条线，就能讲清一次缺页")
        text(230,304,"控制流",58,Y)
        text(549,304,"处理器",45)
        text(960,304,"内核",48)
        text(1368,304,"重试指令",45)
        arrow([(656,305),(868,305)],at(26,.18),Y,t*1.8)
        arrow([(1060,305),(1230,305)],at(26.16,.2),Y,t*1.8)
        text(230,539,"数据流",58,G,p=at(26.28,.18))
        text(549,539,"磁盘",47,p=at(26.28,.18))
        text(960,539,"内存",47,p=at(26.43,.14))
        text(1368,539,"寄存器",47,p=at(26.57,.14))
        arrow([(656,540),(868,540)],at(26.33,.18),G,t*1.9)
        arrow([(1060,540),(1230,540)],at(26.51,.18),G,t*1.9)
        text(762,480,"一整页",35,G,p=at(26.36,.17))
        text(1145,480,"1 字节",35,G,p=at(26.54,.18))
        text(960,672,"这次读到的值是 42",47,Y,p=at(26.66,.16))

def draw(i,f):
    global t, im, d
    start,length=timeline[i]
    t=i+f/length
    im=paper.copy()
    d=ImageDraw.Draw(im)
    chapter=max(j for j,(first,_) in enumerate(CHAPTERS) if first<=i)
    text(206,51,"第 10 章  虚拟内存管理",29,SOFT,SANS)
    line(387,31,387,71,DIM,2)
    text(615,50,CHAPTERS[chapter][1],37,WHITE)
    arrow([(1020,49),(1100,49)],1,Y)
    text(1192,49,"控制流",32,Y,SANS)
    arrow([(1290,49),(1369,49)],1,G)
    text(1464,49,"数据流",32,G,SANS)
    line(50,93,1550,93,"#315162",2)
    line(50,93,50+1500*(start+f)/total,93,G,4)
    if i<3:intro()
    elif i<7:split()
    elif i<18:machine()
    elif i<22:result()
    else:review()
    cue=display_line(LINES[i])
    if len(cue)>33:
        options=[k+1 for k,c in enumerate(cue) if c in "。？！？，、" and 8<k<len(cue)-7]
        mid=min(options,key=lambda k:abs(k-len(cue)/2)) if options else len(cue)//2
        text(800,795,cue[:mid],39,WHITE,SANS)
        text(800,851,cue[mid:],39,WHITE,SANS)
    else:
        text(800,824,cue,41,WHITE,SANS)
    return im

def poster():
    global im, d
    im=paper.copy()
    d=ImageDraw.Draw(im)
    d.rectangle((0,749,W,H),fill="#0d202c")
    text(800,114,"第 10 章   /   虚拟内存管理",40,SOFT,SANS)
    text(800,265,"读一个字节，为什么要搬一整页？",81,WHITE)
    mark(930,338,406,Y,1)
    disk(235,562)
    ram(800,556,True)
    cpu(1368,555,"?")
    arrow([(394,554),(548,554)],1,G)
    arrow([(1056,554),(1183,554)],1,G)
    text(472,488,"4096 B",38,G,NUM)
    text(1120,488,"1 B",38,G,NUM)
    for x,name in [(235,"固态硬盘"),(800,"物理内存"),(1368,"处理器")]:
        text(x,724,name,40,WHITE)
    text(800,822,"按需分页   ·   缺页异常   ·   指令重试",36,SOFT)
    im.save("fault.webp",quality=92)


if __name__=="__main__":
    poster()
    if "proof" in sys.argv:
        sheet=Image.new("RGB",(1440,2430))
        for i,(_,n) in enumerate(timeline):
            shot=draw(i,int(.85*n))
            sheet.paste(shot.resize((480,270),Image.Resampling.LANCZOS),(i%3*480,i//3*270))
        sheet.save("proof.jpg",quality=93)
    else:
        with subprocess.Popen(["ffmpeg","-nostdin","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24",
                "-s","1600x900","-r",str(FPS),"-i","pipe:0","-i","narration.wav","-c:v","libx264",
                "-pix_fmt","yuv420p","-preset","fast","-threads","3","-crf","21","-g",str(4*FPS),
                "-c:a","aac","-b:a","96k","-movflags","+faststart","fault.mp4"],stdin=subprocess.PIPE) as proc:
            for i,(start,length) in enumerate(timeline):
                for f in range(length):
                    proc.stdin.write(draw(i,f).tobytes())
                print("cue",i,flush=True)
            proc.stdin.close()
            if proc.wait():
                raise SystemExit("encoder failed")
