"""Narrated mechanisms. All positions and state are functions of the cue and time."""
from math import pi, sin, cos

import board as b
from board import box, line, dot, text, mark, arrow, unit, BLUE, G, Y, WHITE, SOFT, DIM, DEEP, RED, NUM
from traces import tag, tile, between, stage


def flow(a, z, t, color=G, value=None):
    """Draw a directed transfer. The payload is in transit only between its endpoints."""
    arrow([a, z], stage(t, 0, .37), color)
    if 0 < t < 1:
        x, y = (between(start, end, t) for start, end in zip(a, z))
        if value is None:
            dot(x, y, 13, color)
            dot(x, y, 6, WHITE)
        else:
            tile(x, y, value, color, 92, 58, 31)


def window(x, y, title, color, width=380, height=232):
    left, top = x-width/2, y-height/2
    box(left, top, width, height, DEEP, color, 16)
    for j,c in enumerate([RED,Y,G]):
        dot(left+24+j*23, top+32, 6, c)
    tag(x+37, top+32, title, color, 32)
    line(left, top+63, left+width, top+63, DIM, 2)


def cellrow(x, y, values, width, color=BLUE, selected=-1):
    for j, value in enumerate(values):
        tile(x+(j-(len(values)-1)/2)*width, y, value,
             Y if j==selected else color if value is not None else DIM, width-8, 78, 37)


def boot(k,p):
    t=stage(p)
    loaded=k>2 or k==2 and t==1
    fetched=k>3 or k==3 and t==1
    result=k>4 or k==4 and t==1
    x=241
    b.disk(x,390)
    b.ram(793,390,loaded)
    b.cpu(1350,390,5 if result else "2, 3" if fetched else "…")
    tag(x,541,"计算器程序",BLUE)
    tag(793,541,"代码页已驻留" if loaded else "代码页未驻留",G if loaded else SOFT)
    tag(1350,541,"执行加法" if fetched else "等待取指",WHITE)
    if k==1:
        arrow([(1350,271),(1350,241),(241,241),(241,287)],t,Y)
    if k==2:flow((388,390),(557,390),t,G,"代码")
    if k==3:flow((1029,390),(1180,390),t,G,"指令")
    if k>=4:
        tag(1350,612,"2 + 3 = 5" if result else "2 + 3 = ?",G,40)
    if k==5:line(110,302,360,484,RED,7)
    return ["冷启动，从程序文件开始","系统安排读入尚未驻留的代码页","搬运代码页：固态盘到内存",
            "从内存取指，图中省略缓存和地址翻译","两个输入都在寄存器里","已完成的加法无须重新访问硬盘"][k]


def cache(k,p):
    t=stage(p)
    address=129 if k>=4 else 128
    filled=k>3 or k==3 and t>.61
    tag(291,262,"处理器",BLUE)
    tile(291,387,f"读地址 {address}",BLUE,322,100)
    tag(1012,252,"高速缓存 · 每行 64 字节",BLUE)
    if k==3:tag(291,541,"整行填充",G,37)
    else:tag(1012,502,"主存中对应的 64 字节",SOFT,32)
    for j in range(2):
        visible=j==1 or filled
        cellrow(1012,355+228*j,[128,129,130,"…",190,191] if visible else [None]*6,
                156, G if j==0 else BLUE, address-128 if visible and (j==0 or k in (1,2)) else -1)
    if k in (0,4):flow((462,357),(534,357),t,Y)
    if k in (1,2):
        tag(291,536,"未命中",RED)
        if k==1:arrow([(408,462),(479,462),(479,580),(532,580)],t,Y)
    if k==3:
        for j in range(6):
            a=622+j*156
            arrow([(a,535),(a,406)],stage(p,.05,.58),G)
        if t>.6:flow((534,357),(460,357),stage(p,.58,.91))
    if k==5:
        flow((534,357),(460,357),t)
        tag(291,528,"命中",G,45)
    return ["先查高速缓存","没有这一行，向主存请求数据","从 128 到 191，首尾都计入",
            "填入整行，返回地址 128 处的字节","地址 129 落在刚才的范围内吗？","同一行仍然有效，第二次不必读主存"][k]


