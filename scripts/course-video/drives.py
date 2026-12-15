"""Chapter 11. All offsets, distances and times are from the narrated examples."""
from math import pi, cos, sin
import board as b
from board import box, line, dot, arrow, WHITE, SOFT, DIM, BLUE, Y, G, RED, DEEP
from focus import tile, label, DARK, PANEL
from pv_scenes import span, mix, badge, LILAC


def note(s,c=WHITE):
    label(800,602,s,c,39,1450)


def at(k,n,p,a=.09,z=.82):
    return span(p,a,z) if k==n else int(k>n)


def seek(key,k,p):
    label(315,160,"起点   50",SOFT)
    label(808,160,"到达顺序   90、10、40",WHITE,38,580)
    label(1366,160,"累计移动量",SOFT)
    for row,(path,c) in enumerate((((50,90,10,40),BLUE),((50,40,10,90),G))):
        y=244+row*192
        label(185,y+47,("先来先服务","最短寻道优先")[row],c,37,248)
        x0=350
        for tick in range(0,101,5):
            x=x0+8*tick
            line(x,y-7,x,y+101,DIM if tick in path else PANEL,3)
            if tick in path:
                label(x,y-31,str(tick),Y if tick==50 else SOFT,30)
        moves=(at(k,1,p),at(k,2,p,.04,.52),at(k,2,p,.54,.91)) if not row else (
            at(k,4,p,.06,.36),at(k,4,p,.41,.86),at(k,5,p))
        visited=[50]
        distance=0
        head=(750,y)
        for i,(a,z,t) in enumerate(zip(path,path[1:],moves)):
            if not t:
                break
            xa=x0+8*a
            xb=x0+8*mix(a,z,t)
            distance+=abs(z-a)*t
            v=y+44*i
            if i:
                line(xa,v-44,xa,v,c,4)
            arrow([(xa,v),(xb,v)],1,c)
            dot(xa,v,6,c)
            head=xb,v
            if t==1:
                visited.append(z)
        dot(*head,13,c)
        dot(*head,6,DEEP)
        tile(1366,y+20,285,77,f"{round(distance)}  磁道",c,39)
        label(1366,y+94," → ".join(map(str,visited)),c,31,326)
    note(("两条路径从同一磁道出发，请求都已到达","第一段    90 - 50 = 40",
          "40 + 80 + 30 = 150","从 50 出发，三个候选分别相距 40、40、10",
          "到达 40 后，去 10 还需 30，去 90 需要 50","10 + 30 + 80 = 120，少走 30 个磁道，不能直接换算成延迟")[k])
    return "移动距离",BLUE


def platter(cx,cy,ms):
    # One revolution in 12 model milliseconds. At 9 ms the first sector's
    # leading edge passes the head, followed by the adjacent sector at 10 ms.
    dot(cx,cy,154,DIM)
    dot(cx,cy,149,DARK)
    for r in (46,69,92,115,138):
        b.d.ellipse((cx-r,cy-r,cx+r,cy+r),outline=DIM,width=3)
    angle=30*(ms-9)
    for j in range(12):
        a=angle-30*j
        b.d.arc((cx-114,cy-114,cx+114,cy+114),a-29,a-1,
                (G,LILAC)[j] if j<2 else PANEL,20)
        rad=a*pi/180
        line(cx+44*cos(rad),cy+44*sin(rad),cx+140*cos(rad),cy+140*sin(rad),DIM,2)
    dot(cx,cy,33,SOFT)
    dot(cx,cy,16,DARK)
    # Rotate a rigid arm around a fixed pivot, ending on the highlighted track.
    ax,ay=cx+238,cy+111
    theta=.235*(1-min(1,ms/6))
    x=ax-134*cos(theta)+111*sin(theta)
    y=ay-134*sin(theta)-111*cos(theta)
    line(ax,ay,x,y,DEEP,29)
    line(ax,ay,x,y,SOFT,16)
    dot(ax,ay,26,BLUE)
    dot(ax,ay,10,DEEP)
    dot(x,y,13,Y)
    dot(x,y,5,DEEP)


