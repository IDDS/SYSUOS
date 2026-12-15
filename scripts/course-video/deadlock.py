"""Chapter 8. An ownership arrow, a wait edge and a failed try-lock are distinct."""
from math import sin, pi, hypot
import board as b
from board import box, line, dot, arrow, BLUE, G, Y, RED, DIM, SOFT, WHITE, DEEP
from focus import label, tile, DARK, PANEL
from pv_scenes import badge, span, mix, LILAC

COLORS = {"甲":BLUE, "乙":LILAC, "丙":Y, "空":G}


def note(s, color=WHITE):
    label(800,602,s,color,40,1440)


def padlock(x,y,n,owner):
    c=COLORS[owner]
    dx=21 if owner=="空" else 0
    b.d.arc((x-34+dx,y-61,x+34+dx,y+7),180,360,fill=c,width=11)
    line(x-29+dx,y-27,x-29+dx,y-8,c,10)
    if not dx:
        line(x+29,y-27,x+29,y-8,c,10)
    box(x-59,y-13,118,73,c,None,13)
    label(x,y+23,"锁 "+str(n),DEEP,35,108)


def allocation_graph(key,k,p):
    # Lock -> owner, requester -> lock. Reset the initial state before replaying.
    left=[(351,321),(351,430)]
    right=[(1249,432),(1249,322)]
    bottom=[(433,504),(1158,504)]
    top=[(1168,250),(438,250)]
    if k<=3:
        values=[span(p) if k==j else float(k>j) for j in range(4)]
        owner1="甲" if values[0]==1 else "空"
        owner2="乙" if values[1]==1 else "空"
        state=["甲先取得锁 1","两人各持一把","甲阻塞，乙还可运行","形成循环等待"][k]
        if values[-1]==1:
            state="甲和乙相互等待"
    elif k==4:
        values=[span(p,.26,.70),0,0,0]
        owner1="甲" if values[0]==1 else "空"
        owner2="空"
        state="重放 · 按编号递增申请"
    else:
        values=[float(p<.62),0,0,span(p,.03,.18) if p<.62 else 0]
        owner1="甲" if p<.62 else "空" if p<.88 else "乙"
        owner2="甲" if .39<=p<.54 else "空"
        state="乙先等锁 1" if p<.26 else "甲可获取锁 2" if p<.54 else "甲依次放锁" if p<.68 else "乙接着取得锁 1"
        if .26<=p<.54:
            arrow(bottom[::-1],span(p,.26,.39),G)
        if p>=.68:
            arrow(top[::-1],span(p,.68,.88),G)
    for j,(edge,value) in enumerate(zip([left,right,bottom,top],values)):
        arrow(edge,value,G if j<2 else Y)
    padlock(351,250,1,owner1)
    padlock(1249,493,2,owner2)
    badge(351,504,"甲",BLUE,56)
    badge(1249,250,"乙",LILAC,56)
    for x,c,s in [(434,G,"锁指向持有者"),(1034,Y,"线程指向申请的锁")]:
        arrow([(x-147,153),(x-64,153)],1,c)
        label(x+128,153,s,SOFT,33)
    label(800,364,state,RED if k==3 and p>=.77 else WHITE,43,752)
    if k==3 and p>=.77:
        label(800,427,"甲 → 锁 2 → 乙 → 锁 1 → 甲",RED,34,845)
    note(["甲取得锁 1 后仍需锁 2","约定拿齐两把锁后才释放","甲等待时仍持有锁 1",
          "两个线程都在等待，没有超时或外部干预","甲先取得锁 1，乙会在哪里停下？",
          "乙等待时没有占用锁 2，甲能拿齐并释放"][k])
    return "资源分配图",Y