def privilege(k,p):
    t=stage(p)
    tag(229,319,"用户态",BLUE,42)
    tag(229,545,"内核态",G,42)
    line(93,432,1507,432,DIM,3)
    tile(536,318,"查询进程号",BLUE,300,92)
    tile(808,546,"规定的入口",G,295,86)
    tile(1290,546,"进程号 72" if k>=3 else "内核服务",G,318,86)
    if k==1:
        arrow([(536,375),(536,422)],t,Y)
        tag(536,476,"受保护",RED)
        mark(479,430,116,RED,1)
    if k>=2:
        arrow([(704,317),(808,317),(808,485)],t if k==2 else 1,Y)
        dot(808,432,12,Y)
        if k>2 or t==1:tag(977,398,"系统调用",Y,31)
    if k>=3:flow((974,546),(1117,546),t if k==3 else 1,Y)
    if k>=4:
        tile(1290,318,72 if k==5 else "待返回",BLUE,253,85)
        flow((1290,489),(1290,375),t if k==4 else 1,G,"72")
    return ["同一进程发起请求","用户程序不能随意访问内核内存","处理器保存必要状态，进入内核",
            "内核取得当前进程号","准备好返回值","回到用户态，进程仍然是 72"][k]


def keyboard(k,p):
    t=stage(p)
    # A representative key, not a hardware-specific scan code.
    box(76,307,378,194,"#183448",BLUE,20)
    for r in range(3):
        for j in range(6):
            pressed=k in (1,2,3) and r==1 and j==2
            box(96+j*57,325+56*r+(7 if pressed else 0),49,45,Y if pressed else DIM,None,6)
    tag(265,559,"键盘控制器",BLUE)
    window(802,415,"处理器",BLUE)
    tag(802,442,["计算中","收到中断","保存现场","运行驱动","处理输入","恢复计算"][k],WHITE,40)
    if k==1:flow((471,398),(593,398),t,Y)
    if 2<=k<=5:
        tile(802,593,"返回位置已保存" if k<5 or t<1 else "从原位置继续",Y,387,77,35)
    if k>=3:
        if k==3:flow((468,456),(594,456),t,G)
        window(1325,415,"输入队列",G)
        cellrow(1325,442,["键" if k==5 or k==4 and t==1 else None,None,None],93,G)
        if k==4:flow((1008,436),(1123,436),t,G)
    else:
        b.kernel(1325,412)
        tag(1325,558,"中断处理程序",SOFT)
        if k==2:flow((1008,403),(1212,403),t,Y)
    return ["计算程序正在运行","先通知处理器有事件发生","保存返回位置，再转去处理中断",
            "驱动从设备读取扫描码","输入事件排队，后续再按键盘布局解释","若没有调度切换，就继续刚才的计算"][k]


def tick(k,p):
    t=stage(p)
    dot(240,418,120,BLUE)
    dot(240,418,114,DEEP)
    for j in range(12):
        angle=j*pi/6
        dot(240+99*sin(angle),418-99*cos(angle),5,WHITE)
    angle=2*pi*(.75+(.12*t if k==0 else .12+.13*t if k==1 else .25))
    line(240,418,240+86*sin(angle),418-86*cos(angle),Y,8)
    dot(240,418,10,Y)
    tag(240,596,"定时器",SOFT)
    window(794,410,"单核处理器",BLUE)
    tag(794,439,"甲运行" if k in (0,3,4) else "乙运行" if k==5 and t==1 else "内核检查",WHITE,40)
    tag(1301,285,"同级就绪队列",SOFT)
    tile(1301,422,["空","空","空","空","乙","甲" if t==1 else "乙"][k],G if k>=4 else DIM,300,115,55)
    if k in (1,2):flow((380,423),(589,423),t if k==1 else 1,Y)
    if k==5:
        flow((1135,398),(1000,398),t,G)
        flow((1000,463),(1135,463),t,BLUE)
    return ["甲在计算，定时器独立计时","到期后进入内核","更新运行时间，再决定如何调度",
            "没有别的可运行任务，甲继续","乙已就绪，等待下一个时间片边界","按轮转策略，甲回队尾，乙开始运行"][k]

def fork(k,p):
    t=stage(p)
    tile(248,423,"父进程 40",BLUE,324,114,44)
    if k>=1:
        flow((425,423),(568,423),t if k==1 else 1,Y)
        tile(697,423,"fork()",Y,224,92)
    if k>=2:
        for j,(name,c,ret) in enumerate([("父进程 40",BLUE,"41"),("子进程 41",G,"0")]):
            y=300+211*j
            arrow([(826,423),(930,423),(930,y),(1030,y)],t if k==2 else 1,c)
            tile(1272,y,name,c,435,117,43)
            if k>=3+j:
                text(1272,y+91,"返回值  "+ret,36,c,b.SANS,p=t if k==3+j else 1)
    return ["调用前只有父进程","假设创建成功，分配子进程号 41","从同一个调用点之后分成两条执行路径",
            "父进程拿到子进程号 41","子进程得到 0，自己的进程号仍为 41","两条路径都可以继续，打印先后尚未确定"][k]


