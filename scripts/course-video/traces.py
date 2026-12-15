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


# The header legend changes with the meaning of each diagram.
SCENES={
    "06a":(round_robin,("任务甲","任务乙")),
    "06b":(sjf,("任务甲","任务乙")),
    "07a":(race,("线程甲","线程乙")),
    "07b":(buffer,("工作台","产品")),
    "09a":(holes,("申请页","空闲格")),
}


def draw(key,k,p,poster):
    scene,labels=SCENES[key]
    for i,label in enumerate(labels):
        x=975+i*290
        c=[BLUE,G][i]
        box(x+17,36,36,30,c,None,5)
        tag(x+156,51,label,SOFT,31)
    if poster:
        k={"06a":3,"06b":3,"07a":1,"07b":2,"09a":2}[key]
    result=scene(k,p)
    assert b.label(result,47,WHITE,b.KAI).width<1500
    start=.47
    if key=="07a" and k==5:start=.04
    text(800,692,result,47,G if k==5 else WHITE,p=stage(p,start,.87))
    mark(692,735,216,Y,stage(p,.83,.99))