def latency(key,k,p):
    ms=6*at(k,1,p)+3*at(k,2,p)+at(k,3,p)+at(k,5,p)
    label(187,181,"首次读取",SOFT)
    for i in range(10):
        c=BLUE if i<6 else Y if i<9 else G
        if k==4 and i<9:
            c=RED
        x=320+116*i
        box(x,144,106,72,DARK,c,10)
        frac=max(0,min(ms-i,1))
        if frac:
            box(x+3,147,100*frac,66,c,None,6)
        label(x+53,180,"寻" if i<6 else "转" if i<9 else "读",DEEP if frac>.5 else WHITE,37)
    platter(285,406,ms)
    for j,(name,start,duration,c) in enumerate((("寻道",0,6,BLUE),("旋转等待",6,3,Y),
                                                ("数据传输",9,1,G),("相邻再读",10,1,LILAC))):
        y=286+76*j
        if j==3 and k<5:
            continue
        if k==4 and j<2:
            c=RED
        label(756,y,name,c,35)
        box(853,y-19,380,38,DARK,DIM,7)
        value=min(duration,max(0,ms-start))
        if value:
            box(853,y-19,value*63,38,c,None,7)
        label(1371,y,f"{value:.1f} 毫秒",c,36)
    note(("盘面绿色为第一段，紫色为相邻的下一段","磁头到达目标磁道，此时还没读到数据",
          "磁头不再移动，等待绿色扇区转到读写头下","首次读取    6 + 3 + 1 = 10 毫秒",
          "定位耗时占 90%，传输减半也只节省 0.5 毫秒","同一磁道上连续读取，省去再次定位",
          "共 11 毫秒，平均每段 5.5 毫秒","固态盘没有寻道和旋转等待，仍有设备处理与传输时间")[k])
    return "机械硬盘",BLUE


def page(x,y,name,value,c):
    box(x-132,y-35,264,70,PANEL if c!=DIM else DARK,c,10)
    label(x-78,y,name,SOFT,30)
    line(x-31,y-24,x-31,y+24,DIM,2)
    label(x+48,y,value,c,33,150)


def flash(key,k,p):
    # L7 is remapped only after P9 is programmed. Keep the other live page
    # visible until its own data and mapping have been moved as well.
    programmed=at(k,2,p)
    switched=at(k,3,p)==1
    moved=at(k,5,p,.06,.48)
    remapped=at(k,5,p,.50,.63)==1
    erased=at(k,5,p,.68,.96)==1
    label(222,162,"控制器" if k==5 else "主机请求",SOFT)
    label(609,162,"逻辑地址映射",SOFT)
    label(1027,162,"旧擦除块",SOFT)
    label(1394,162,"其他可用位置",SOFT)
    tile(222,310,295,99,"后台回收" if k==5 else "读 L7" if k==4 else "写 L7",Y,43)
    if k!=5:
        arrow([(375,310),(449,310)],1,Y)
    tile(609,310,291,99,"L7 → P9" if switched else "L7 → P2" if k else "查询 L7",G if switched else BLUE,40)
    tile(609,442,291,80,"L8 → P10" if remapped else "L8 → P3",LILAC,35)
    box(874,203,306,353,DARK,RED if k==5 and not erased else DIM,15)
    for i in range(4):
        value,c="失效",DIM
        if erased:
            value,c="可写",G
        elif i==2 and not switched:
            value,c="旧数据",BLUE
        elif i==3 and not remapped:
            value,c="其他页",LILAC
        page(1027,251+i*86,f"P{i}",value,c)
    page(1394,251,"P9","新数据" if programmed==1 else "空闲",G if programmed==1 else DIM)
    page(1394,509,"P10","其他页" if moved==1 else "空闲",LILAC if moved==1 else DIM)
    if k==2:
        arrow([(609,250),(609,196),(1215,196),(1215,251),(1251,251)],programmed,G)
    if switched and k!=5:
        arrow([(762,310),(818,310),(818,192),(1212,192),(1212,251),(1250,251)],1,G,p if k==4 else 0)
    elif k and not switched:
        arrow([(762,310),(826,310),(826,423),(884,423)],1,BLUE)
    if moved and not erased:
        arrow([(1163,509),(1254,509)],moved,LILAC)
    if k==5 and .68<p<.96:
        line(880,mix(210,545,at(k,5,p,.68,.96)),1174,mix(210,545,at(k,5,p,.68,.96)),Y,7)
    note(("L 表示逻辑块，P 表示物理页，本例一次更新一整页","主机只认识 L7，控制器找到物理页 P2",
          "先写好 P9，这时 L7 仍指向旧页 P2","确认写入，再把 L7 的映射从 P2 切换到 P9",
          "失效页仍占用空间，P3 上还有另一份有效数据","搬走 P3 的内容并更新 L8 的映射，才能擦除整个旧块")[k])
    return "异地更新",G