def pipe(k,p):
    t=stage(p)
    closed=k==5 or k==4 and t==1
    tag(238,290,"写进程",BLUE,42)
    tag(1362,290,"读进程",G,42)
    tag(800,290,"管道缓冲区",SOFT)
    tile(238,423,"关闭" if closed else "写端打开",RED if closed else BLUE,320,110,39)
    box(504,354,592,139,DEEP,SOFT,27)
    for a in (525,1068):box(a,344,12,159,SOFT,None,5)
    for j,letter in enumerate("AB"):
        target=994-142*j
        if k==0:
            v=stage(p,.06+.19*j,.69+.19*j)
            x=between(446-100*j,target,v)
        elif k==1:
            x=between(target,1250 if j==0 else 994,t)
        elif k==2:x=1250 if j==0 else between(994,1390,t)
        else:x=1250+140*j
        if k==0 and v==0:continue
        if k==0 and x<460:continue
        tile(x,423,letter,G,92,92,48)
    if k>=2 and (k>2 or t==1):tag(800,426,"空",DIM,45)
    if k>=3:
        tag(1327,558,"返回 0" if k==5 else "唤醒" if closed else "阻塞等待",Y,40)
    if k==4:arrow([(238,501),(238,609),(1327,609),(1327,589)],t,Y)
    return ["写入两个字节，A 先进入","先读出 A，管道里还有 B","读出 B 后，管道暂时为空",
            "还有写端，阻塞式读继续等","最后一个写端关闭，唤醒读进程","正数长度的读取返回 0，表示到达末尾"][k]


def stacks(k,p):
    t=stage(p)
    for j,(x,c,val) in enumerate([(266,BLUE,7),(1334,G,9)]):
        tag(x,275,"线程"+("甲","乙")[j]+"的栈",c,42)
        for row in range(3):
            tile(x,366+92*row,"局部值 "+str(val) if row==0 and (k>j or k==j and t==1) else None,
                 c if row==0 else DIM,314,81,38)
    tag(800,275,"共享堆",WHITE,42)
    tile(800,417,7 if k>2 or k==2 and t==1 else "—",G,310,149,61)
    if k==2:flow((444,367),(625,408),t,G,"7")
    if k>=3:
        tag(800,562,"甲释放锁" if k==3 and t<.5 else "乙取得同一把锁",Y,37)
    if k>=4:
        flow((974,421),(1156,421),t if k==4 else 1,G)
        if k==5 or t==1:tag(1334,458,"读到副本 7",G,36)
    return ["甲在自己的调用栈中保存 7","调用同一个函数，乙的局部值可以是 9","甲把 7 写到共享对象",
            "先释放，再由乙取得同一把锁","共享值是 7，乙的局部值仍然是 9","栈分开记录调用，地址空间仍然共享"][k]


def switch(k,p):
    t=stage(p)
    for j,(x,v,c) in enumerate([(265,120,BLUE),(1335,80,G)]):
        window(x,404,"线程"+("甲","乙")[j]+"的现场",c)
        saved=(j==1 or k>1 or k==1 and t==1)
        label="已保存新进度" if j and (k==5 or k==4 and p>.35) else "位置 "+str(v)
        tag(x,434,label if saved else "运行中",c if saved else SOFT,39)
    resident=[120,120,80 if t==1 else 120,80,120 if t==1 else 80,120][k]
    tag(800,286,"处理器",SOFT)
    tile(800,426,"乙的新进度" if k==4 and t<1 else "位置 "+str(resident),Y,336,138,46)
    if k in (1,2,4):
        a,z={1:(610,476),2:(1124,990),4:(476,610)}[k]
        if k==4:flow((990,453),(1124,453),stage(p,.04,.35),G)
        flow((a,408),(z,408),t if k!=4 else stage(p,.36,.79),G)
    tag(800,575,["甲在运行","保存甲","恢复乙","乙在运行","先保存乙，再恢复甲","甲继续执行"][k],WHITE)
    return ["甲下一条指令的位置是 120","保存继续执行所需的位置和寄存器","装入乙先前保存的现场",
            "同一处理器，改从 80 继续","轮到甲时，该恢复哪个位置？","甲从 120 继续，乙的进度单独保存"][k]


