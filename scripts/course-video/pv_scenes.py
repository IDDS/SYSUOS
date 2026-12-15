"""Staged movements in the ten-step semaphore lessons. k is the zero-based cue."""
from math import cos, sin, pi
import board as b
from board import box, line, dot, arrow, ease, WHITE, Y, G, BLUE, RED, DIM, SOFT, DEEP
from focus import label, tile, PANEL, DARK

LILAC = "#d3b1ff"
PEACH = "#ffad80"


def span(p, start=.10, end=.77):
    return ease((p-start)/(end-start))


def mix(a, z, f):
    return a+(z-a)*f


def badge(x,y,s,color,r=32):
    dot(x,y,r+2,DEEP)
    dot(x,y,r,color)
    label(x,y,s,DEEP,round(r*1.2),2*r-4)


def cells(item,i):
    return [s.lstrip("+!") for s in item["cells"][i]]


def car(x,y,name,c,d,travel):
    # Side view. Cabin, lights and wheel rotation keep the direction visible.
    def pt(a,v):
        return x+d*a,y+v
    b.d.polygon([pt(-54,-14),pt(-33,-46),pt(16,-46),pt(47,-14)],fill=c)
    b.d.polygon([pt(-44,-16),pt(-29,-39),pt(-15,-39),pt(-15,-16)],fill=DARK)
    b.d.polygon([pt(3,-39),pt(14,-39),pt(36,-16),pt(3,-16)],fill=DARK)
    box(x-73,y-17,146,53,c,None,13)
    line(*pt(-66,-6),*pt(-66,5),RED,6)
    line(*pt(65,-6),*pt(65,6),WHITE,7)
    label(x,y+8,name,DEEP,39)
    for dx in (-45,45):
        dot(x+dx,y+33,18,DEEP)
        dot(x+dx,y+33,11,SOFT)
        a=travel/18
        line(x+dx-8*cos(a),y+33-8*sin(a),x+dx+8*cos(a),y+33+8*sin(a),DARK,4)


def bridge(k,i,p,item):
    # A separate holding lane at the right bank lets outgoing cars pass the queue.
    box(425,187,750,240,"#0e4156",None,15)
    for y in (213,404):
        for x in range(466,1156,90):
            b.d.line([(x+j,y+4*sin(j*.12-2*pi*p)) for j in range(56)],fill="#45839a",width=3)
    for x in (459,1141):
        box(x-12,205,24,186,"#85a7b1",None,6)
    for x in range(459,1141,31):
        y=210+40*sin((x-459)*pi/682)
        line(x,y,x,254,SOFT,2)
        line(x,y,x+31,210+40*sin((x+31-459)*pi/682),SOFT,4)
    for x,d in ((420,-1),(1180,1)):
        for lane in (-1,1):
            b.d.line([(x,303),(x+d*105,303),(x+d*208,303+lane*68),(x+d*342,303+lane*68)],
                     fill="#29434f",width=103)
    box(405,249,790,111,"#213b48",SOFT,8,4)
    for x in range(424,1166,53):
        line(x,336,x+26,336,DIM,3)

    # Positions are successive rest points. Retired cars leave along the upper lane.
    for name,c,d,xs in [
        ("甲",BLUE,1,[202,777,958,958,958,1464,None,None,None,None]),
        ("乙",G,1,[None,None,620,620,620,755,940,1464,None,None]),
        ("丙",Y,-1,[None,None,None,1398,1398,1398,1398,1398,821,150])
    ]:
        if xs[k] is None:
            continue
        a=xs[k-1] if k and xs[k-1] is not None else (154 if d==1 else 1460)
        x=mix(a,xs[k],span(p,.10,.66 if k==7 else .77))
        y=303+68*(span((800-x)*d,460,595)-span((x-800)*d,460,595))
        car(x,y,name,c,d,x-a)
    direction=["桥许可 B 可用","东行占用","东行占用","东行占用","东行占用","东行占用",
               "东行占用","丙获 B，尚未上桥","西行占用","桥许可 B 可用"][i]
    label(800,150,direction,Y if i in (7,8) else G,39,660)
    label(247,150,"东行  →",BLUE,37)
    if 4<=i<=7 and k!=8:
        tile(1339,150,400,59,"西行等 B · 持西行锁" if i!=7 else "西行 · 已就绪",RED if i!=7 else G,32)
    else:
        label(1350,150,"←  西行",Y,37)
    if k==7 and p>.66:
        arrow([(985,388),(1260,388)],span(p,.66,.77),Y)
    msg=["同向可以同行，反向不能迎面相遇","甲先 P(B)，取得方向许可","乙跟随甲，不再申请第二份 B",
         "丙在西行入口登记","丙只持西行计数锁，东行可以办理离桥","甲已离桥，乙仍在桥上。现在能否换向？",
         "乙仍在通行，保持东行方向","乙离桥后 V(B)，许可直接交给丙","丙恢复运行，释放西行计数锁后上桥",
         "安全通行与公平排队是两个问题"][k]
    label(800,463,msg,WHITE,36,1400)
    return "方向许可",Y


