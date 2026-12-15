"""System calls and I/O. Yellow carries control, green carries payload data."""
from math import pi, sin, cos
import board as b
from board import arrow, box, dot, line, BLUE, G, Y, WHITE, DIM, SOFT, RED, DEEP
from focus import chip, tile, label, heading, PANEL, DARK
from pv_scenes import span, mix, badge, LILAC


def phase(k,step,p,start=.08,end=.8):
    return span(p,start,end) if k==step else int(k>step)


def note(s,c=WHITE):
    label(800,603,s,c,40,1440)


def send(x,z,y,t,c=Y):
    arrow([(x,y),(z,y)],t,c)
    if 0<t<1:
        dot(mix(x,z,t),y,12,c)
        dot(mix(x,z,t),y,6,DEEP)


def read_file(key,k,p):
    heading("应用进程","内核","文件页缓存")
    entered=phase(k,1,p)
    checked=phase(k,2,p)
    hit=phase(k,3,p)
    returned=phase(k,5,p)
    tile(262,256,402,92,"read(3, buf, 4)",BLUE,41)
    tile(800,256,349,92,"描述符 3" if entered==1 else "描述符表",Y if entered==1 else DIM,40)
    tile(1338,256,395,92,"命中缓存" if hit==1 else "查找文件页",G if hit==1 else DIM)
    send(471,616,256,entered)
    send(986,1131,256,hit)
    label(262,354,"用户缓冲区",SOFT,34)
    label(800,354,"已打开，允许读" if checked==1 else "检查访问权限",G if checked==1 else SOFT,34)
    label(1338,354,"当前位置到文件末尾" if k>=4 else "等待读取",SOFT,34)
    for j in range(4):
        x=112+100*j
        tile(x,442,87,84,"·",DIM,39)
    if k>=4:
        for j,ch in enumerate("AB"):
            x=1236+j*100
            tile(x,442,86,84,ch,G,41)
            t=span(p,.06+j*.32,.47+j*.35) if k==4 else 1
            if t:
                tile(mix(x,112+j*100,t),442,86,84,ch,G,41)
        line(1391,389,1391,496,RED,5)
        label(1463,442,"末尾",RED,32)
    if k==5:
        send(790,453,527,returned)
        label(263,528,"返回 2" if returned==1 else "等待返回",Y,36)
    elif hit==1:
        label(800,528,"本次读取无需访问设备",G,36,590)
    note(("描述符 3 指向已打开的文件，申请最多 4 字节","把描述符、缓冲区地址和长度交给内核",
          "描述符要在当前进程的表中查找","本次请求的内容已在内存中",
          "只复制 A 和 B，缓冲区后两格保持原样","实际读取 2 字节，文件未变时再从末尾读会返回 0")[k])
    return "系统调用",BLUE


def dma(key,k,p):
    issued=phase(k,1,p)
    filled=(2*phase(k,2,p)+phase(k,3,p)+phase(k,4,p,.03,.32))/4
    irq=phase(k,4,p,.4,.86)
    synced=phase(k,5,p,.26,.8)
    heading("处理器","设备控制器","内存缓冲区")
    chip(262,323,("驱动","驱动","已提交","其他任务","处理中断" if irq==1 else "其他任务","检查同步")[k])
    box(632,232,336,184,PANEL,BLUE,22)
    for j in range(8):
        box(669+34*j,416,19,19,Y,None,2)
    for j in range(3):
        dot(671+j*30,265,8,G if filled*3>j else DIM)
    label(800,339,"传输结束" if filled==1 else "DMA 读" if issued==1 else "等待命令",WHITE,40)
    send(401,622,291,issued)
    send(622,401,370,irq)
    if issued:
        label(510,235,"读请求",Y,31)
    if irq:
        label(510,425,"中断",Y,31)
    if filled:
        arrow([(980,321),(1135,321)],1,G,p if filled<1 else 0)
        label(1056,261,"数据",G,31)
    box(1144,231,388,185,DARK,G if synced==1 else BLUE,18)
    for j in range(8):
        x=1162+j*44
        box(x,251,38,91,PANEL,DIM,6)
        fraction=max(0,min(1,8*filled-j))
        if fraction:
            box(x+2,253,34*fraction,87,G,None,4)
    label(1338,378,f"{round(4096*filled)} / 4096 B",WHITE,35)
    tile(1338,504,393,80,"软件可以使用" if synced==1 else "等待同步" if filled==1 else "尚未就绪",G if synced==1 else Y)
    label(563,504,("分配并映射缓冲区","方向、DMA 地址、长度","数据从设备直接写入内存",
                   "处理器可与传输并行工作","收到通知后检查完成状态","确认成功，按映射要求同步")[k],SOFT,36,922)
    note(("4 KiB = 4096 字节，设备需要可访问的缓冲区","黄色虚线传递控制信息",
          "绿色实线传递数据，处理器无需逐字节复制","进度条仍未填满，软件不能提前使用这块数据",
          "设备完成传输，驱动还要检查结果","数据可用之后，等待它的任务才有条件继续")[k])
    return "直接传输",G


