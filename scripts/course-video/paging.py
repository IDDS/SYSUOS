"""Memory lessons. Keep the page, its translation and its data visually distinct."""
from math import cos, sin, pi
import board as b
from board import box, line, dot, arrow, BLUE, G, Y, RED, DIM, SOFT, WHITE, DEEP
from focus import label, tile, DARK, PANEL, chip
from pv_scenes import badge, span, mix, LILAC


def note(s, color=WHITE):
    label(800,602,s,color,40,1440)


def phase(k, step, p, lo=.08, hi=.78):
    return span(p,lo,hi) if k==step else int(k>step)


def route(points,t,color):
    arrow(points,t,color)
    if 0<t<1 and len(points)==2:
        (x,y),(a,z)=points
        dot(mix(x,a,t),mix(y,z,t),13,color)
        dot(mix(x,a,t),mix(y,z,t),6,WHITE)


def translate(key,k,p):
    split=phase(k,1,p)
    walk=phase(k,2,p,.32,.90)
    fill=phase(k,3,p,.31,.85)
    data=phase(k,4,p,.18,.83)
    tile(280,190,400,85,"虚拟地址   2050",BLUE,42)
    tile(792,190,448,85,"页号   2" if split else "页大小   1024 B",BLUE,41)
    tile(1315,190,420,85,"页内偏移   2" if split else "偏移   ？",Y,41)
    route([(487,190),(559,190)],split,BLUE)
    for x,h in [(280,"内存中的页表"),(792,"快表  TLB"),(1315,"物理内存")]:
        label(x,325,h,SOFT,37)
    route([(792,238),(792,292)],phase(k,1,p,.58,.98),BLUE)
    tile(792,417,380,96,"页 2  →  框 7" if fill==1 else "未命中" if k>=2 else "查页号 2" if k else "等待查询",
         G if fill==1 else RED if k>=2 else BLUE,40)
    route([(597,389),(474,389)],walk,Y)
    tile(280,417,370,96,"框 7  ·  可读" if k>=3 else "查页 2" if walk else "页表项",G if k>=3 else DIM,39)
    route([(472,448),(594,448)],fill,G)
    route([(990,417),(1103,417)],data,G)
    route([(1490,239),(1490,362)],data,Y)
    tile(1315,417,402,88,"地址   7170" if data==1 else "框 7" if k>=3 else "等待读取",G if data else DIM,41)
    if k>=3:
        label(280,512,"有效且已驻留",G,34)
        label(792,512,"回填翻译记录",G,34)
    if data:
        label(1315,512,"7168  +  2",Y,36)
    note(("先按页大小拆开字节地址","2050  =  2 × 1024  +  2","硬件查页表，确认页面是否驻留",
          "页号换成页框号，偏移留在原处","页框号确定起点，页内偏移选中目标字节","本次快表未命中 1 次，缺页 0 次，读盘 0 次")[k])
    return "地址翻译",BLUE


def crossing(key,k,p):
    label(195,210,"虚拟地址",SOFT)
    label(195,315,"页内偏移",Y)
    label(195,514,"物理地址",G)
    idx=min(3,max(0,k-3))
    for m,(page,frame,color) in enumerate(((0,3,BLUE),(1,7,LILAC))):
        x=586+m*636
        ready=k>=3+2*m
        label(x,147,f"虚拟页 {page}" if k else "每页 16 B",color,33)
        if ready:
            label(x,407,f"页框 {frame}    起点 {frame*16}",color,35)
    line(904,135,904,363,RED,4)
    label(904,410,"页边界",RED,32)
    for j,va in enumerate(range(14,18)):
        page,off=divmod(va,16)
        x=450+j*272+page*92
        c=(BLUE,LILAC)[page]
        tile(x,210,182,73,str(va),c,44)
        visible=phase(k,1+page,p,.06,.78)
        if visible:
            route([(x,252),(x,273)],visible,Y)
        tile(x,315,182,70,str(off) if visible==1 else "?",Y if visible else DIM,41)
        t=phase(k,j+3,p,.10,.80)
        pa=(3,7)[page]*16+off
        tile(x,514,172,76,str(pa) if t==1 else "?",G if t else DIM,42)
        if 0<t<1:
            badge(x+(-111 if page==0 else 111),mix(320,510,t),str(off),Y,29)
    if k>=3:
        x=mix([450,722,1086,1358][max(0,idx-1)],[450,722,1086,1358][idx],span(p,0,.32))
        line(x-75,243,x+75,243,Y,6)
    if k>5 or (k==5 and p>.8):
        label(904,512,"跳过 48 B",RED,32)
    note(("读取四个相邻字节，地址每次加 1","第 0 页到 15 为止，地址 16 的偏移是多少？",
          "16 = 1 × 16 + 0，偏移从 0 重新开始","48 + 14 = 62","63 的下一个字节一定在 64 吗？",
          "重新查页表，7 × 16 + 0 = 112","112 + 1 = 113","虚拟地址只加了 1，物理地址从 63 跳到了 112")[k])
    return "跨页读取",Y