def table(k,i,p,item):
    names="甲乙丙丁戊"
    colors=[BLUE,G,LILAC,Y,PEACH]
    cx,cy=415,305
    def polar(j,r=1):
        a=-pi/2-j*2*pi/5
        return cx+255*r*cos(a),cy+148*r*sin(a)
    b.d.ellipse((cx-257,cy-150,cx+257,cy+150),fill="#113b43",outline=DIM,width=4)
    prev=cells(item,max(0,k-1))[-1]
    now=cells(item,k)[-1]
    for j,name in enumerate(names):
        # Facing the centre, diner j takes stick j on the left, then j+1.
        x,y=polar(j)
        outside=(k==3 or (k>=4 and (j==4 and i<8 or j==3 and i>=8)))
        badge(x,y,name,DIM if outside else colors[j],34)
        if k==2:
            a,z=polar(j),polar(j+1)
            f=span(p,.04+j*.115,.30+j*.115)
            arrow([(mix(a[0],z[0],s),mix(a[1],z[1],s)) for s in (.21,.79)],f,RED)
        delay=(j*.092 if k in (1,5) else .27 if k==7 and j==3 else 0)
        f=span(p,.10+delay,.37+delay if k in (1,5,7) else .76)
        def owner_pos(owners):
            current=owners[j]
            return j-.5 if current=="空" else j-.23 if current==name else j-.77
        index=mix(owner_pos(prev),owner_pos(now),f)
        owner=now[j] if f>=.5 else prev[j]
        c=WHITE if owner=="空" else colors[names.index(owner)]
        line(*polar(index,.32),*polar(index,.78),c,9)
        badge(*polar(index,.60),str(j+1),c,25)
    if k==2 and p>.75:
        label(cx,cy,"死锁",RED,30,123)
    label(1126,156,["五人入座","每人取一根","各自等待下一位","重新摆好五根筷子","先取入场许可",
                    "谁能拿到第 5 根？","丁取得 4 和 5","先放 5，再放 4","丁退场，戊获准入场","打断循环等待"][k],WHITE,40,748)
    if k<3:
        label(1126,242,"入场人数不限",SOFT,34)
        label(1126,323,["左筷与自己的编号相同","每人手中只有左筷","甲 → 乙 → 丙 → 丁 → 戊 → 甲"][k],
              RED if k==2 else Y,38,754)
        label(1126,420,["右筷取下一号，戊的右筷是 1","右筷都在邻座手中","箭头指向自己正在等待的人"][k],SOFT,34,756)
    else:
        for j in range(4):
            filled=span(p,.06+j*.14,.28+j*.14) if k==4 else int(k>4)
            occupant=names[j] if j!=3 or i<8 else "戊"
            tile(917+j*140,246,125,73,occupant if filled>=.5 else "空",
                 colors[names.index(occupant)] if filled>=.5 else DIM,37)
        label(1126,324,["入场许可 R = 4","戊在门外等入场许可","白色的筷子还没有主人",
                    "戊还在等，丁可以进餐","丁还没有归还入场许可","丙先拿到 4，戊尚未取筷","丙持有 3 和 4"][k-3],Y,35,750)
        label(1126,422,["先 P(R)，才可取筷","四人入场后 R = 0","每个人只能取自己两侧的筷子",
                      "第 5 根从空闲变为归丁","两根都放好，才可 V(R)","空闲入场许可仍为 0","公平性还取决于调度与排队规则"][k-3],SOFT,34,760)
    return ("等待环",RED) if k==2 else ("入场限制",Y) if k>=3 else ("筷子归属",BLUE)


def token(a,z,y,p,c=Y,word="许可"):
    if 0<p<1:
        tile(mix(a,z,p),y,102,58,word,c,33)


def caption(s,c=WHITE):
    label(800,461,s,c,36,1450)