def polling(key,k,p):
    label(279,160,"处理器操作",SOFT)
    label(793,160,"事件顺序",SOFT)
    label(1362,160,"设备状态位",SOFT)
    for j,y in enumerate((283,477)):
        active=j==0 or k>=3
        index=k if not j else k-3
        ready=phase(k,2 if not j else 4,p,.06,.30)==1
        label(160,y,"中断" if j else "忙轮询",LILAC if j else BLUE,37)
        tile(1359,y,292,94,"1  就绪" if ready else "0  等待" if active else "未开始",G if ready else DIM)
        for i in range(3):
            x=405+i*289
            value=(("查到 0","查到 0","查到 1"),("其他任务","收到中断","处理结果"))[j][i]
            done=index>i or index==i and p>=.68
            c=(G if i==2 else LILAC if j and i==0 else Y) if done else DIM
            tile(x,y,231,86,value if done else "—",c,36)
            if i and done:
                send(x-163,x-121,y,1,BLUE)
        if (not j and k<=2) or (j and k==4):
            if not j:
                send(405+289*index,1359,y-62,span(p,.05,.30))
            send(1359,405+289*index,y+63,span(p,.32,.67))
    note(("请求已经发出，状态位仍为 0","重复读状态会占用处理器时间","这次第 3 次查询才发现设备已就绪",
          "另起一次请求，允许处理器先去执行其他任务","由设备通知处理器，进入中断处理路径",
          "事件密集时，可由中断触发一轮批量轮询")[k])
    return "通知策略",Y


def buffered_write(key,k,p):
    cached=phase(k,1,p)
    returned=phase(k,3,p)
    sent=phase(k,5,p)
    sync=phase(k,6,p)
    flushed=phase(k,7,p,.42,.89)
    ack=phase(k,8,p)
    done=phase(k,9,p)
    heading("应用进程","内核页缓存","存储设备")
    tile(262,274,360,90,"write()" if k<6 else "fsync()",BLUE,43)
    label(262,375,"同步成功" if done==1 else "等待同步" if k>=6 else "写入已返回" if returned==1 else "提交新值",Y,36)
    tile(800,274,351,90,"新值" if cached==1 else "旧值",G if cached==1 else DIM,41)
    label(800,374,"同步已确认" if ack==1 else "等待设备确认" if k>=6 else "发起回写" if k==5 else "脏页" if k>=2 else "易失内存",Y,37)
    label(1338,221,"设备易失缓存",SOFT,32)
    tile(1338,288,359,78,"新值" if sent==1 else "未收到",G if sent==1 else DIM)
    label(1338,435,"持久介质",SOFT,32)
    tile(1338,505,359,80,"新值" if flushed==1 else "旧值",G if flushed==1 else BLUE,39)
    if k<6:
        send(452,613,269,cached,G)
        send(613,452,333,returned)
        send(986,1149,269,sent,G)
    else:
        send(452,613,253,sync)
        send(986,1149,253,phase(k,7,p,.07,.40))
        send(1149,986,324,ack)
        send(613,452,324,done)
        arrow([(1338,332),(1338,397)],flushed,G)
    if k>=3:
        status=("突然断电会怎样？","断电可能丢失新值","新值已到设备易失缓存" if sent==1 else "正在回写到设备","还要同步相关元数据",
                "设备按要求完成刷新" if flushed==1 else "请求刷新设备缓存","设备向内核报告完成","应用检查同步的返回值")[k-3]
        tile(529,504,780,83,status,RED if k in (4,5) else G if k>=8 else Y,36)
    note(("本例更新一个已有文件，普通缓冲写入","先复制到内存中的页缓存","脏页记录还需要写回的修改",
          "此时请对照右下角，持久介质上保存的是哪个版本？","继续观察没有断电时的写回过程",
          "设备收到数据后，仍可能需要刷新自己的缓存","文件同步需要等待写入以及必要的元数据更新",
          "假设设备遵守刷新约定，才能依赖持久化结果","绿色传数据，黄色传请求和完成通知",
          "write() 成功只说明本次写入成功，持久化还要看同步结果")[k])
    return "缓冲写入",BLUE