def permissions(key,k,p):
    writing=k>=5
    blocked=k>=6
    label(260,167,"用户程序",SOFT)
    label(800,167,"页表项与权限检查",SOFT)
    label(1340,167,"物理页框 7",SOFT)
    chip(260,328,"写入 6" if writing else "读取" if k else "用户态")
    tile(800,251,462,78,"页 2   →   框 7",BLUE,39)
    tile(682,364,217,85,"读  允许",G if not writing else DIM,36)
    tile(918,364,217,85,"写  禁止",RED if writing else DIM,36)
    tile(1340,251,367,78,"偏移 12",Y,39)
    tile(1340,364,367,86,"值   5" if k>=3 else "待访问",G if k>=3 else DIM,43)
    route([(395,328),(561,328)],phase(k,5 if writing else 1,p),Y if writing else BLUE)
    if not writing:
        route([(1039,364),(1147,364)],phase(k,3,p,0,.53),G)
        if k==4:
            route([(1340,415),(1340,510),(260,510),(260,425)],span(p,0,.18),G)
            badge(mix(1340,260,span(p,.18,.86)),510,"5",G)
        else:
            label(800,505,"映射有效    ·    页面驻留    ·    用户可读",G,37,1200)
    else:
        line(1046,364,1142,364,DIM,4)
        if blocked:
            for d in (-23,23):
                line(1094-d,341,1094+d,387,RED,8)
        if k>=7:
            route([(918,415),(918,459)],phase(k,7,p),RED)
            tile(800,510,770,86,"内核接管异常" if k==7 else "内核检查   ·   不允许写时复制",RED,38)
        else:
            tile(800,508,640,82,"写入未生效" if blocked else "同一地址，换成写操作",Y)
    note(("虚拟页 2，页内偏移 12","请求中既有地址，也有访问类型","读权限允许，保留偏移 12",
          "在页框 7 中读取偏移 12 处的数据","程序收到 5","找到页框就能写入吗？","写权限检查失败，拦下 6",
          "控制权转交内核，数据没有改动","本例是真正的只读页","写入失败，页框 7 中的原值 5 得以保留")[k])
    return ("写检查",RED) if writing else ("读检查",G)


