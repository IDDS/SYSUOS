"""Twenty-step semaphore lessons. The narration and the frozen frames use the same snapshots."""
from math import cos,sin,pi
import board as b
from board import text,box,line,dot,arrow,mark,unit,ease,G,Y,SOFT,BLUE,RED,DEEP,WHITE,DIM,SANS,NUM
from details import strip

def lane(x,y,s,size=34,c=WHITE):
    text(x,y,s,size,c,SANS)

def buffer(k,p,now,before):
    a,b,owner=now
    msg=["一个空位，一份成品","M 保护队列修改","预留空位","预留成品","写入权归甲",
         "写入新数据","甲已解锁","取出权归乙","旧数据离队","乙已解锁","归还空位",
         "发布成品","满槽重放","先取 M","持 M 等空位","甲等乙，乙等甲","先等空位",
         "先取 F 再取 M","空位直接交给甲","写入并发布"][k]
    bad=k in (14,15)
    lane(1010,154,msg,41,RED if bad else Y)
    for x,name,col in [(597,"甲",G),(1425,"乙",BLUE)]:
        dot(x,313,60,col if owner==name else DIM)
        dot(x,313,55,DEEP)
        lane(x,313,name,52,col)
        lane(x,425,"生产者" if name=="甲" else "消费者",34,col)
    for i,s in enumerate((a,b)):
        x=900+220*i
        box(x-100,243,200,137,DEEP,DIM,12)
        lane(x,413,"槽 "+str(i),28,SOFT)
        old=before[i]
        if old!=s and k in (5,8,17,19):
            out=s=="空"
            q=ease((p-.06)/.55)
            if out:
                lane(x,311,"空",38,DIM)
            if q<1 or not out:
                xx=x+(1320-x)*q if out else 694+(x-694)*q
                yy=311-82*sin(pi*q)
                box(xx-67,yy-40,134,80,"#143943",BLUE if out else G,9)
                lane(xx,yy,old if out else s,40)
        else:
            lane(x,311,s,42,DIM if s=="空" else WHITE)
    if k in (2,4,11,13,14):arrow([(669,312),(779,312)],ease(p*3),G,p)
    if k in (3,7,10,15):arrow([(1241,312),(1352,312)],ease(p*3),BLUE,p)
    if k==15:
        lane(606,210,"等 E",31,RED)
        lane(1420,210,"等 M",31,RED)
    lane(1010,475,"M 空闲" if owner=="无" else "M 由"+owner+"持有",35,G if owner=="无" else Y)

def bridge(k,p,now,before):
    on,wait,lock=now
    lane(1010,148,"共用计数锁" if k<8 else "两把方向计数锁",39,Y)
    for y in [246,382]:
        line(651,y,1370,y,DIM,8)
        for x in range(655,1361,44):line(x,y-9,x,y+9,SOFT,3)
    for x in (679,1338):
        for y in (251,384):box(x-12,y-21,24,42,SOFT)
    lane(589,202,"东行 →",30,G)
    lane(1433,202,"← 西行",30,BLUE)
    def pos(t):
        return {n:1010+(len(t)-1-2*j)*104 for j,n in enumerate(t) if n!="-"}
    def car(x,n):
        c=BLUE if n=="丙" else G
        box(x-65,293,130,57,c,None,12)
        box(x-40,264,80,45,c,None,12)
        lane(x,310,n,39,DEEP)
        for r in (-38,38):
            dot(x+r,351,16,DEEP);dot(x+r,351,10,c)
    a,z=pos(before[0]),pos(on)
    if wait!="-":z[wait]=1446
    if before[1]!="-":a[before[1]]=1446
    if k in [8,15]:a=z
    for n in sorted(a.keys()|z.keys()):
        start=a.get(n,1446 if n=="丙" else 573)
        end=z.get(n,560 if n=="丙" else 1280)
        q=ease(p*1.65)
        if n not in z and q==1:continue
        car(start+(end-start)*q,n)
    if wait!="-":
        lane(1438,422,"丙登记" if k==4 else "丙已获准" if k==12 else "丙等桥",31,BLUE)
    if k in (6,7):
        lane(1000,422,"甲等共用锁",32,RED)
    note="计数锁空闲" if lock=="-" else "丙持有"+lock+"计数锁"
    if k==12:note="桥许可已交给丙"
    lane(1010,476,note,35,RED if k in (6,7) else Y)
    if k in (1,2,3,10,11,13,16,17,18,19):
        arrow([(1154,202),(882,202)] if k==13 else [(882,202),(1154,202)],ease(p*3),BLUE if k==13 else G,p)