# Each entry is (first beat, device or CPU, data block, buffer index).
SINGLE=((0,0,"甲",1),(2,1,"甲",1),(4,0,"乙",1),(6,1,"乙",1))
DOUBLE=((0,0,"甲",1),(2,1,"甲",1),(2,0,"乙",2),(4,1,"乙",2))


def double_buffer(key,k,p):
    label(223,156,"每格一拍",SOFT,33)
    for j in range(8):
        label(509+134*j,156,str(j+1),SOFT,32)
    for i,plan in enumerate((SINGLE,DOUBLE)):
        # The third cue zooms in on the single-buffer stall before the
        # comparison catches up to the same beat in the fourth cue.
        y=225+201*i
        end=2*sum(phase(k,n,p) for n in ((1,2,4,5) if not i else (1,3,4)))
        label(164,y+13,("单缓冲","双缓冲")[i],(BLUE,LILAC)[i],39)
        label(164,y+75,f"{int(end)} 拍",SOFT,34)
        for r,name in enumerate(("设备","处理器")):
            label(356,y+r*80,name,SOFT,33)
            for j in range(8):
                box(445+j*134,y+r*80-34,127,68,DARK,DIM,8)
        for start,r,block,buf in plan:
            t=min(1,max(0,(end-start)/2))
            if t==0:
                continue
            x=445+134*start
            v=y+80*r
            c=(G,Y)[r]
            box(x,v-34,261*t,68,c,None,8)
            if t>.75:
                label(x+130,v,("读" if not r else "算")+block+f"  ·  区 {buf}",DEEP,33,247)
        if not i and k>=2:
            tile(844,y,261,68,"等待区 1",RED,32)
        if i and k>=3:
            b.d.rounded_rectangle((706,y-41,980,y+121),13,outline=WHITE,width=3)
        if end:
            x=440+end*134
            line(x,y-43,x,y+123,SOFT,3)
    note(("每块都要先读两拍，再计算两拍","同一块数据必须读完才能交给处理器",
          "第 3、4 拍，处理器占用区 1，设备不能覆盖甲","第 3、4 拍，在区 1 算甲，在区 2 读乙",
          "第 6 拍结束，双缓冲已完成，单缓冲只读完乙","两种方案都做了相同的读取和计算",
          "用时从 8 拍降到 6 拍，节省 2 ÷ 8 = 25%","设备填完才能读，处理器用完才能覆盖")[k])
    return "并行时段",G