def tagged(key,k,p):
    second=4<=k<=7
    current=1 if second else 0
    c=LILAC if second else BLUE
    label(262,169,"当前地址空间",SOFT)
    chip(262,320,"乙" if second else "甲")
    tile(262,491,365,82,f"标识 {current+1}   页 5",c)
    label(815,168,"快表中的两条记录",SOFT,38,540)
    for x,h in zip((617,808,999),("标识","页号","页框号")):
        label(x,239,h,SOFT,32)
    for j,(name,f,col) in enumerate((("甲",3,BLUE),("乙",8,LILAC))):
        y=325+126*j
        t=phase(k,(2,7)[j],p)
        tile(1367,y,326,88,f"{name}   页 5 → 框 {f}",col,35)
        route([(1194,y),(1093,y)],t,col)
        for n,val in enumerate((j+1,5,f)):
            edge=col if t==1 else DIM
            if k in (5,6) and j==0:
                edge=(RED,G,DIM)[n]
            if k in (3,9) and j==0:
                edge=G
            tile(617+n*191,y,170,85,str(val) if t==1 else "—",edge,43)
    label(1367,239,"各自的页表",SOFT,34)
    if k in (1,3,5,6,9):
        route([(400,325),(522,325)],span(p),c)
    if k in (5,6):
        label(617,533,"2 ≠ 1",RED,36)
        label(808,533,"5 = 5",G,36)
    note(("虚拟页号相同，两个程序的物理页框不同","查询键是标识和虚拟页号，快表初始为空",
          "甲的页表提供翻译，填入第一行","两列同时匹配，直接使用页框 3","切换到乙，甲的记录仍然有效",
          "页号相同，第一列也匹配吗？","找不到 (2, 5)，继续查乙的页表","两条翻译共存，分别指向框 3 和框 8",
          "切回甲，恢复标识 1","(1, 5) 命中第一行，页内偏移不变")[k])
    return "快表标识",c


def cow(key,k,p):
    # The new page exists for one cue before the child's translation changes.
    copied=phase(k,6,p,.08,.91)
    switched=phase(k,7,p,.12,.68)
    written=phase(k,8,p,.16,.75)
    label(268,153,"同一虚拟地址",SOFT)
    label(724,153,"页表映射",SOFT)
    label(1262,153,"物理内存",SOFT)
    for j,(name,c) in enumerate((("父进程",BLUE),("子进程",LILAC))):
        y=269+j*213
        if j and not k:
            tile(266,y,374,110,"尚未创建",DIM)
            continue
        writable=k==0 or (j and switched==1)
        value="可写" if writable else "只读"
        tile(266,y-21,374,83,f"{name}    {value}",c,39)
        info="私有页" if k==0 else "共享原页" if switched<1 else "原页"
        color=c
        if k in (3,9):
            info="读到 9" if j and written else "读到 7"
        elif j and k>=4:
            info=("请求写 9","保护异常",
                  "等待复制" if copied<1 else "等待改映射",
                  "准备重试" if switched==1 else "等待改映射",
                  "已写入 9" if written==1 else "重试写 9")[k-4]
            color=RED if k in (4,5) else Y
        label(266,y+55,info,color,35)
        if not j:
            route([(467,247),(985,247)],1,BLUE)
        else:
            if switched<1:
                route([(467,461),(585,461),(838,303),(985,303)],phase(k,1,p),LILAC)
            else:
                route([(467,461),(985,461)],1,LILAC)
            if k in (4,5):
                line(608,414,641,471,RED,10)
                badge(mix(487,596,phase(k,4,p)),461,"9",Y,27)
            if 0<switched<1:
                line(476,492,476+481*switched,492,Y,6)
            if k==8 and written<1:
                badge(mix(490,970,written),461,"9",Y,28)
    for j in range(2):
        y=269+j*213
        if j and k<6:
            tile(1262,y,510,130,"空闲页框",DIM)
            continue
        color=G if j else BLUE
        box(1006,y-76,512,152,PANEL,color,17)
        label(1106,y,"框 8" if j else "框 3",color,41)
        for i in range(6):
            x=1220+49*i
            active=not j or copied>=(i+1)/6
            fill=(Y if i==2 else color) if active else DARK
            box(x-21,y-43,42,86,fill,None,6)
            if active and i==2:
                label(x,y,"9" if j and written==1 else "7",DEEP,41)
            if j and k==6:
                t=span(copied,i/6,(i+1)/6)
                if 0<t<1:
                    dot(x,mix(346,403,t),12,Y if i==2 else G)
    if k==6:
        label(814,526,f"复制进度  {int(copied*100)}%",G,31)
    if k==7 and switched==1:
        label(720,520,"更新地址翻译",G,34)
    note(("黄色格标出要跟踪的整数，其余色块代表页中其他数据","建立两份映射，共享一份数据页",
          "共享时，两边都要拦截写入","只读时无需复制数据页","如果直接改共享页，谁会看到变化？",
          "内核检查通过，允许写时复制","新页也含有 7，写入 9 还没有发生",
          "只改子进程的映射，再使旧翻译失效","重试原来的写指令，这次写入页框 8","父进程读到 7，子进程读到 9")[k])
    return "写时复制",LILAC