def join(k,i,p,item):
    # Left column holds independent results. Yellow tokens represent completion, never data.
    label(286,155,"工作线程 · 独立结果",SOFT,36)
    label(805,155,"信号量 D",SOFT,36)
    label(1312,155,"主线程 · 三次申请",SOFT,36)
    for j,(name,c,value,write,take) in enumerate(zip("甲乙丙",(BLUE,G,LILAC),("2","3","5"),(1,5,7),(3,5,7))):
        y=228+81*j
        badge(123,y,name,c,29)
        f=span(p,.09,.35) if k==write else float(k>write)
        box(196,y-28,249,57,DARK,DIM,10)
        if f>0:
            box(197,y-27,246*f,54,c,None,9)
        if f==1:
            label(320,y,"已写入",DEEP,32)
        else:
            label(320,y,"计算中",WHITE if f<.5 else DEEP,32)
        tile(530,y,102,65,value if f==1 else "—",c if f==1 else DIM,41)
        wait=k==take-1 and j>0 and p>.22 or k==take and j>0 and p<.77
        state="已获许可" if i>=take else "等待" if wait else "尚未申请"
        tile(1310,y,376,67,f"第 {j+1} 次    "+state,G if i>=take else RED if wait else DIM,33)
        if k==write and j>0:
            token(610,739,y,span(p,.35,.53))
            token(884,1084,y,span(p,.53,.77))
    box(736,201,144,222,PANEL,BLUE,21)
    saved= i==2 and not (k==3 and p>.15)
    if saved:
        badge(808,245,"1",Y)
    else:
        label(808,245,"0",SOFT,48)
    label(808,354,"可用",SOFT,33)
    if k==2:
        token(613,735,230,span(p))
    if k==3:
        token(894,1070,230,span(p,.15,.77))
    if k==8:
        s="2" if p<.16 else "2 + 3" if p<.32 else "2 + 3 + 5" if p<.55 else "2 + 3 + 5 = 10"
        caption(s,G)
    else:
        caption(["三个工作线程各写一格，再各发一次信号","写好结果 2，还没有通知主线程",
                 "甲执行 V(D)，无人等待，许可暂存","主线程执行 P(D)，取走暂存的许可",
                 "第 2 次 P(D) 已阻塞，等到乙发信号就能相加吗？","乙先写 3，再 V(D) 交付给等待者",
                 "第 3 次 P(D) 等待丙","丙先写 5，再 V(D) 唤醒主线程","",
                 "每人恰好通知一次，三份许可才能对应三份结果"][k],Y if k in (2,5,7) else WHITE)
    return ("传递许可",Y) if k in (2,3,5,7) else ("结果汇合",G)


def queue(k,i,p,item):
    # The collision contains two distinct writes to the same slot, with a hold between them.
    unlocked=k<5
    label(234,157,"生产者甲",BLUE,38)
    label(1366,157,"生产者乙",LILAC,38)
    tile(800,157,487,63,"未保护写指针" if unlocked else "互斥许可 M 保护写指针",
         RED if unlocked else G,34)
    for j,(x,c) in enumerate(((235,BLUE),(1365,LILAC))):
        state=item["steps"][i][3][2*j]
        if k==5:
            state="重新预留"
        if k==3 and p>=(.29 if j==0 else .66):
            state="读到 0"
        if k==4 and p>=(.32 if j==0 else .72):
            state="已写槽 0"
        if k==6 and p>.16:
            state="持有 M" if j==0 else "等 M"
        if k==7 and p>.43:
            state=("V(M)再V(F)" if j==0 else "持有 M，读到 1")
        tile(x,253,334,76,state,c,36)
        if k in (2,3,4):
            local=k==4 or k==3 and p>=(.29 if j==0 else .66)
            label(x,365,"本地槽号  0" if local else "槽号  ？",Y,34)
        else:
            label(x,365,["等待预留","已预留" if j==0 else "等待预留","","","",
                 "等待竞争 M","进入临界区" if not j else "未读指针","已发布" if not j else "进入临界区",
                 "已发布" if not j else "写入并推进","已发布"][k],SOFT,31)
    left,right=cells(item,i)[-1]
    marker=int(cells(item,i)[3])
    if k==4:
        left="乙" if p>=.72 else "甲" if p>=.32 else "空"
    if k==5:
        left,right,marker="空","空",0
    if k==6 and p>=.49:
        left="甲"
    if k==8 and p>=.49:
        right="乙"
    for j,value in enumerate((left,right)):
        x=680+240*j
        label(x,238,f"槽 {j}",SOFT,34)
        tile(x,319,212,96,value,{"甲":BLUE,"乙":LILAC,"空":DIM}[value],47)
    if k in (4,6,8):
        before=0 if k!=8 else 1
        marker=mix(before,1-before,span(p,.57 if k!=4 else .72,.77))
    x=680+240*marker
    b.d.polygon([(x-13,396),(x+13,396),(x,374)],fill=Y)
    label(x,416,"写指针",Y,30,200)
    if k==3:
        for x,a,z in [(416,.06,.29),(1184,.40,.66)]:
            # Each producer snapshots the shared index before either write.
            if a<p<z:
                tile(mix(680,x,span(p,a,z)),371,76,55,"0",Y,36)
    for step,origin,target,a,z,name,c in [(4,435,680,.06,.32,"甲",BLUE),(4,1165,680,.46,.72,"乙",LILAC),
                                         (6,435,680,.21,.49,"甲",BLUE),(8,1165,920,.13,.49,"乙",LILAC)]:
        if k==step and a<p<z:
            badge(mix(origin,target,span(p,a,z)),319,name,c,35)
    caption(["容量 2    ·    写指针从 0 开始","甲 P(E) 成功，尚未选槽","两人各拿一份许可，能确定各自的槽号吗？",
        "两次读取之间，写指针没有更新","乙覆盖甲，槽 1 却还空着" if p>=.72 else "按各自保存的旧值写入",
        "回到空队列，两人重新预留，M 初值为 1","甲持 M 完成选槽、写入、推进",
        "甲先 V(M) 再 V(F)，乙取得 M","乙写槽 1，指针从 1 回到 0","两个成品分别占据两个槽"][k],
        RED if k==4 else WHITE)
    return ("覆盖",RED) if k==4 else ("临界区",G) if k>=5 else ("共享指针",Y)