def wake(key,k,p):
    # In this example the interrupt handler returns to task B first.
    stage=k if k==0 or p>=.55 else k-1
    names=("甲","内核","乙","中断处理","中断处理","乙","甲","甲")
    chip(269,324,names[stage])
    label(269,167,"单核处理器",SOFT)
    label(269,461,"乙被打断" if stage in (3,4) else "乙继续执行" if stage==5 else "正在执行",SOFT,33)
    label(976,167,"进程甲的状态",SOFT,37)
    for i,(x,name,c) in enumerate(((611,"运行",BLUE),(978,"阻塞",RED),(1345,"就绪",G))):
        active=(0,0,1,1,2,2,0,0)[stage]==i
        tile(x,283,243,90,name,c if active else DIM,42)
        if active:
            badge(x,211,"甲",c,24)
    send(745,844,283,phase(k,2,p),Y)
    send(1112,1211,283,phase(k,4,p),Y)
    arrow([(1345,340),(1345,381),(611,381),(611,340)],phase(k,6,p),Y)
    label(978,421,("发起阻塞读取","内核启动设备","等待设备完成","正在处理中断",
                   "唤醒等待者","等待调度","调度器选中甲","甲继续执行")[stage],SOFT,33)
    for j,(name,n) in enumerate((("设备完成",3),("唤醒甲",4),("甲获 CPU",6))):
        x=611+367*j
        ready=stage>=n
        tile(x,514,288,76,name,G if ready else DIM,35)
        if j:
            send(x-212,x-155,514,phase(k,n,p),BLUE)
    note(("甲正在执行 read()，所需数据尚未到达","处理器在甲的内核路径上发出设备请求",
          "甲阻塞后，调度器让乙使用这个核心","中断打断乙，此时甲仍在等待",
          "唤醒把甲移入就绪队列，甲还没有执行","本例中断返回后乙先继续运行",
          "轮到甲后，先完成内核中的读取，再回到用户态",
          "设备完成、线程就绪、重新运行，三者可以发生在不同时刻")[k])
    return "阻塞唤醒",Y


def split_read(key,k,p):
    # Track device completions separately from the kernel's completion accounting.
    joined=sum(phase(k,n,p)==1 for n in (5,7))
    received=sum(phase(k,n,p,.05,.56)==1 for n in (4,6))
    returned=phase(k,9,p)==1
    label(253,161,"应用线程",SOFT)
    label(798,161,"内核中的同一笔读取",SOFT,36,505)
    label(1364,161,"设备传输",SOFT)
    tile(253,273,345,92,"read()     8000 B",BLUE,36)
    send(439,564,273,phase(k,1,p))
    state=("准备读取","发出请求","阻塞等待","阻塞等待","阻塞等待","阻塞等待",
           "阻塞等待","等待唤醒","已就绪" if p>=.8 else "等待唤醒","返回 8000 B" if returned else "再次运行")[k]
    tile(253,429,344,88,state,G if returned else Y if k>=8 else DIM,38)
    if k==8:
        send(565,437,429,span(p))
    if k==9:
        arrow([(574,303),(528,303),(528,429),(437,429)],span(p),G)
        arrow([(574,429),(437,429)],span(p),G)
    for j,(name,c) in enumerate((("甲",BLUE),("乙",LILAC))):
        y=258+149*j
        start=3+2*j
        if k>=2:
            t=phase(k,2,p)
            if t>.64:
                tile(794,mix(332,y,t),427,92,f"{name}    [{4000*j}, {4000*(j+1)})",G if j<joined else c,38)
            elif not j:
                tile(794,332,427,111,"8000 B",BLUE)
        if k>=start:
            send(1020,1160,y-24,phase(k,start,p))
        if k>=start+1:
            send(1160,1020,y+32,phase(k,start+1,p,.56,.95))
        amount=.5*(phase(k,start,p)+phase(k,start+1,p,.05,.56))
        box(1173,y-43,360,86,DARK,DIM,14)
        if amount:
            box(1178,y-38,350*amount,76,"#154b43",None,9)
        label(1353,y,f"{round(4000*amount)} / 4000 B",G if j<received else WHITE,34)
    if k<2:
        tile(794,332,427,111,"8000 B" if k else "等待提交",BLUE)
    label(794,519,f"内核待确认   {2-joined} 段" if k>=2 else "尚未拆分",Y,36)
    label(1353,519,f"已完成   {received*4000} B",G,35)
    note(("教学设备每次最多传输 4000 字节","本次缓存未命中，应用发起一次阻塞读取",
          "甲负责前 4000 字节，乙负责后 4000 字节","设备先处理甲，乙仍在等待",
          "第一次完成通知到达，应用要求的数据收齐了吗？","内核记下甲成功，待完成数从 2 降到 1",
          "乙的数据到达，内核还要核对第二次完成状态","待完成数归零，两段均成功，满足本例的返回条件",
          "唤醒后还要等调度器把处理器交给它","应用收到一次结果，设备报告了两次完成")[k])
    return "请求汇合",BLUE