def levels(key,k,p):
    for j,(x,name,bits,num,c) in enumerate(((293,"一级索引","00010",2,BLUE),
            (800,"二级索引","00011",3,LILAC),(1307,"页内偏移","000101",5,Y))):
        label(x,160,name,c,36)
        tile(x,241,444,85,(bits+(f"   →   {num}" if k>=2 else "")) if k else f"{len(bits)} 位",c,42)
        t=phase(k,3+j,p,.05,.6)
        if j<2:
            label(x,336,("根页表","二级页表")[j],SOFT,34)
            for r in (-1,0,1):
                y=447+r*57
                hot=r==0 and t==1
                box(x-215,y-25,430,51,PANEL if hot else DARK,c if hot else DIM,8)
                label(x-155,y,str(num+r),c if hot else SOFT,33)
                line(x-110,y-19,x-110,y+19,DIM,2)
                label(x+52,y,("下级表基址","页框 9")[j] if hot else "…",c if hot else SOFT,34)
            if t:
                line(x-236,378,x-236,mix(378,447,t),c,4)
                dot(x-236,mix(378,447,t),9,c)
            route([(x+222,447),(x+284,447)],phase(k,3+j,p,.6,.95),c)
        else:
            label(x,337,"目标数据",SOFT,34)
            tile(x,446,423,157,("576 + 5 = 581" if k>=6 else "页框 9" if k>=4 else "等待翻译"),G if k>=6 else DIM,42)
            route([(1492,289),(1492,365)],phase(k,6,p),Y)
    note(("虚拟页号占 10 位，偏移占 6 位","每组 5 位可索引 32 个表项","页号 2 × 32 + 3 = 67，地址 67 × 64 + 5 = 4293",
          "快表未命中，从页表根出发，先找下一张表","第二次查表得到页框号，映射有效且可访问",
          "偏移范围 0 到 63，每个页框 64 字节","页框 9 覆盖字节地址 576 到 639，581 在其中","虚拟页 67 换成页框 9，偏移 5 不变，再访问数据")[k])
    return "两级页表",BLUE


LRU_REFS=(1,2,3,1,4,2)
FIFO_REFS=(1,2,3,4,1,2,5,1,2,3,4,5)
FIFO_END=(0,3,4,6,7,9,11,12)


def access(refs,capacity,lru=False):
    """Yield the physical slots and the policy order independently after each access."""
    slots=[None]*capacity
    order=[]
    misses=0
    yield tuple(slots),(),0,False,None
    for page in refs:
        hit=page in order
        victim=None
        if not hit:
            misses+=1
            if len(order)==capacity:
                victim=order.pop(0)
            slots[slots.index(victim)]=page
            order.append(page)
        elif lru:
            order.remove(page)
            order.append(page)
        yield tuple(slots),tuple(order),misses,hit,victim


def ref_line(refs,n,t):
    label(204,182,"访问页号",SOFT)
    dx=1152/len(refs)
    for i,page in enumerate(refs):
        x=344+dx*(i+.5)
        tile(x,182,min(dx-12,144),72,str(page),Y if i==n-1 else BLUE if i<n else DIM,41)
    if n:
        x=344+dx*(max(0,n-2)+.5+(span(t,0,.21) if n>1 else 0))
        b.d.polygon([(x-16,244),(x,223),(x+16,244)],fill=Y)


def queue(y,cap,before,after,page,t):
    # A hit in LRU moves above the other pages. FIFO never reorders a hit.
    x0,dx=420,153
    for i in range(cap):
        box(x0+i*dx-65,y-48,130,96,DARK,DIM,12)
    for val in dict.fromkeys(before+after):
        old=before.index(val) if val in before else len(after)-1
        new=after.index(val) if val in after else old
        x=x0+dx*mix(old,new,t)
        v=y
        c=BLUE
        if val not in after:
            if t>=.45:
                continue
            x-=90*t/.45
            c=RED
        elif val not in before:
            if t<.55:
                continue
            v+=64*(1-t)/.45
            c=Y
        elif val==page:
            v-=81*sin(pi*t) if new!=old else 10*sin(pi*t)
            c=G
        badge(x,v,str(val),c,36)