def collect(key,k,p):
    copied=at(k,4,p)==1
    mapped=at(k,5,p)==1
    erased=at(k,7,p,.10,.56)==1
    asking=k==4 and copied
    label(309,163,"旧擦除块",SOFT)
    label(800,163,"控制器映射",SOFT)
    label(1291,163,"块外的两个位置",SOFT)
    box(113,203,392,349,DARK,G if erased else RED if k in (2,6) else DIM,17)
    for j in range(4):
        if k==0:
            state,c="待查",SOFT
        elif erased:
            state,c="空闲",G
        elif j==1 and not mapped:
            state,c="有效",BLUE
        else:
            state,c="失效",DIM
        page(309,250+85*j,f"P{j}",state,c)
    if k==6:
        y=mix(212,542,span(p))
        line(123,y,495,y,Y,7)
        label(800,486,"擦除中，尚不可写",Y,36)
    tile(800,246,409,80,"查找有效页" if not k else "L7  →  P9" if mapped else "L7  →  P1",G if mapped else BLUE,38)
    page(1291,335,"P9","新副本" if copied else "已选定" if k>=3 else "空闲",G if copied else Y if k>=3 else SOFT)
    page(1291,423,"P10","空闲",SOFT)
    if k>=1 and not mapped:
        arrow([(588,246),(551,246),(551,312),(449,312)],1,BLUE)
    if mapped:
        arrow([(1012,246),(1091,246),(1091,335),(1151,335)],1,G)
    if k==2:
        tile(800,415,410,90,"整块擦除会丢数据",RED)
    if k==4:
        t=span(p)
        arrow([(451,355),(1150,355)],t,G)
        if 0<t<1:
            badge(mix(460,1141,t),355,"7",G)
    if k>=3 and k!=6:
        total=2-int(copied)+4*int(erased)
        tile(800,466,424,88,"空闲页还剩几页？" if asking else f"空闲总数    {total} 页",Y if asking else G)
    note(("旧块占用四页，另有两个空闲位置","映射只指向 P1，其他三页已失效","失效页仍需擦除，不能直接当成空闲页",
          "选定 P9，复制时才消耗一个空闲页","数据已复制，原来的映射何时可以切换？" if copied else "把 P1 中的有效数据复制到 P9",
          "确认 P9 写入成功，再切换映射，P1 随之失效","此时旧块已无有效数据，可以发出擦除命令",
          "擦除完成后，旧块一次释放 4 页","2 - 1 + 4 = 5，和最初的 2 页相比多了多少？",
          "净增 3 页，若改为搬走 3 页且空间充足，净增只有 1 页")[k])
    return "空间回收",G


