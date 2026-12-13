"""Time-aligned board diagrams for the scheduling, concurrency and memory lessons."""
from math import sin, pi
import board as b
from board import box, text, line, dot, mark, arrow, ease, unit, WHITE, SOFT, BLUE, G, Y, RED, NUM, SANS, DEEP, DIM

AMBER = "#493a22"
OCEAN = "#163855"
JADE = "#103f40"


def tag(x, y, label, color=WHITE, size=36):
    text(x, y, label, size, color, SANS)


def tile(x, y, value, color=G, width=140, height=82, size=43):
    fill = {G:JADE, BLUE:OCEAN, Y:AMBER, RED:"#482833"}.get(color, DEEP)
    box(x-width/2, y-height/2, width, height, fill, color, 11, 3)
    if value is not None:
        text(x, y, value, size, color, SANS)


def between(a, z, t):
    return a + (z-a)*t


def stage(p, start=.13, end=.79):
    return ease((p-start)/(end-start))


def tape(y, jobs, t, ticks=True):
    start, scale = 316, 137
    line(start, y, start+8*scale, y, DIM, 3)
    for j in range(9):
        x = start + j*scale
        line(x, y-46, x, y+46, DIM, 2)
        if ticks:
            text(x, y+72, j, 30, SOFT, NUM)
    a = 0
    for job, length in jobs:
        w = scale*max(0,min(length, t-a))
        if w>5:
            box(start+a*scale+2, y-40, w-4, 80, BLUE if job=="甲" else G, None, 6)
            if w>56:
                tag(start+a*scale+w/2, y, job, DEEP, 42)
        a += length
    x = start + t*scale
    line(x, y-53, x, y+44, Y, 5)
    dot(x, y-53, 8, Y)


def round_robin(k, p):
    jobs = [("甲",2),("乙",2),("甲",2),("乙",1),("甲",1)]
    start = sum(n for _,n in jobs[:max(0,k-1)])
    portion = stage(p,.08,.67)
    t = start + jobs[k-1][1]*portion if k else 0
    tag(166, 513, "运行时刻", SOFT)
    tape(513, jobs, t)
    for j,(name,n,c) in enumerate([("甲",5,BLUE),("乙",3,G)]):
        used = sum(min(length,max(0,t-sum(x[1] for x in jobs[:i])))
                   for i,(job,length) in enumerate(jobs) if job==name)
        remain = n-used
        y = 282+100*j
        tag(166,y,"任务"+name,c,39)
        for i in range(n):
            x = 316+i*111
            box(x,y-29,98,58,DEEP,DIM,9)
            width = unit(remain-i)*94
            if width>1:
                box(x+2,y-26,width,52,c,None,6)
        tag(1006,y,"已完成" if remain==0 else "剩余 "+f"{remain:.1f}".removesuffix(".0"),c)
    line(1140,248,1140,409,DIM,2)
    tag(1330,270,"单核 · 时间片 2",SOFT,32)
    current = "甲先入队" if not k else jobs[k-1][0]+" 正在运行"
    if k and portion==1:
        current = ["","轮到乙","轮到甲","轮到乙","只剩甲","全部完成"][k]
    text(1330,356,current,50,Y)
    return ["同时到达，忽略切换开销","甲回到队尾，乙先运行","甲剩 3，乙剩 1","两边都只剩 1，谁先完成？",
            "乙在时刻 7 完成","乙先完成，甲在时刻 8 完成"][k]