def lru(key,k,p):
    states=list(access(LRU_REFS,3,True))
    slots,order,misses,hit,victim=states[k+1]
    prev,old,count,_,_=states[k]
    page=LRU_REFS[k]
    t=span(p,.19,.79)
    ref_line(LRU_REFS,k+1,p)
    label(188,322,"物理页框",SOFT)
    label(188,502,"新近顺序",SOFT)
    for j,val in enumerate(slots if t>=.7 else prev):
        x=420+j*153
        label(x,269,f"框 {j}",SOFT,30)
        tile(x,335,130,79,str(val) if val else "—",
             RED if victim and val==victim else (G if hit else Y) if val==page else DIM,41)
    queue(502,3,old,order,page,t)
    label(941,501,"旧 → 新",Y,33)
    label(1311,299,"本次命中" if hit else "本次缺页",G if hit else RED,40)
    tile(1311,394,383,88,f"累计缺页   {misses if t>=.7 else count}",BLUE,40)
    label(1311,499,"只更新顺序" if hit else f"淘汰页 {victim}" if victim else "使用空框",Y,36)
    note(("上排记录存放位置，下排按最后访问时间排序","页 2 放入空框，页 1 最久未访问",
          "三个页框装满，下一次访问页 1","页 1 仍在框 0，下一次缺页会淘汰谁？",
          "页 4 占用原来存放页 2 的框 1","页 2 再次缺页，替换框 2 里的页 3")[k])
    return "最近使用",BLUE


def fifo(key,k,p):
    # One narration cue can span several accesses. Stop at each intermediate state.
    start=FIFO_END[max(0,k-1)]
    length=FIFO_END[k]-start
    u=p*length
    pos=min(int(u),max(0,length-1))
    n=start+pos+1 if length else 0
    fraction=u-pos
    t=span(fraction,.12,.76)
    ref_line(FIFO_REFS,n,fraction)
    label(650,270,"装入顺序    旧  →  新",SOFT,31,656)
    label(1181,270,"本次操作",SOFT,31)
    label(1440,270,"累计缺页",SOFT,31)
    for j,capacity in enumerate((3,4)):
        y=354+145*j
        states=list(access(FIFO_REFS,capacity))
        _,order,miss,hit,victim=states[n]
        _,old,count,_,_=states[max(0,n-1)]
        label(189,y,f"{capacity} 个页框",BLUE if not j else LILAC,39)
        queue(y,capacity,old,order,FIFO_REFS[n-1] if n else None,t)
        status="等待访问" if not n else "命中" if hit else f"换出 {victim}" if victim else "填空框"
        tile(1181,y,257,83,status,G if hit else RED if victim else DIM,38)
        badge(1440,y,str(miss if t>=.68 else count),G if hit else Y,44)
    if n==11:
        note("下一次访问页 5，哪一排还留着它？" if t==1 else "两排都要换页，留意页 5 的去向",Y)
    elif n==12:
        note("同一串访问，增加一个页框反而多缺页一次",Y)
    elif n:
        note(f"第 {n} 次读页 {FIFO_REFS[n-1]}    ·    命中时保留原有装入顺序")
    else:
        note("队列从左到右排列，装满后优先换出最左边的页")
    return "先进先出",Y