def parity(key,k,p):
    # Use the same XOR operation in both directions. Reveal one column at a time.
    a,bits=0b1011,0b0110
    parity_bits=a^bits
    recover=k>=4
    count=4*at(k,5,p) if recover else 2*(at(k,1,p)+at(k,2,p))
    operand=parity_bits if recover else a
    rows=(("校验" if recover else "数据甲",operand,LILAC if recover else BLUE),
          ("数据乙",bits,Y),
          ("恢复甲" if recover else "校验",operand^bits,G))
    for i,(name,word,c) in enumerate(rows):
        y=(210,332,493)[i]
        label(178,y,name,c,39)
        for j,ch in enumerate(f"{word:04b}"):
            x=395+161*j
            reveal=i!=2 or j+1<=count
            tile(x,y,126,91,ch if reveal else "?",c if reveal else DIM,49)
            if i==0:
                label(x,139,f"位 {3-j}",SOFT,27)
    line(86,410,984,410,SOFT,4)
    label(294,332,"异或",SOFT,28)
    if k in (1,2,5):
        col=min(3,int(count))
        if k==1 and count==2:
            col=1
        b.d.rounded_rectangle((316+161*col,155,474+161*col,552),15,outline=WHITE,width=3)
    for i,(name,word,c) in enumerate((("甲",a,BLUE),("乙",bits,Y),("校验",parity_bits,LILAC))):
        y=225+122*i
        if i==0 and recover:
            text,c="失效",RED
        elif i==2 and k<3:
            text,c="待写入",DIM
        else:
            text=f"{word:04b}"
        tile(1284,y,426,87,f"{name}盘    {text}",c,39)
    label(1284,146,"条带中的三块盘",SOFT,35)
    note(("每列独立运算，位与位之间没有进位","高两位不同，分别得到 1 和 1",
          "低两位分别计算    1 异或 1 得 0，1 异或 0 得 1","把 1101 写入第三块盘，随后模拟甲盘失效",
          "只留下校验块和乙，用相同的逐位运算恢复甲","1101 异或 0110，逐列还原","已算出甲的内容，故障盘仍需更换并重建",
          "若两份数据都丢失，0000 与 1101 也是一组可能的原数据")[k])
    return "异或恢复" if recover else "逐位校验",G


def drive(x,name,value,c,amount=1):
    # Drive tray, indicator and a block-by-block rebuild gauge.
    box(x-184,209,368,287,PANEL,c,27)
    for dx in (-157,157):
        for y in (234,472):
            dot(x+dx,y,6,DIM)
    dot(x-112,261,12,c)
    label(x+15,261,name,c,37)
    tile(x,352,288,84,value,c,39)
    for i in range(8):
        box(x-137+35*i,425,29,25,c if i+1<=amount*8 else DARK,None,4)


def mirror(key,k,p):
    w1=at(k,1,p)
    w2=at(k,2,p)
    rebuild=.93*at(k,8,p)+.07*at(k,9,p,.02,.25)
    current=k==9 and p>=.25
    failed=4<=k<7
    label(800,159,"同一个逻辑块",SOFT)
    if failed:
        drive(269,"磁盘甲","不可用",RED,0)
    elif k>=7:
        drive(269,"新盘甲","42" if current else "正在重建" if k>=8 else "空盘",
              G if current else Y,rebuild)
    else:
        drive(269,"磁盘甲","42" if w1==1 else "旧值",G if w1==1 else BLUE)
    drive(1331,"磁盘乙","42" if w2==1 else "旧值",G if w2==1 else BLUE)
    label(800,249,"镜像控制器",SOFT,34)
    value=("逻辑磁盘","写 42","写 42","写入成功" if p>=.8 else "等待确认","发起读取",
           "读乙盘","返回 42" if p>=.8 else "等待读取","准备重建","乙复制到甲","重建完成" if current else "确认完成")[k]
    tile(800,352,320,97,value,Y if k in (4,7,8) else BLUE,40)
    if k in (1,2):
        arrow([(630,352),(462,352)],w1,G)
        arrow([(970,352),(1139,352)],w2,G)
    if k==3:
        for x,z in ((460,630),(1140,970)):
            arrow([(x,352),(z,352)],span(p,.12,.73),G)
    if k in (5,6):
        arrow([(970,315),(1139,315)],at(k,5,p),Y)
        arrow([(1139,394),(970,394)],at(k,6,p),G)
    if k==8:
        for x,z in ((1140,970),(630,460)):
            arrow([(x,352),(z,352)],1,G,p)
    if k in (6,7,8) or (k==9 and not current):
        label(800,462,"冗余尚未恢复",RED,34)
    note(("两块盘保存同一份内容","新数据先送到甲盘","这里分开画，实际写入可以并行","本例要求两份写入都确认成功",
          "甲盘失效后，刚才写入的数据还在吗？","控制器把读请求交给仍然健康的乙盘",
          "数据可以继续读取，此时只剩一份健康副本","插入替换盘后，还需要把数据复制回来",
          "重建期间，如果唯一的完整副本损坏，可能丢失数据","误删也会同步，要恢复旧版本还需要历史副本")[k])
    return "镜像重建" if k>=7 else "磁盘镜像",BLUE