def document(x,y,writing=False,f=0):
    # Folded page, read lines and a pencil following the new line.
    b.d.polygon([(x-106,y-94),(x+61,y-94),(x+106,y-49),(x+106,y+94),
                 (x-106,y+94)],fill="#e7f1eb")
    b.d.polygon([(x+60,y-94),(x+60,y-49),(x+106,y-49)],fill="#85adc1")
    line(x-77,y-58,x+26,y-58,"#1e516a",10)
    for j in range(3):
        line(x-76,y-24+j*26,x+75-24*(j%2),y-24+j*26,"#658797",6)
    if f==1 and not writing:
        line(x-76,y+61,x+63,y+61,"#158469",8)
    if writing:
        tip=x-76+139*f
        line(x-76,y+61,tip,y+61,"#158469",8)
        line(tip+8,y+52,tip+77,y-17,DEEP,24)
        line(tip+8,y+52,tip+77,y-17,Y,17)
        b.d.polygon([(tip-2,y+63),(tip+1,y+45),(tip+16,y+59)],fill=DEEP)


def readers(k,i,p,item):
    label(263,155,"登记处  ·  计数锁 M",SOFT,36)
    label(800,155,"文档许可 W",SOFT,36)
    label(1337,155,"写者丙",SOFT,36)
    # Registration and use of the document are deliberately separate operations.
    changing=k in (1,3,6,7)
    if changing:
        locked=.08<p<.77 or k in (1,7) and p>=.77
        count=int(cells(item,k if p>=.42 else max(0,k-1))[0])
    else:
        count=int(cells(item,i)[0])
        locked=cells(item,i)[1]=="0" and not (k==2 and p>.47)
    tile(263,237,361,76,"登记人数    "+str(count),BLUE,38)
    operator="甲" if k in (1,2,6) else "乙"
    tile(263,339,361,74,operator+" 持有 M" if locked else "M 可用",Y if locked else G,35)
    document(800,289,k==9,span(p,.10,.81) if k==9 else 0)
    for name,c,y,start,end in [("甲",BLUE,248,2,6),("乙",G,345,3,7)]:
        if not start<=k<=end:
            continue
        # Move in only after registering. A departing reader first leaves the page.
        if k==start:
            f=span(p,.48,.77)
        elif k==end:
            f=1-span(p,.06,.38)
        else:
            f=1
        if f>0:
            x=497+88*f
            badge(x,y,name,c,32)
            if f==1:
                line(x+38,y,679,y,c,4)
                dot(679,y,6,c)
    group=["W 空闲","W 空闲","读者组使用 W","读者组使用 W","读者组使用 W",
           "读者组使用 W","读者组使用 W","乙尚未释放 W","W 已交给丙","丙持 W 写入"][i]
    if k==2 and p>.33:
        group="读者组使用 W"
    if k==8 and p>=.12:
        group="正在交付 W" if p<.62 else "W 已交给丙"
    if k==9:
        group="丙持 W 写入"
    label(800,414,group,Y if i>=7 else SOFT,32,472)
    writer=["尚未到达"]*4+["等待 W"]*4+["已就绪","正在写入"]
    status=writer[i]
    if k==4 and p>.2:
        status="申请 W" if p<.77 else "等待 W"
    if k==8 and p>=.62:
        status="已就绪"
    if k==9:
        status="正在写入"
    tile(1337,292,338,91,status,RED if status=="等待 W" else G if k>=8 else DIM,38)
    if k==4:
        arrow([(1154,293),(932,293)],span(p,.24,.66),RED)
    if k==8:
        arrow([(938,293),(1154,293)],span(p,.12,.55),Y)
        token(964,1113,293,span(p,.12,.62),Y,"W")
    if k==9:
        arrow([(1154,248),(978,248)],span(p,.07,.27),G)
    caption(["M 保护人数，W 控制对文档的访问","甲先登记：人数 0 → 1，尚未取得 W",
             "甲取得 W 后放开 M，开始阅读","乙登记：人数 1 → 2，与甲共读",
             "丙申请 W，读者组还在使用文档","甲准备离开。此时该把 W 交给丙吗？",
             "人数 2 → 1，乙继续阅读","人数 1 → 0，乙仍持有计数锁",
             "乙先 V(W) 再 V(M)，丙获得许可但尚未写入","丙获得处理器，开始独占写入"][k])
    return ("登记人数",BLUE) if changing else ("文档许可",Y)