def clock(key,k,p):
    # Clockwise half-turns. The bit belongs to a resident page, not to the hand.
    angle=pi*(1+sum(phase(k,i,p) for i in (3,5,9)))
    cx,cy=610,366
    b.d.ellipse((cx-309,cy-178,cx+309,cy+178),outline=DIM,width=6)
    for sign in (-1,1):
        arrow([(cx+sign*60,cy+sign*178),(cx-sign*60,cy+sign*178)],1,BLUE)
    arrow([(cx,cy),(cx+181*cos(angle),cy+117*sin(angle))],1,Y)
    dot(cx,cy,22,Y)
    dot(cx,cy,9,DEEP)
    for i,x in enumerate((301,919)):
        clear=phase(k,2+2*i,p,.05,.51)
        removed=i==0 and phase(k,7,p)==1
        placed=i==0 and phase(k,8,p)==1
        selected=not i and k>=6 and not removed
        name=("甲","乙")[i]
        c=RED if selected else G if placed else DIM if removed else (BLUE,LILAC)[i]
        box(x-123,242,246,246,PANEL,c,21)
        label(x,283,f"页框 {i+1}",SOFT,33)
        label(x,358,"丙" if placed else "空" if removed else name,c,63)
        if removed:
            bit="已装入" if placed else "可复用"
        elif k==4 and p>.84:
            bit="访问位  ?"
        else:
            bit="访问位  "+("0" if clear==1 else "1")
        label(x,440,bit,Y if not removed else c,34)
        if 0<clear<1:
            line(x-90,468,x-90+180*clear,468,Y,5)
    tile(1311,225,363,88,"丙已装入" if k>=9 or phase(k,8,p)==1 else "丙等待装入",G if phase(k,8,p)==1 else Y)
    for j,s in enumerate(("遇 1   清零，跳过","遇 0   选为候选")):
        active=k in ((1,2,3,4),(6,7))[j]
        label(1311,351+85*j,s,(G if j==0 else RED) if active else SOFT,36,390)
    note(("两个页框都已占用，指针从甲开始","甲最近被访问过","清除访问位，保留甲的数据","乙也有一次机会",
          "第一轮结束，回到甲时两个访问位各是多少？","扫描期间没有再次访问，甲的访问位仍为 0",
          "选中甲，尚未把丙装入","甲干净且已有有效后备副本，可以省去写回",
          "丙复用页框 1，乙仍在页框 2","下一轮从乙开始，避免每次都从头扫描")[k])
    return "时钟扫描",Y


WINDOW_REFS=(1,2,1,3,2,4,4,4)
WINDOW_END=(0,2,3,4,5,6,7,7,8,8)


def working_set(key,k,p):
    n=WINDOW_END[k]
    old=WINDOW_END[max(0,k-1)]
    t=span(p,.08,.60)
    end=mix(old,n,t)
    shown=round(end)
    colors=(BLUE,LILAC,G,Y)
    label(172,231,"访问序号",SOFT,34)
    label(172,326,"访问页号",SOFT,34)
    for i,page in enumerate(WINDOW_REFS):
        x=389+147*i
        label(x,231,str(i+1),SOFT,32)
        if i<shown:
            badge(x,326,str(page),colors[page-1] if i>=shown-4 else DIM,40)
        else:
            dot(x,326,9,DIM)
    if end:
        left=315+max(0,end-4)*147
        right=315+end*147
        if right-left>30:
            b.d.rounded_rectangle((left,260,right,392),13,outline=Y,width=5)
    label(800,157,"滑动窗口    ·    最多保留最近 4 次访问",Y,36,1200)
    label(172,487,"窗口计数",SOFT,34)
    window=WINDOW_REFS[max(0,shown-4):shown]
    hidden=k==6 or k==7 and p<.25
    for j,c in enumerate(colors):
        freq=window.count(j+1)
        tile(463+294*j,487,257,90,f"页 {j+1}    ×  "+("?" if hidden else str(freq)),DIM if hidden or not freq else c,37)
    if hidden:
        note("同一页只计一次，窗口里一共有几个不同页？",Y)
    elif k==9:
        note("窗口长度 4，工作集大小 2，缺页次数还取决于驻留状态")
    else:
        pages="、".join(map(str,sorted(set(window))))
        note(f"工作集   {{ {pages} }}      共 {len(set(window))} 页" if pages else "还没有访问记录")
    return "工作集",G


SCENES = {"09b":translate, "09d":crossing, "09f":permissions, "09g":tagged,
          "10b":lru, "10c":cow, "10d":fifo, "10e":levels, "10f":clock, "10g":working_set}