def resources(key,k,p):
    # One character per physical unit. Its index is its permanent identity.
    banker=key=="08e"
    if banker:
        start="甲空乙乙"
        held="甲甲乙乙"
        finish="甲乙乙乙"
        released="甲空空空"
        transitions=[(start,start),(start,start),(start,held),(held,held),
                     (held,start),(start,finish),(finish,released),(released,"甲甲甲甲")]
        maxima=(4,3)
        names=["初始分配","请求到达","试分配","安全检查","撤销试分配","换一条路径","乙归还","甲可完成"]
        notes=["总量 4 份，方块中的数字是资源编号","甲请求 1 份，先在草稿上试算",
               "暂时将 2 号资源划给甲，检查剩余需求","空闲 0 份，无法保证任何一方先完成",
               "撤销草稿中的分配，暂缓甲的请求","把 2 号资源先给乙，乙已拿齐",
               "乙归还全部 3 份，正好满足甲","安全序列   乙 → 甲"]
    else:
        start="甲甲空乙乙"
        held="甲甲甲乙乙"
        finish="甲甲乙乙乙"
        transitions=[(start,start),(start,start),(start,held),(held,"空空空乙乙"),
                     (start,finish),(finish,finish)]
        maxima=(3,4)
        names=["初始分配","剩余需求","先给甲","甲归还","重放 · 先给乙","不安全"]
        notes=["总量 5 份，方块中的数字是资源编号","可用 1 份。可以先满足谁？",
               "甲已经拿到 3 份，可以完成","甲归还 3 份，足够乙再取 2 份。安全序列   甲 → 乙",
               "从初态重算，先把 3 号资源给乙","没有安全序列，但还不能断言已经死锁"]
    before,after=transitions[k]
    f=span(p,.18,.73) if before!=after else 1
    current=before if f<1 else after
    free=current.count("空")
    middle=800
    def position(row,j):
        owner=row[j]
        column={"甲":284,"空":middle,"乙":1316}[owner]
        return column+91*(row[:j].count(owner)-(row.count(owner)-1)/2)
    for x,owner in ((284,"甲"),(middle,"空"),(1316,"乙")):
        c=COLORS[owner]
        label(x,161,"空闲池" if owner=="空" else "进程"+owner,c,39)
        box(x-219,214,438,120,DARK,c,17)
        if owner=="空":
            label(x,397,"可用 "+str(free)+" 份" if f==1 or not f else "变更中",G,40)
            tile(x,490,407,73,names[k],RED if k==(3 if banker else 5) else Y,35)
            continue
        maximum=maxima[int(owner=="乙")]
        allocated=current.count(owner)
        done=allocated==0
        label(x,393,"已完成并归还" if done else f"最多 {maximum} 份   已持有 {allocated} 份",SOFT,35)
        need=maximum-allocated
        formula="已退出" if done else f"还需  {maximum} - {allocated} = {need}"
        if k==0 or k==1 and p<(.27 if owner=="甲" else .60):
            formula=f"还需  {maximum} - {allocated} = ？"
        if (banker and k==3 or not banker and k==5):
            formula=f"还需 {need}  >  可用 {free}"
        tile(x,490,428,73,formula,DIM if done else BLUE if k<=1 else RED if need>free else G)
    for j,owner in enumerate(current):
        x=mix(position(before,j),position(after,j),f)
        y=274-35*sin(f*pi) if before[j]!=after[j] else 274
        tile(x,y,76,76,str(j+1),COLORS[owner],41)
    if f<1:
        note("按原来的分配重新推演" if not banker and k==4 else names[k]+"    ·    数字随资源一起移动",Y)
    else:
        note(notes[k],G if banker and k==7 or not banker and k==3 else WHITE)
    return ("试分配",Y) if banker else ("安全检查",BLUE)