def sjf(k,p):
    tag(360,262,"同时到达，忽略切换开销",SOFT,34)
    tag(905,262,"甲用 6 个单位",BLUE)
    tag(1320,262,"乙用 2 个单位",G)
    for j,(name,order) in enumerate([("先来先服务",[("甲",6),("乙",2)]),("短作业优先",[("乙",2),("甲",6)])]):
        y=367+j*189
        tag(156,y,name,WHITE if k>=2+j else SOFT,35)
        t=0 if k<2+j else (8*stage(p,.05,.72) if k==2+j else 8)
        tape(y,order,t)
        if t==8:
            tag(1480,y-22,"平均等",SOFT,28)
            text(1480,y+24,order[0][1]//2,44,Y,NUM)
    return ["两项任务都在时刻 0 就绪","本例只需看每项任务首次运行的时刻","甲等 0，乙等 6，平均等 3",
            "乙等 0，甲等 2","平均等待 = (0 + 2) ÷ 2 = 1","平均少等 2 个单位，总运行时间仍是 8"][k]


def race(k,p):
    # Each leg reads a snapshot, changes its own copy, or commits a store.
    if k<5:
        seq=[("读",0),("读",1),("加",2),("写",0),("写",1)]
        i=k
    else:
        seq=[(op,j) for j in range(2) for op in ("读","加","写")]
        i=min(5,int(p*6))
        p=unit(p*6-i)
    op,j=seq[i]
    registers=[None,None]
    shared=0
    t=stage(p,.1,.71)
    for action,who in seq[:i+int(t==1)]:
        for side in ([0,1] if who==2 else [who]):
            if action=="读":registers[side]=shared
            elif action=="加":registers[side]+=1
            else:shared=registers[side]
    for side,(x,c) in enumerate([(265,BLUE),(1335,G)]):
        tag(x,286,"线程"+("甲","乙")[side]+" · 私有副本",c,35)
        tile(x,410,registers[side] if registers[side]!=None else "—",c,226,130,74)
        if side==j or j==2:
            tag(x,553,{"读":"读取旧值","加":"本地加 1","写":"写回内存"}[op],Y)
            if op!="加":
                a,z=(660,400) if side==0 else (940,1200)
                if op=="写":a,z=z,a
                arrow([(a,410),(z,410)],stage(p,.03,.31),G)
                if 0<t<1:
                    dot(between(a,z,t),410,34,G)
                    tag(between(a,z,t),410,shared if op=="读" else registers[side],DEEP,37)
        elif k==5:
            tag(x,553,"等待锁" if j==0 else "已释放锁",SOFT)
    tag(800,286,"共享计数",WHITE,40)
    tile(800,410,shared,Y,248,154,85)
    tag(800,553,("乙已释放锁" if i==5 and t==1 else ("甲","乙")[j]+"持锁") if k==5 else "未加锁",Y if k==5 else SOFT)
    return ["甲保存了 0","乙也保存了 0","两份副本各自加 1","甲先把 1 写回","乙用 1 覆盖了 1，丢失一次更新",
            "同一把锁保护读、改、写，结果为 2" if i==5 and t==1 else "重置为 0，用锁让两个线程依次操作"][k]


def buffer(k,p):
    # Show available permits during the transfer, including the interval when both are zero.
    t=stage(p,.25,.66)
    moving=k in (1,3,4)
    empty=int(k==0 or (k in (1,4) and p<.14) or (k==3 and p>=.81))
    filled=int(k in (2,5) or (k in (1,4) and p>=.81) or (k==3 and p<.14))
    for x,name,val in [(478,"可用空位",empty),(1122,"可取成品",filled)]:
        tag(x-54,278,name,SOFT)
        tile(x+96,278,val,G if val else DIM,79,66,37)
    for x,name in [(219,"生产者"),(800,"单槽缓冲区"),(1381,"消费者")]:
        tile(x,446,None,BLUE if x!=800 else Y,210,148)
        tag(x,580,name)
    for a in (352,933):
        arrow([(a,446),(a+315,446)],1,DIM)
    if k==0:
        tag(800,447,"空",SOFT,44)
    if moving:
        a=800 if k==3 else 219
        tile(between(a,a+581,t),446,"B" if k==4 else "A",G,102,102,52)
    if k==3:
        tile(219,446,"B",Y,102,102,52)
    if k==2:
        tile(800,446,"A",G,102,102,52)
        tile(219,446,"B",Y,102,102,52)
        for x in [475,505]:box(x,410,16,72,RED,None,4)
    if k>=4:
        tile(1381,446,"A",BLUE,102,102,52)
    if k==5:tile(800,446,"B",G,102,102,52)
    return ["初始只有一个空位","放入 A，再发出成品通知","没有空位，B 在外面等","取走 A，再归还空位","取得空位后才能放入 B","等待许可时，别占着对方需要的锁"][k]

def deadlock(k,p):
    # Resource allocation graph. A solid edge assigns a lock, a dashed edge requests one.
    for x,y,n in [(352,295,"1"),(1248,535,"2")]:
        b.d.arc((x-42,y-68,x+42,y+18),180,360,fill=Y,width=12)
        tile(x,y+14,"锁 "+n,Y,158,88,40)
    for x,y,n in [(352,535,"甲"),(1248,295,"乙")]:
        tile(x,y,"线程"+n,BLUE,234,102,42)
    top=[(1114,295),(451,295)]
    bottom=[(486,535),(1149,535)]
    left=[(352,368),(352,465)]
    right=[(1248,455),(1248,366)]
    if k<4:
        for i,edge in enumerate([left,right,bottom,top]):
            if i<=k:
                arrow(edge,stage(p,.11,.64) if i==k else 1,G if i<2 else Y)
        text(800,409,["甲拿到锁 1","各持一把","甲在等乙","互相等待"][k],52,RED if k==3 else WHITE)
    else:
        if k==4 or p<.64:
            arrow(left,stage(p) if k==4 else 1,G)
        if k==5:
            if p<.65:
                arrow(top,stage(p,.02,.19),Y)
                arrow(bottom[::-1],stage(p,.29,.52),G)
            else:
                arrow(top[::-1],stage(p,.65,.92),G)
        text(800,407,"按 1、2 的顺序拿锁" if k==4 else ("甲释放，乙拿到锁 1" if p>=.65 else "乙先等锁 1"),47,G)
    return ["甲持有锁 1","乙持有锁 2","甲申请锁 2，仍持有锁 1","出现环路，两个线程都无法继续",
            "重新开始，先拿锁 1，再拿锁 2","甲拿齐后释放，乙再继续"][k]


def safety(k,p):
    # A physical token is owned by one process or the free pool at any instant.
    initial=[0,0,1,2,2]
    grant_a=[0,0,0,2,2]
    released=[1,1,1,2,2]
    grant_b=[0,0,2,2,2]
    a,z=[(initial,initial),(initial,initial),(initial,grant_a),(grant_a,released),
         (initial,grant_b),(grant_b,grant_b)][k]
    t=stage(p,.18,.68)
    current=z if t==1 else a
    def position(state,i):
        who=state[i]
        return 286+514*who+(state[:i].count(who)-(state.count(who)-1)/2)*99
    for i,name in enumerate(["进程甲","空闲资源","进程乙"]):
        x=286+514*i
        tag(x,278,name,[BLUE,G,Y][i],41)
        box(x-205,350,410,116,DEEP,DIM,14)
        if i==1:tag(x,547,"可分配 "+str(current.count(1))+" 份",G,38)
        elif k==3 and i==0 and t==1:tag(x,547,"完成并归还",G)
        else:
            limit=3+i//2
            tag(x,547,f"最多 {limit} 份，尚需 {limit-current.count(i)}",WHITE,35)
    for i in range(5):
        x=between(position(a,i),position(z,i),t)
        y=408-(65*sin(t*pi) if a[i]!=z[i] else 0)
        tile(x,y,i+1,[BLUE,G,Y][current[i]],78,78,38)
    return ["共 5 份，甲乙各持有 2 份","剩下的 1 份能先满足谁？","先满足甲，甲可以完成","空闲 3 份足够满足乙，安全序列为甲、乙",
            "回到初始状态，改为先给乙 1 份","按最大需求无安全序列，未必已死锁"][k]


def holes(k,p):
    centers=[272+119*i for i in range(11)]
    targets=[0,1,2,6,7,8]
    tag(126,316,"申请",BLUE)
    tag(126,530,"物理内存",SOFT,33)
    if k<4:
        # Slide the six-cell request over the two largest holes.
        x0=centers[0] if k<2 else between(centers[0],centers[5],stage(p)) if k==2 else centers[5]
        for i in range(6):
            tile(x0+119*i,316,None,BLUE,111,80)
        tag(x0+297,240,"需要连续 6 格",BLUE,32)
    for i,x in enumerate(centers):
        busy=3<=i<6
        tile(x,530,"占" if busy else "空",DIM if busy else G,111,88,38)
        if busy and k in (2,3):
            tag(x,437,"×",RED,52)
    if k<4:
        for a,n in [(0,3),(6,5)]:
            x=centers[a]+119*(n-1)/2
            tag(x,436,str(n)+" 格空闲",G)
            mark(centers[a]-48,595,119*(n-1)+96,G,stage(p) if k==1 else 1)
    else:
        for j,i in enumerate(targets):
            a,z=centers[0]+j*144,centers[i]
            tile(a,316,j,BLUE,108,80,38)
            t=unit(k-4-j//3+stage(p,.08+.15*(j%3),.54+.15*(j%3)))
            arrow([(a,366),(z,475)],t,G)
            if t==1:tile(z,530,j,BLUE,111,88,38)
        tag(1280,316,"连续的虚拟页",BLUE,34)
    return ["申请 6 格连续空间","空闲总量 3 + 5 = 8","最大的连续空闲区只有 5 格","总量够，却无法连续分配",
            "改用分页，每格一个页框","虚拟页连续，物理页框可以分散"][k]


def translate(k,p):
    tag(800,252,"每页 1024 字节",SOFT,32)
    tile(298,335,"虚拟地址 2050",BLUE,398,84,38)
    if k>=1:
        arrow([(522,335),(670,335)],stage(p,.03,.33),Y)
        if p>.28 or k>1:
            tile(855,335,"虚拟页号 2",BLUE,306,84,39)
            tile(1294,335,"偏移 2",Y,290,84,39)
    if k>=2:
        tag(296,459,"内存中的页表",SOFT,33)
        tile(296,546,"页 2 在页框 7",G,401,86,39)
        arrow([(850,392),(850,481)],1,Y)
        tag(716,445,"快表",SOFT,32)
        hit=k>3 or (k==3 and p>.65)
        tile(850,546,"2 → 7" if hit else "未命中",G if hit else RED,304,86,43)
        if k==2:arrow([(682,546),(517,546)],stage(p),Y)
        if k==3:arrow([(517,546),(682,546)],stage(p,.14,.65),G)
    if k>=4:
        arrow([(1018,546),(1130,546)],stage(p,.03,.38),G)
        arrow([(1294,390),(1294,480)],stage(p,.03,.38),Y)
        if p>.34 or k>4:tile(1294,546,"地址 7170",G,290,86,40)
    return ["用页大小拆分地址","2050 = 2 × 1024 + 2","快表缺记录，硬件查页表","页面已驻留，填入映射","7 × 1024 + 2 = 7170","这次缺的是翻译记录，无须读盘"][k]

def lru(k,p):
    refs=[1,2,3,1,4,2]
    frames=[None]*3
    order=[]
    misses=0
    for i,page in enumerate(refs[:k+1]):
        before=order.copy()
        old_frames=frames.copy()
        hit=page in frames
        victim=None
        if hit:
            order.remove(page)
        else:
            misses+=1
            if None in frames:slot=frames.index(None)
            else:
                victim=order.pop(0)
                slot=frames.index(victim)
            frames[slot]=page
        order.append(page)
    assert misses==[1,2,3,3,4,5][k]
    assert order==[[1],[1,2],[1,2,3],[2,3,1],[3,1,4],[1,4,2]][k]
    t=stage(p,.19,.72)
    tag(170,273,"访问序列",SOFT)
    for i,val in enumerate(refs):
        tile(350+i*126,273,val,Y if i==k else (SOFT if i<k else DIM),95,74)
    tag(1308,273,"累计缺页  "+str(misses-int(not hit and t<1)),Y,39)
    tag(170,408,"物理页框",SOFT)
    for i,v in enumerate(frames):
        x=425+268*i
        changed=v!=old_frames[i]
        tile(x,408,v if t==1 or not changed else old_frames[i],G if v==page and t==1 else BLUE,192,86,49)
        tag(x,481,"框 "+str(i),SOFT,27)
    tag(1310,400,("命中页 " if hit else "调入页 ")+str(page),G if hit else BLUE,38)
    if victim:tag(1310,466,"淘汰页 "+str(victim),RED,34)
    tag(170,576,"新近顺序",SOFT)
    for i in range(3):tile(425+268*i,576,None,DIM,192,84)
    if victim and t<.5:
        tile(425-t*160,576,victim,RED,max(24,192*(1-t*2)),84,max(10,int(44*(1-t*2))))
    for j,val in enumerate(order):
        z=425+268*j
        if val in before:
            moving=val==page and hit
            x=between(425+268*before.index(val),z,t)
            y=576+(82*sin(pi*t) if moving else 0)
        else:
            x,y=z,576
            if t<.64:continue
        tile(x,y,val,G if val==page else BLUE,176,74,43)
    tag(1310,579,"左旧，右新",SOFT,35)
    return ["空闲页框先装页 1","装入页 2，缺页 2 次","三个页框都已占用","只更新顺序，页 1 仍在原页框",
            "页 2 最久未用，页 4 替换它","替换页 3，共 5 次缺页、1 次命中"][k]


def disk_paths(k,p):
    paths=[[50,90,10,40],[50,40,10,90]]
    tag(340,247,"起点 50",SOFT,33)
    tag(990,247,"请求顺序   90、10、40",WHITE,35)
    for j,path in enumerate(paths):
        y=306+190*j
        phase= k-j*3
        if phase<0:continue
        if phase==0:amount=0
        elif phase==1:amount=stage(p,.06,.79)*(2 if j else 1)
        elif phase==2:amount=(2 if j else 1)+(1 if j else 2)*stage(p,.03,.80)
        else:amount=3
        def track(n):return 279+n*10
        tag(148,y+56,"就近优先" if j else "到达顺序",G if j else BLUE,35)
        for n in [10,40,50,90]:
            x=track(n)
            line(x,y-1,x,y+123,DIM,2)
            text(x,y+154,n,28,SOFT,NUM)
        box(279,y,1000,4,DIM,None,2)
        moved=0
        x=track(50)
        dot(x,y,8,WHITE)
        for i,(a,z) in enumerate(zip(path,path[1:])):
            t=unit(amount-i)
            if t<=0:break
            x=track(between(a,z,t))
            line(track(a),y+i*40,x,y+(i+t)*40,G if j else BLUE,7)
            if t==1:dot(x,y+(i+t)*40,7,WHITE)
            moved+=abs(z-a)*t
        dot(x,y+amount*40,14,Y)
        dot(x,y+amount*40,6,DEEP)
        tag(1410,y+32,"移动量",SOFT,31)
        text(1410,y+90,round(moved),49,Y,NUM)
    return ["只比较磁道距离","50 到 90，移动 40","40 + 80 + 30 = 150","回到 50，先去哪里？",
            "50 到 40，再到 10，共走 40","10 + 30 + 80 = 120，少走 30"][k]


# The header legend changes with the meaning of each diagram.
SCENES={
    "06a":(round_robin,("任务甲","任务乙")),
    "06b":(sjf,("任务甲","任务乙")),
    "07a":(race,("线程甲","线程乙")),
    "07b":(buffer,("工作台","产品")),
    "08a":(deadlock,("请求锁","已分配")),
    "08b":(safety,("甲持有","空闲")),
    "09a":(holes,("申请页","空闲格")),
    "09b":(translate,("查找","映射")),
    "10b":(lru,("驻留页","本次访问")),
    "11a":(disk_paths,("到达顺序","就近优先")),
}


def draw(key,k,p,poster):
    scene,labels=SCENES[key]
    for i,label in enumerate(labels):
        x=975+i*290
        c=[BLUE,G][i]
        if key in ("08a","09b"):
            arrow([(x,51),(x+68,51)],1,Y if not i else G)
        else:
            box(x+17,36,36,30,c,None,5)
        tag(x+156,51,label,SOFT,31)
    if poster:
        k={"06a":3,"06b":3,"07a":1,"07b":2,"08a":3,"08b":1,"09a":2,"09b":2,"10b":3,"11a":2}[key]
    result=scene(k,p)
    assert b.label(result,47,WHITE,b.KAI).width<1500
    start=.73 if key=="10b" and k==3 else .47
    if key=="07a" and k==5:start=.04
    text(800,692,result,47,G if k==5 else WHITE,p=stage(p,start,.87))
    mark(692,735,216,Y,stage(p,.83,.99))