def location(offset):
    unit,inside=divmod(offset,4)
    return unit%2,4*(unit//2)+inside


def stripe(key,k,p):
    # Each tile is one kilobyte of the request. Numbers inside
    # the tiles always refer to logical offsets, even in the physical lanes.
    amounts=[at(k,1,p),at(k,2,p),at(k,3,p,.03,.44),at(k,3,p,.49,.91)]
    colors=(BLUE,LILAC,G,Y)
    label(180,163,"逻辑偏移",SOFT,35)
    label(180,224,"单位为千字节",SOFT,30)
    for u in range(4):
        x=323+u*305
        label(x+137,155,f"单元 {u}",colors[u],33)
    for device,x in enumerate((311,971)):
        label(882 if device else 180,360,("甲盘","乙盘")[device],BLUE if device==0 else LILAC,39)
        for slot in range(8):
            sx=x+slot*68+10*(slot//4)
            label(sx,302,str(slot),SOFT,29)
            box(sx-30,329,60,65,DARK,DIM,9)
    label(180,302,"盘内偏移",SOFT,30)
    for i in range(16):
        u=i//4
        c=colors[u]
        x=351+305*u+72*(i%4)
        device,slot=location(i)
        sx=311+device*660+slot*68+10*(slot//4)
        t=amounts[u]
        selected=k>=4 and 6<=i<12
        tile(x,221,65,66,str(i),c if k<4 or selected else DIM,35)
        if selected:
            line(x-29,264,x+29,264,Y,6)
        if t:
            hot=(k>=5 and 6<=i<8) or (k>=7 and 8<=i<12)
            tile(mix(x,sx,t),mix(221,362,t),60,65,str(i),c if hot or k<4 else DIM,34)
            if hot:
                line(sx-26,406,sx+26,406,Y,5)
    if k<4:
        label(800,500,("按每份 4 千字节切分","单元 0 落在甲盘，盘内偏移 0",
                       "单元 1 落在乙盘，盘内偏移也从 0 开始","偶数单元归甲，奇数单元归乙")[k],WHITE,38,1230)
    else:
        label(221,507,"应用缓冲区",SOFT,36)
        for i in range(6):
            logical=i+6
            dev,slot=location(logical)
            sx=311+dev*660+slot*68+10*(slot//4)
            target=462+i*95
            t=at(k,6 if i<2 else 8,p,.06+.06*i,.58+.06*i)
            box(target-39,469,78,76,DARK,DIM,10)
            if t:
                tile(mix(sx,target,t),mix(362,507,t),75,73,str(logical),colors[logical//4],37)
        received=2*int(at(k,6,p,.12,.64)==1)+4*int(at(k,8,p,.36,.88)==1)
        label(1271,507,f"已收到   {received} / 6",G if received==6 else Y,38)
    note(("格中的数字始终表示逻辑偏移，观察它在两块盘上的位置",
          "四格一起放入甲盘，保留单元内的顺序","两块盘可以拥有相同的盘内偏移",
          "下一轮从两块盘各自的偏移 4 开始",
          "读区间 [6, 12)，6 ÷ 4 商 1 余 2，起点在哪块盘？",
          "乙盘偏移 2 对应逻辑偏移 6，单元 1 还剩两格",
          "先取乙盘区间 [2, 4)，还差 4 千字节",
          "再取甲盘区间 [4, 8)，正好是一整份",
          "两次读取按逻辑顺序拼接，缓冲区得到 6 到 11",
          "若乙盘失效，逻辑偏移 6 和 7 的内容无法由甲盘推回")[k])
    return "条带定位",Y


SCENES = {"11a":seek, "11b":flash, "11c":mirror, "11d":parity, "11e":latency,
          "11f":collect, "11g":stripe}