def dine(k,p,now,before):
    forks,eater,out=now
    names="甲乙丙丁戊"
    def xy(i,r):
        t=i*2*pi/5-pi/2
        return (838+r*cos(t),310+r*sin(t))
    for i,name in enumerate(names):
        x,y=xy(i,171)
        c=G if name==eater else RED if name==out else BLUE
        dot(x,y,39,c);dot(x,y,35,DEEP)
        lane(x,y,name,37,c)
        holder=forks[i]
        color=G if holder=="-" else Y
        u=i-.5
        if holder!="-":u+=(.18 if holder==name else -.18)*ease(p*2.6)
        line(*xy(u,58),*xy(u,89 if k==3 else 119),color,9)
        x,y=xy(i-.5,115 if k==3 else 161)
        text(x,y,str(i+1),30,color,NUM)
        if k==3 and p>i*.14:
            arrow([xy(i+.19,176),xy(i+.81,176)],ease((p-i*.14)*5),RED)
    lane(1289,164,"筷子归属",33,SOFT)
    for i,owner in enumerate(forks):
        y=222+i*54
        text(1194,y,str(i+1),32,WHITE,NUM)
        lane(1332,y,"空闲" if owner=="-" else owner,33,G if owner=="-" else Y)
        if owner!=before[0][i]:mark(1251,y+21,153,G,ease(p*2))
    s="五人互等" if k==3 else eater+"进餐" if eater in names else "戊在门外" if out=="戊" else "先取小号" if k>=13 else "先取左筷"
    lane(838,308,s,23,RED if k==3 else WHITE)
    if k==14:
        for i in (0,4):b.ring(*xy(i-.5,161),26,26,ease(p*2),Y)

def condition(k,p,now,before):
    owner,queue,woken=now
    mixed=12<=k<=16
    lane(635,162,"单槽缓冲区",34,SOFT)
    full=k in (2,3,4,10,13,14,17,19)
    c=G if full else DIM
    box(530,226,210,103,DEEP,c,10)
    lane(635,276,"有数据" if full else "空",41,c)
    lane(635,403,"M 空闲" if owner=="-" else owner+"持有 M",33,Y)
    for i in range(1 if mixed else 2):
        y=228+104*i
        lane(904,y,"共用队列" if mixed else ("等非空","等非满")[i],32,SOFT)
        line(997,y-40,1512,y-40,DIM,3)
        line(997,y+40,1512,y+40,DIM,3)
        waiting=[t for t in queue if t!="-" and (mixed or (t=="丙")==bool(i))]
        for j,t in enumerate(waiting):
            x=1071+130*j+65*(1-ease(p*2))*(t not in before[1])
            color=G if t=="丙" else BLUE
            dot(x,y,32,color)
            lane(x,y,t,34,DEEP)
    if mixed:lane(1227,326,"蓝色等数据，绿色等空位",32,SOFT)
    note="获通知后还要重新取得 M"
    if woken!="-":
        note=woken+"已收到通知，尚未重新持锁"
        arrow([(1476,254 if mixed or woken!="丙" else 356),(1476,405),(1409,405)],ease(p*2.5),Y,p)
    if k in (6,7,8):note=["甲返回时槽已空","跳过检查会取空槽","重新检查发现槽已空"][k-6]
    if k==16:note="无人能再发送通知"
    lane(1120,450,note,34,RED if k in (7,16) else Y)

def draw(key,item,k,p,progress,poster):
    rows=item["steps"]
    counts,title,_,now=rows[k]
    counts=counts.copy()
    prev,_,_,before=rows[max(0,k-1)]
    lane(163,53,"第 "+str(item["number"])+" 章",35,SOFT)
    lane(808,53,item["title"],45)
    text(1435,53,f"{k+1:02} / 20",33,BLUE,NUM)
    line(56,102,1544,102,DIM,2)
    line(56,102,56+1488*progress,102,G,5)
    lane(248,161,item["sections"][k//4],42,Y)
    line(467,136,467,474,DIM,2)
    for j in range(4):
        i=k//4*4+j
        y=241+j*67
        active=i==k
        dot(89,y,10 if active else 6,G if i<=k else DIM)
        if i<=k:
            lane(264,y,rows[i][1],34,WHITE if active else SOFT)
        else:
            line(138,y,377,y,DIM,2)
        if active:mark(126,y+27,279,G,ease(p*1.7))
    if key[:2] in ("15","16"):
        from systems import scene
        note=scene(key,k,p,now,counts)
    elif key[:2] in ("13","14"):
        from filesystem import scene
        note=scene(key,k,p,now,counts)
    elif key[:2] in ("11","12"):
        from storage import scene
        note=scene(key,k,now,before,p)
    elif key[:2] in ("09","10"):
        from memory import scene
        note=scene(key,k,now,before,p,counts)
    else:
        {"07p":buffer,"07q":bridge,"07r":condition,"08p":dine}[key](k,p,now,before)
    changed=[i for i,(a,z) in enumerate(zip(prev,counts)) if a!=z]
    strip("当前计数",item["columns"],counts,changed,"亮色为变化项")
    if key=="07p":note="  +  ".join(map(str,counts))+"  =  2     许可总数保持不变"
    if key=="07q":note="登记数包括等待中的首车，桥上车辆只统计实际占桥者"
    if key=="07r":note="M 列为 1 表示锁被持有。等待人数按所等条件分别统计"
    if key=="08p":note="等待关系成环" if k==3 else "入场许可上限为 4" if 4<=k<13 else "先申请小号筷子，再申请大号筷子" if k>=13 else "每人先拿左筷，再等右筷"
    lane(800,698,note,35,SOFT)
    if poster:lane(800,819,"   /   ".join(item["sections"]),35,WHITE)