def wait_graph(key,k,p):
    # A wait edge touches processes only. Each lock has exactly one instance.
    nodes=[(384,193),(138,500),(630,500)]
    count=[0,1,2,2,3,3,3,3,1,0][k]
    previous=[0,0,1,2,2,3,3,3,2,1][k]
    label(1140,160,"箭头指向占锁的进程",SOFT,36,744)
    for j,name in enumerate("甲乙丙"):
        x,y=nodes[j]
        released=(k>8 or k==8 and p>=.71) and j==2 or k==9 and p>=.71 and j==1
        badge(x,y,name,DIM if released else COLORS[name],45)
        a,z=nodes[j],nodes[(j+1)%3]
        length=hypot(z[0]-a[0],z[1]-a[1])
        def point(d):
            return (mix(a[0],z[0],d),mix(a[1],z[1],d))
        active=k in (5,6,7) and j==k-5
        f=span(p,.12,.71)
        amount=mix(int(j<previous),int(j<count),f)
        color=Y if active else RED if 4<=k<=7 else BLUE
        if amount>.02:
            arrow([point(62/length),point(1-62/length)],amount,color)
            if active:
                dot(*point(.20+.60*f),11,WHITE)
        title="已释放" if released else "持锁 "+str(j+1)
        yy=265+j*108
        badge(870,yy,name,COLORS[name],30)
        label(1018,yy,title,SOFT,34,213)
        wait="等"+"乙丙甲"[j]+"的锁 "+str((j+1)%3+1)
        value=wait if amount>=.99 else "正在解除" if amount>0 and previous>count else "申请中" if j<count else "已结束" if k==9 and j==2 else "可运行"
        tile(1332,yy,371,77,value,color if amount>=.99 else DIM,34)
    if 4<=k<=7 and (k>4 or p>.71):
        label(384,395,"闭环",RED,41,179)
    note(["每把锁只有一个实例，等待时不释放已持有的锁","甲等乙持有的锁 2","乙等丙持有的锁 3",
          "只有等待链，末端的丙还能运行","丙再等甲的锁 1，首尾相接","从甲开始   甲 → 乙",
          "继续追踪   甲 → 乙 → 丙","回到起点   甲 → 乙 → 丙 → 甲",
          "重放成环之前的分支，丙不申请锁 1，直接释放锁 3","乙完成后释放锁 2，甲可以继续"][k])
    return "等待图",BLUE




def locks(key,k,p):
    ordered=key=="08c"
    if ordered:
        # An empty pair denotes two available locks. A wake-up grants no ownership.
        states=["空空","甲空","甲空","甲空","甲甲","甲甲","甲空","空空","乙乙","空空"]
        notes=["两人都遵守同一个顺序：锁 1 → 锁 2","甲先取得锁 1，锁 2 还空着","乙申请锁 1，停在第一步",
               "乙手中没有锁。甲接下来能取得锁 2 吗？","甲拿齐两把锁，进入临界区",
               "等待方向只有乙 → 甲，甲没有反过来等乙","甲先归还锁 2，乙仍在等锁 1",
               "乙被唤醒，可以竞争锁 1，尚未持锁","乙依次取得锁 1、锁 2","只要申请顺序严格递增，等待就不能绕回起点"]
    else:
        states=["空空","甲乙","甲乙","甲乙","空空","甲乙","空空","甲甲","空空","空空"]
        notes=["只有拿齐两把锁，才能提交更新","各有一把，接下来都尝试另一把","甲尝试锁 2，立即返回失败",
               "乙在甲释放之前尝试锁 1，也失败","双方已释放，提交数有变化吗？",
               "如果同时重试，仍可能各拿一把","若不断重试、退让，提交数始终不变，就会活锁",
               "乙暂缓一轮，让甲先取得两把锁","甲完成提交后，依次释放两把锁","乙也成功一次。这种交错能推进，不保证每次都成功"]
    positions={"甲":281,"空":800,"乙":1319}
    previous=states[max(0,k-1)]
    target=states[k]
    for who,x in positions.items():
        label(x,158,"可用锁" if who=="空" else "线程"+who,COLORS[who],40)
        box(x-192,203,384,293,DARK,DIM,19)
        line(x-171,349,x+171,349,DIM,2)
    for j in range(2):
        old,new=previous[j],target[j]
        f=span(p,.10,.69)
        if (ordered and k==8) or (not ordered and k==7):
            f=span(p,.08+.36*j,.39+.36*j)
        if (ordered and k==9) or (not ordered and k==8):
            f=span(p,.24+.32*(1-j),.54+.32*(1-j))
        if not ordered and k==6:
            f=span(p,.45,.81)
        if not ordered and k==9:
            if p<.55:
                old,new="空","乙"
                f=span(p,.04+.21*j,.24+.21*j)
            else:
                old,new="乙","空"
                f=span(p,.56+.17*(1-j),.72+.17*(1-j))
        owner=old if f<.5 else new
        x=mix(positions[old],positions[new],f)
        y=276+j*146
        padlock(x,y,j+1,owner)
    if ordered:
        if 2<=k<=6 or k==7 and p<.10:
            arrow([(1114,272),(491,272)],span(p) if k==2 else 1,Y)
            tile(800,272,325,72,"乙等甲的锁 1",Y,36)
        if k==7 and p>=.69:
            tile(1319,273,310,75,"可竞争",G,37)
        for x,who in ((281,"甲"),(1319,"乙")):
            label(x,536,who+"的取锁顺序    1 → 2",SOFT,32)
    else:
        # Non-blocking attempts bounce back without becoming wait-for edges.
        for j,(origin,dest,name) in enumerate([(478,1122,"甲试锁 2"),(1122,478,"乙试锁 1")]):
            if k==2+j or k==6 and p<.45:
                y=422-146*j
                q=span(p,.04,.41 if k==6 else .69)
                if q<1:
                    x=mix(origin,dest,1-abs(2*q-1))
                    line(origin,y,x,y,RED,5)
                    dot(x,y,12,RED)
                if q>=.5:
                    tile(800,y,358,65,name+" · 失败",RED,35)
        for j,who in enumerate(("甲","乙")):
            done=k>8+j or k==8+j and p>=(.20 if not j else .51)
            tile(positions[who],542,355,62,who+"提交    "+str(int(done))+" 次",G if done else DIM,33)
        if k==7:
            tile(1319,422,277,73,"暂缓一轮",Y)
    note(notes[k],RED if not ordered and k in (2,3,6) else WHITE)
    return ("统一顺序",G) if ordered else ("非阻塞尝试",Y)