SCENES={
    "01a":(boot,3),"01b":(cache,5),"02b":(privilege,5),
    "03a":(keyboard,4),"03b":(tick,5),"04a":(fork,5),"04b":(pipe,1),
    "05a":(stacks,4),"05b":(switch,2)
}


def draw(key,k,p,poster):
    scene,cover=SCENES[key]
    text(1260,51,"关键步骤" if poster else f"第 {k+1} 步  /  共 6 步",33,SOFT,b.SANS)
    if not poster:
        for i in range(6):
            dot(980+24*i,51,7,G if i<=k else DIM)
    result=scene(cover if poster else k,p)
    assert b.label(result,47,WHITE,b.KAI).width<1490, (key,k)
    text(800,690,result,47,G if k==5 else WHITE,p=stage(p,.43,.86))
    mark(692,735,216,Y,stage(p,.80,.98))


def extents(k,p):
    t=stage(p)
    for row in range(2):
        y=323+215*row
        tag(202,y,"物理块" if row else "逻辑块",G if row else BLUE,42)
        if row and not k:continue
        for i in range(100):
            x=376+i*11
            color=(G if row else BLUE) if i!=17 or k<row+3 else Y
            box(x,y-25,9,50,color,None,2)
        for n in (0,17,99):
            if n!=17 or k>=row+3:
                text(380+n*11,y-60 if not row else y+60,n+row*100,36,Y if n==17 else WHITE,NUM)
    if k>=2:
        tag(1098,430,"起点 0 → 100，长度 100",WHITE,39)
        arrow([(380,359),(380,499)],stage(p) if k==2 else 1,Y)
    if k>=4:arrow([(567,359),(567,499)],t if k==4 else 1,Y)
    if k==5:
        for i in range(3):
            box(1512+i*12,513,10,50,Y,None,2)
    return ["文件的逻辑块编号为 0 至 99","物理块也恰好连续","一条区段记录描述 100 个块",
            "逻辑块 17 距起点 17 个块","物理块号 = 100 + 17 = 117","新增的块若不连续，就再记一段"][k]


def readonly(k,p):
    t=stage(p)
    window(289,415,"阅读器",BLUE)
    tag(289,436,"显示笔记" if k>=3 else "打开笔记",WHITE,38)
    b.folder(1323,410)
    tag(1323,546,"课程笔记",SOFT)
    if k>=1:
        flow((500,355),(656,355),t if k==1 else 1,Y)
        tile(845,355,"只读打开",G,326,90,41)
    if k>=2:
        flow((1026,355),(1208,355),t if k==2 else 1,Y)
        tile(845,548,"描述符可读",G,326,86,37)
    if k==3:flow((1208,462),(499,462),t,G,"内容")
    if k>=4:
        flow((500,461),(792,461),t if k==4 else 1,Y)
        tag(834,461,"×",RED,60)
        tag(1001,461,"写入失败",RED)
    return ["任务只需要读取文件","请求只读打开，检查权限","得到只读描述符","通过描述符读出内容",
            "同一个只读描述符不能用于写入","完成阅读无需整个目录的写权限"][k]


def vm(k,p):
    t=stage(p)
    tag(330,259,"客户物理页",SOFT,36)
    tag(800,259,"二阶段映射",SOFT,36)
    tag(1280,259,"宿主物理页",SOFT,36)
    for j,(name,page,c) in enumerate([("甲",20,BLUE),("乙",37,G)]):
        if k<j:continue
        y=361+j*186
        tile(330,y,"虚拟机"+name+" · 页 5",c,438,111,40)
        if k>=2+j:
            progress=t if k==2+j else 1
            arrow([(573,y),(1053,y)],progress,c)
            tag(809,y-48,name+"的映射",c,31)
            tile(1280,y,"页 "+str(page),c,381,111,49)
            if k==4:
                dot(between(580,1046,t),y,16,Y)
                if t==1:dot(1412,y,16,Y)
            if k==5:dot(1412,y,16,Y)
    return ["先确定地址属于哪台虚拟机","两台机器都有自己的第 5 号页","甲的页 5 映射到宿主页 20",
            "乙的页 5 映射到宿主页 37","写入不同的宿主页，数据互不覆盖","私有映射可以隔离，显式共享时也可以重合"][k]


SCENES.update({
    "15b":(extents,4),"16a":(readonly,4),"16b":(vm,5)
})