def turnstile(k,i,p,item):
    label(249,150,"新读者乙",G,36)
    label(800,150,"文档区",SOFT,36)
    label(1346,150,"写者丙",Y,36)
    # An entry-only gate is attached to the inbound lane. The exit is shown on replay.
    box(76,213,932,104,DARK,DIM,46)
    box(1036,212,489,105,DARK,DIM,46)
    for x in range(122,630,65):
        line(x,265,x+30,265,DIM,4)
    document(806,286,k==7,span(p,.10,.75) if k==7 else float(k>7))
    if k<3:
        label(266,372,"读者优先 · 无入口闸门",SOFT,32,451)
    else:
        angle=pi/2*(1-span(p,.10,.45)) if k==4 else pi/2*span(p,.45,.77) if k==8 else 0 if 5<=k<=7 else pi/2
        c=RED if angle<pi/4 else G
        # Horizontal bar above the lane when open, vertical across the lane when shut.
        line(413,214,413+104*sin(angle),214+104*cos(angle),c,13)
        dot(413,214,15,SOFT)
        dot(413,214,8,DARK)
        label(257,371,"丙持有 G" if c==RED else "G 已交给乙" if k==8 else "入口开放",c,34)
    if k==1:
        badge(mix(178,635,span(p)),265,"乙",G)
    elif k==2:
        badge(635,265,"乙",G)
    elif k in (5,6,7,8,9):
        x=mix(108,306,span(p)) if k==5 else mix(306,635,span(p)) if k==9 else 306
        badge(x,265,"乙",G)
    if k in (0,1,2,3,4,5,6):
        if k in (2,6):
            f=span(p,.12,.55)
            if k==6:
                arrow([(636,357),(636,400),(458,400)],span(p,.09,.46),BLUE)
                badge(mix(636,461,f),365+36*span(p,.06,.20),"甲",BLUE)
            elif f<1:
                badge(636,365+39*f,"甲",BLUE)
        else:
            badge(636,365,"甲",BLUE)
    if k in (0,1,2,4,5,6,7):
        badge(1102,265,"丙",Y)
    writer=["等 W","等 W","等 W","准备进入","等 W","等 W","获得 W","独占写入","完成写入","已退出"]
    state=writer[k if k in (3,7,8,9) else i]
    label(1325,265,state,RED if state=="等 W" else WHITE,35,264)
    if k==6:
        path_start=span(p,.53,.77)
        arrow([(925,261),(1047,261)],path_start,Y)
    if k==8:
        label(1312,369,"先 V(W)  再 V(G)",Y,33,432)
    caption(["甲正在读，丙已经等在文档外","乙直接加入，丙仍在等 W",
             "甲走了，乙还在读，读者人数没有归零","重放同一初态，加入入口许可 G",
             "丙先 P(G)，再等 W","乙停在入口。门关着，甲能离开吗？",
             "甲退出时不用 G，最后一位读者释放 W","丙写入期间仍持 G，乙继续等",
             "丙先释放文档，再将入口许可交给乙","乙通过入口后按首位读者的规则取得 W"][k])
    return ("入口闸门",Y) if k>=3 else ("读者优先",BLUE)


LABS={"05h":join, "07j":queue, "07k":readers, "07l":turnstile, "07n":bridge, "08h":table}