def mutex(who):
    # Keep the single shared lock visible while contenders pass above and below.
    c=COLORS[who]
    dx=17 if who=="空" else 0
    b.d.arc((949+dx,267,1007+dx,321),180,360,fill=c,width=9)
    line(954+dx,294,954+dx,302,c,8)
    box(933,299,90,48,c,None,9)
    dot(978,316,7,DEEP)
    line(978,319,978,334,DEEP,6)


def starvation(key,k,p):
    # In the first run the winners keep changing while A's place never advances.
    fifo=k>=6
    label(364,162,"等待队列  ·  右端是队首" if fifo else "竞争者  ·  允许插队",SOFT,37,650)
    label(975,162,"互斥锁",SOFT,37)
    label(1330,162,"本轮获锁",SOFT,37)
    box(76,215,696,184,DARK,DIM,29)
    box(1183,219,291,173,DARK,BLUE,26)
    if fifo:
        for x in range(134,760,58):
            line(x,308,x+27,308,DIM,5)
        f=span(p,.25,.73) if k==7 else 0
        for x,name in [(617,"甲"),(403,"乙"),(189,"丙")]:
            badge(x+(712 if name=="甲" else 214)*f,306-(95*sin(pi*f) if name=="甲" else 0),name,COLORS[name],46)
        if f==0:
            arrow([(680,305),(847,305)],1,Y)
        mutex("甲" if f==1 else "空")
        tile(800,491,1256,82,"到达次序    甲最早，乙第二，丙最后" if not f else
             "持锁者能够释放，队首线程也要能获得调度",G,38)
        note("换一个起点，甲已在队首，乙丙随后到达" if not f else "在这些条件下，队首的甲成功取得锁")
        return "先来先服务",G
    wins="乙丙乙丙"
    n=min(k,len(wins))
    f=span(p,.17,.77) if k and k<=4 else 1
    who=wins[n-1] if n else "空"
    last=wins[n-2] if n>=2 else "空"
    home={"甲":205,"乙":426,"丙":655}
    for name,x in home.items():
        y=306
        if name==who:
            x=mix(x,1329,f)
            y-=94*sin(f*pi)
        elif name==last:
            x=mix(1329,x,f)
            y+=94*sin(f*pi)
        badge(x,y,name,COLORS[name],46)
    mutex(who if f==1 else last if f==0 else "空")
    if k:
        label(204,375,"一直等",RED,29)
    label(255,492,"获锁记录",SOFT,36)
    shown=n if f==1 else n-1
    for j,name in enumerate(wins):
        tile(533+j*182,491,156,80,name if j<shown else "—",COLORS[name] if j<shown else DIM,42)
    tile(1340,491,334,80,"甲获锁   0 次",RED if shown else DIM)
    note(["一把锁，三名竞争者","乙先取得锁，甲继续等待","乙释放后，丙抢先获得锁","乙再次先于甲获得锁",
          "已经完成四次加锁，甲仍在等","如果这种交错无限延续，甲就会饥饿"][k])
    return "获锁记录",Y


SCENES={"08a":allocation_graph, "08b":resources, "08c":locks, "08d":starvation,
        "08e":resources, "08f":wait_graph, "08g":locks}