# A period means dequeue. The second write cue performs two separate operations.
OPERATIONS=("", "甲", "乙丙", ".", ".", "丁", "戊", "己", "", "")


def ring_states():
    slots=[""]*4
    read=write=count=0
    yield tuple(slots),read,write,count
    for op in "".join(OPERATIONS):
        if op==".":
            slots[read]=""
            read=(read+1)%4
            count-=1
        else:
            slots[write]=op
            write=(write+1)%4
            count+=1
        yield tuple(slots),read,write,count


RING=tuple(ring_states())


def ring(key,k,p):
    # The markers indicate the next operation. A wrap moves clockwise from 3 to 0.
    base=sum(map(len,OPERATIONS[:k]))
    seq=OPERATIONS[k]
    idx=1 if len(seq)==2 and p>=.5 else 0
    f=p*len(seq)-idx
    moved=bool(seq) and f>=.37
    slots,r,w,count=RING[base+idx+int(moved)]
    reading=bool(seq) and seq[idx]=="."
    _,old_r,old_w,_=RING[base+idx]
    cx,cy=438,350
    rx,ry=253,162
    b.d.ellipse((cx-rx,cy-ry,cx+rx,cy+ry),outline=DIM,width=6)
    for j in range(4):
        a=(j-1)*pi/2
        x,y=cx+rx*cos(a),cy+ry*sin(a)
        active=bool(seq) and j==(old_r if reading else old_w)
        edge=(G if reading else Y) if active else BLUE if slots[j] else DIM
        tile(x,y,224,90,f"槽 {j}    {slots[j] or '空'}",edge,40)
        if active:
            t=span(f,.03,.37)
            if t<1:
                line(x-88,y+34,x-88+176*t,y+34,edge,5)
    # Separate arrow shafts so a shared index never hides either pointer.
    for j,initial in enumerate((old_r,old_w)):
        turn=span(f,.37,.87) if seq and reading==(j==0) else 0
        a=(initial+turn-1)*pi/2
        dx,dy=cos(a),sin(a)
        side=17 if j else -17
        def pt(d):
            return cx+dx*138*d-dy*side,cy+dy*110*d+dx*side
        arrow([pt(.32),pt(.96)],1,Y if j else G)
    dot(cx,cy,32,DEEP)
    dot(cx,cy,20,SOFT)
    label(1187,164,"指向下一次操作的位置",SOFT,36,620)
    tile(1023,244,292,81,f"读指针   {r}",G,36)
    tile(1353,244,292,81,f"写指针   {w}",Y,36)
    hidden=(k==7 and moved) or (k==8 and p<.32)
    label(1188,349,"计数   ? / 4" if hidden else f"计数   {count} / 4",WHITE,41)
    if k==9:
        label(1188,423,"从读指针开始，顺时针取",SOFT,33,560)
        for j in range(4):
            t=span(p,.02+j*.2,.20+j*.2)
            tile(967+j*147,507,123,79,slots[(r+j)%4] if t==1 else "·",G if t==1 else DIM,42)
    else:
        status="两根指针重合，满还是空？" if hidden else (
            "已满，不能覆盖未读数据" if count==4 else "空队列" if count==0 else f"空闲槽位   {4-count} 个")
        tile(1187,469,637,104,status,RED if count==4 and not hidden else BLUE,37)
    note(("本例额外维护计数，四个槽位全都可以使用","设备写入甲，再把写指针从 0 移到 1",
          "先放乙，再放丙，写指针每次只前进一步","取走甲，槽 0 可以复用","取走乙，下一次从槽 2 读取",
          "写完槽 3 后，(3 + 1) 对 4 取余得到 0","戊占用槽 0，丙和丁仍留在原来的位置",
          "两根指针都指到槽 2，下一次应先取谁？" if p>=.87 else "把己写入槽 1，再移动写指针","计数为 4，读写位置相同也可能表示已满",
          "现在按队首顺序预览，取走丙后才会剩下丁、戊、己")[k])
    return "环形队列",G


SCENES = {"02a":read_file, "12a":dma, "12b":polling, "12c":buffered_write,
          "12d":double_buffer, "12e":wake, "12f":split_read, "12g":ring}
