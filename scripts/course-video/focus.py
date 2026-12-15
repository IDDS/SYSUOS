"""Boot and semaphore labs. Coordinates use the same 1600 × 900 board as details."""
from math import sin, pi
import board as b
from board import box, line, dot, arrow, ease, text, WHITE, DIM, DEEP, BLUE, SOFT, Y, G, RED, SANS

PANEL = "#133144"
DARK = "#0b2230"
X = (262, 800, 1338)


def label(x, y, value, color=WHITE, size=37, width=400):
    from details import fit
    text(x, y, value, fit(value, width, size), color, SANS)


def tile(x, y, w, h, value, color=DIM, size=36):
    fill = {Y:"#453821", G:"#10473f", RED:"#512a35", BLUE:PANEL}.get(color, DARK)
    box(x-w/2, y-h/2, w, h, fill, color, 13)
    label(x, y, value, WHITE if color==DIM else color, size, w-22)


def path(x, y, z, v, t, color, name=""):
    arrow([(x,y),(z,v)], min(1,t*2.4), color)
    if 0 < t < 1:
        dot(x+(z-x)*t, y+(v-y)*t, 13, color)
        dot(x+(z-x)*t, y+(v-y)*t, 6, WHITE)
    if name:
        label((x+z)/2, (y+v)/2-39, name, color, 31, abs(z-x)+20)


def heading(*names):
    for x,name in zip(X,names):
        label(x,158,name,SOFT,36)


def chip(x,y,name):
    for step in range(-60,61,30):
        for sign in (-1,1):
            line(x+step,y+sign*71,x+step,y+sign*86,BLUE,8)
            line(x+sign*112,y+step,x+sign*128,y+step,BLUE,8)
    box(x-115,y-74,230,148,PANEL,BLUE,17)
    box(x-98,y-56,196,112,DEEP,DIM,10)
    label(x,y,name,Y,41,185)


def bios(k,i,t,p,item):
    heading("启动硬盘","内存","处理器正在执行")
    rows = ["首扇区 · 512 B","后续引导代码","内核映像"]
    for j,(name,step) in enumerate(zip(rows,[3,5,7])):
        y=237+j*78
        tile(262,y,382,66,name,G if k==step else BLUE if k in (2,6) and step==k+1 else DIM)
        tile(800,y,352,66,name if i>=step else "未初始化" if i==0 else "空闲",
             G if i>=step else DIM)
        if k==step:
            path(456,y,616,y,t,G)
    chip(1338,310,["固件","固件","固件","固件","首段","首段","引导程序","引导程序","内核","内核"][i])
    if k>=4:
        y=237+78*min(2,(k-4)//2)
        arrow([(982,y),(1086,y),(1086,310),(1196,310)],
              t if k in (4,6,8) else 1,Y)
    label(800,465,["传统 x86 BIOS  ·  复位入口","初始化内存","选定启动盘","读入扇区，固件仍在执行",
                   "跳到首段代码","首段负责装入下一段","交给后续引导程序","内核已装入，尚未执行",
                   "跳转到内核入口","读盘 → 装入内存 → 取指执行"][i],Y,35,1240)
    return ("读入数据",G) if k in (3,5,7) else ("控制权",Y)


def boot_order(k,i,t,p,item):
    label(344,155,"UEFI  启动变量",SOFT)
    label(1280,155,"已启用的启动项",SOFT)
    for j,(name,code) in enumerate([("BootNext","0003" if i<4 else "已清除"),("BootOrder","0001 → 0002")]):
        y=236+j*130
        box(67,y-49,570,98,PANEL,BLUE if j else Y,15)
        label(200,y,name,BLUE if j else Y,36)
        label(475,y,code,SOFT if not j and i>=4 else WHITE,36)
        if k==4 and j==0 and t<1:
            line(398,y,398+154*t,y,RED,6)
    for j,name in enumerate(["0003    优盘","0001    硬盘","0002    网络"]):
        y=221+85*j
        active=(j==0 and k in (3,4,5,8)) or (j==1 and k in (7,9))
        color=RED if j==0 and k==8 else Y if active else DIM
        tile(1280,y,489,70,name,color)
        if active and k in (4,5):
            label(837,229,"已选定优盘",Y,35,340)
        elif active:
            if k==8:
                path(1023,y,647,236,t,color,"返回管理器")
            else:
                path(647,236 if not j else 366,1023,y,t,color,
                     "本次选择" if not j else "按常规尝试")
    label(800,464,["一次性选择与常规顺序并存","常规顺序：硬盘优先，网络备用","仅下一次优先尝试优盘",
        "选定优盘上的引导程序","交接前清除一次项","优盘启动成功，常规顺序保留","第二次开机 · 优盘仍在",
        "硬盘优先","重放第一次开机 · 优盘启动失败","回到常规列表的第一项"][k],RED if k==8 else Y,36,1320)
    return ("失败分支",RED) if k==8 else ("启动选择",Y)


def map_key(k,i,t,p,item):
    heading("加载器持有的副本","交接检查","固件当前内存地图")
    for x,key in [(262,None if i<2 else "甲" if i<6 else "乙"),(1338,"甲" if i<3 else "乙")]:
        tile(x,245,368,86,"尚未取图" if not key else "键  "+key,
             RED if i in (4,5) and key=="甲" else BLUE if key else DIM,44)
        for j in range(5):
            used=j in (0,4) or (key=="乙" and j==2)
            box(x-181+j*74,322,66,61,(BLUE if used else DEEP) if key else DARK,DIM,8)
        if k==3 and x==1338 and t>0:
            box(x-33,383-61*t,66,61*t,BLUE)
    if k in (1,2,6):
        a,z=(464,1136) if k==1 else (1136,464)
        path(a,308,z,308,t,Y if k==1 else G,"请求内存地图" if k==1 else "返回地图和键")
    else:
        tile(800,298,446,100,["准备取图","","","分配新区域","甲 ≠ 乙","参数无效","","乙 = 乙","退出成功","系统接手"][k],
             RED if k in (4,5) else G if k>=8 else Y,42)
    label(800,452,"蓝色为占用区，深色为空闲区   ·   布局示意" if k<4 else
          ["副本已过期","ExitBootServices 失败","GetMemoryMap 重取新键","期间不再改变地图",
           "ExitBootServices 成功","启动服务结束，运行时服务另行约定"][k-4],SOFT,34,1360)
    return ("重取地图",G) if k in (2,6) else ("核对键",Y)


def parameters(k,i,t,p,item):
    heading("处理器寄存器","内存 A  ·  参数块","内存 B  ·  命令行")
    chip(262,301,"RSI")
    tile(262,439,308,66,"地址 A" if i>=5 else "待设置",Y if i>=5 else DIM)
    for x,j,a,v in [(800,1,"boot_params","命令行地址 B" if i>=3 else "地址待填"),
                     (1338,2,"命令行示例","quiet")]:
        box(x-182,211,364,186,PANEL if i>=j else DARK,BLUE if i>=j else DIM,18)
        label(x,265,a if i>=j else "待准备",SOFT,36)
        line(x-160,307,x+160,307,DIM,2)
        label(x,351,v if i>=j else "—",G if i>=j else DIM,40)
    if k>=3:
        path(994,350,1144,350,t if k==3 or k==8 else 1,G,"B")
    if k>=5:
        path(403,312,600,312,t if k in (5,7) else 1,Y,"A")
    label(1050,447,["Linux x86 · 64 位入口协议","为参数块留出空间","文字在另一片内存","将 B 写入参数块",
          "入口需要传入什么？","把 A 写入 RSI","控制转交给内核","第一步 · 由 A 找到参数块",
          "第二步 · 由 B 找到文字","两次定位，寄存器只传入 A"][k],Y,34,993)
    return ("地址引用",BLUE)


def early_root(k,i,t,p,item):
    heading("运行中的内核","内存里的早期文件","系统盘")
    chip(262,282,"Linux")
    tile(262,411,375,65,"驱动已载入" if i>=4 else "缺少磁盘驱动",G if i>=4 else RED,33)
    if i==0:
        tile(800,295,351,104,"initramfs 归档",BLUE)
    else:
        for j,name in enumerate(["/init","驱动及依赖","/newroot"]):
            y=227+j*73
            color=Y if (j==0 and i in (2,3)) or (j==1 and i==4) else BLUE
            if j==2:
                if i<5 or i>=8:
                    continue
                color=G if i>=6 else DIM
            tile(800,y,340,61,name,color,34)
    box(1160,205,356,199,DARK,G if i>=5 else DIM,23)
    dot(1238,281,52,PANEL)
    b.d.ellipse((1187,230,1289,332),outline=BLUE,width=5)
    dot(1238,281,10,BLUE)
    line(1287,321,1249,301,WHITE,7)
    dot(1249,301,6,WHITE)
    label(1398,283,["不可读","已识别","已挂载"][int(i>=5)+int(i>=6)],
          G if i>=5 else RED,35,168)
    label(1338,365,"含系统初始化程序" if i>=7 else "根分区",SOFT,30)
    if k==1:
        path(405,310,613,310,t,G,"解包")
    elif k==3:
        path(405,236,613,236,t,Y,"执行")
    elif k==4:
        path(612,301,404,301,t,G,"读取模块")
    elif k in (6,7):
        path(984,374,1146,374,t if k==6 else 1,BLUE,"挂载点")
    if k>=1:
        x=800 if k<8 else 800+538*t if k==8 else 1338
        tile(x,463,376,58,"当前根 /  ·  "+("内存根" if i<8 else "系统根"),Y,32)
    return ("切换根目录",Y) if k>=8 else ("挂载",BLUE) if k>=6 else ("准备驱动",G)


def pid_one(k,i,t,p,item):
    heading("内核","一号任务","字符终端")
    chip(262,290,"Linux")
    label(262,427,["初始化","创建任务","准备执行","系统调用","支持切根",
                   "替换映像","进程调度","创建服务进程","终端驱动","进程调度"][k],SOFT,32)
    box(590,204,420,207,PANEL,BLUE if i else DIM,18)
    label(800,251,"PID  1" if i else "尚未建立",Y if i else SOFT,44)
    program=["—","内核初始化","将执行 /init","/init","切根工具","systemd"][min(5,i)]
    if k==5 and 0<t<1:
        # Replace only the program inside the fixed PID frame.
        span=354*abs(1-2*t)
        if span>8:
            box(800-span/2,305,span,78,DEEP,G if t>.5 else BLUE,12)
        if span>220:
            label(800,344,"切根工具" if t<.5 else "systemd",WHITE)
    else:
        tile(800,344,354,78,program,G if i>=5 else DIM,39)
    box(1146,210,385,175,DEEP,BLUE if i>=7 else DIM,16)
    for j,c in enumerate([RED,Y,G]):
        dot(1181+29*j,239,7,c)
    line(1149,266,1528,266,DIM,3)
    label(1338,323,["未启动","等待启动","终端已启动","login:  _"][max(0,min(3,i-5))],
          G if i>=8 else SOFT,39)
    if k in (1,3,5):
        path(414,308,576,308,t,Y,{1:"创建",3:"执行",5:"exec"}[k])
    if k>=7:
        path(1022,296,1136,296,t if k==7 else 1,Y,"启动")
        label(1338,430,"另一进程 · getty",G,32)
    label(800,464,["从内核开始","进程号确定","找到入口文件","进入用户态","程序即将更换",
           "程序换了，进程号保留","按依赖安排服务","服务有自己的进程号","提示输入 ≠ 已经登录","管理器与终端服务并存"][k],Y,34,620)
    return ("程序替换",Y) if k==5 else ("进程关系",BLUE)


def worker(x,y,who,c):
    # A labelled thread moves between the ready queue and the shared section.
    b.d.rounded_rectangle((x-56,y-5,x+56,y+64),radius=26,fill=PANEL,outline=c,width=4)
    dot(x,y-28,39,c)
    dot(x,y-28,33,DARK)
    label(x,y-28,who,c,38)
    line(x-26,y+30,x+26,y+30,c,5)


def signed(k,i,t,p,item):
    heading("等待队列","临界区 · 1 个名额","已就绪")
    for x in X:
        box(x-180,205,360,174,DEEP,G if x==800 else DIM,22)
    # A separate lane for each thread while both are ready.
    poses=[((1256,292),(1420,292)),((1256,292),(1420,292)),
           ((800,292),(1338,292)),((800,292),(1338,292)),
           ((800,292),(262,292)),(None,(262,292)),
           (None,(1338,292)),(None,(1338,292)),(None,(800,292)),(None,None)]
    for j,(name,c) in enumerate([("甲",BLUE),("乙",Y)]):
        a,z=poses[max(0,k-1)][j],poses[k][j]
        if z is None:
            if k==5 and j==0 and i==5:
                tile(800,292,318,84,"甲已离开，待 V",BLUE,32)
            elif a and t<1:
                worker(*a,name,c)
            continue
        x=a[0]+(z[0]-a[0])*t
        # Waiting and ready queues connect outside the critical section.
        if (k,j) in ((4,1),(6,1)):
            y=292+138*sin(pi*t)
            if 0<t<1:
                b.d.line([(a[0],292),(a[0],430),(z[0],430),(z[0],292)],fill=DIM,width=3)
        else:
            y=292
        worker(x,y,name,c)
    if k not in (4,6) or t==1:
        label(800,448,["有符号模型    S = 1","P 操作    先减 1，再判断是否小于 0","甲做 P    1 − 1 = 0",
            "甲占用唯一名额","乙做 P    0 − 1 = −1，进入等待队列","甲已退出，尚未执行 V",
            "甲做 V    −1 + 1 = 0，许可直接交给乙","乙已拿到许可，仍需等待调度",
            "乙从原来的 P 操作返回","乙做 V    0 + 1 = 1"][k],Y,38,1350)
    return ("队列变化",Y) if k in (4,6,7) else ("有符号计数",BLUE)


def lock(x,y,owner):
    c=RED if owner=="生产者" else Y if owner else G
    delta=0 if owner else 24
    b.d.arc((x-32+delta,y-61,x+32+delta,y+1),180,360,fill=c,width=10)
    line(x-27+delta,y-30,x-27+delta,y-10,c,9)
    if owner:
        line(x+27,y-31,x+27,y-11,c,9)
    box(x-53,y-15,106,72,c,None,13)
    dot(x,y+12,10,DARK)
    line(x,y+14,x,y+37,DARK,8)


def full_slot(k,i,t,p,item):
    heading("生产者","单槽缓冲区","消费者")
    status=item["steps"][i][3]
    for x,name,state in [(262,"放乙",status[0]),(1338,"取甲",status[2])]:
        tile(x,238,327,72,name,BLUE)
        warning="等待" in state or "阻塞" in state
        tile(x,340,382,86,state,RED if warning else G if "成功" in state else DIM)
    owner=["","生产者","生产者","生产者","生产者","","","消费者","",""][i]
    if k==7 and t>0:
        owner="消费者"
    if k==8 and t>0:
        owner=""
    if k==9 and 0<t<1:
        owner="生产者"
    slot=item["cells"][i][-1].lstrip("+!")
    lock(690,311 if k==9 and 0<t<1 else 281,owner)
    box(794,214,160,139,PANEL,BLUE,17)
    moving=k in (7,9) and 0<t<1
    label(875,281,"空" if moving else slot,G if slot!="空" and not moving else SOFT,50)
    label(800,404,("M 归"+owner) if owner else "M 空闲",RED if owner=="生产者" and k<5 else Y,33)
    if moving:
        origin,target=(874,1130) if k==7 else (470,874)
        tile(origin+(target-origin)*t,275-(61 if k==7 else 75)*sin(pi*t),74,72,"甲" if k==7 else "乙",G)
    if k==4:
        path(466,198,1128,198,t,RED)
        path(1135,367,464,367,t,RED)
    if k==8:
        path(615,296,470,296,t,Y,"交付 E")
    label(800,461,["初态    甲在槽中，乙还不能放入","错误顺序    先 P(M)","生产者持 M 等 E",
        "消费者已预留甲，现在能取走吗？","生产者等消费者腾空位   ↔   消费者等生产者放锁",
        "重新演算    回到满槽初态","先 P(E)    阻塞时不占 M","消费者持 M 取走甲，尚未归还 E",
        "先 V(M)，再 V(E) 唤醒生产者","P(M)   →   放乙   →   V(M)   →   V(F)"][k],
        RED if 1<=k<=4 else G,35,1380)
    return ("死锁",RED) if k==4 else ("错误顺序",RED) if 1<=k<4 else ("许可与实物",G)


def fruit(x,y,apple):
    if apple:
        for u in (-18,18):
            dot(x+u,y,47,"#f76860")
        line(x-2,y-35,x+6,y-67,Y,6)
        b.d.ellipse((x+5,y-72,x+45,y-53),fill=G)
    else:
        dot(x,y,55,"#ffac42")
        b.d.ellipse((x-3,y-66,x+33,y-48),fill=G)
        for u,v in [(18,26),(26,12),(34,25)]:
            dot(x+u,y+v,3,"#d87c24")
    dot(x-24,y-22,8,"#fff1cb")


def fruits(k,i,t,p,item):
    heading("放入前先 P(E)","单槽果盘","两条等待队列")
    for j,(name,c) in enumerate([("苹果",RED),("橙子",Y)]):
        y=237+129*j
        tile(260,y,362,99,"放"+name,c if k in ((3,4,5),(7,8))[j] else DIM)
        state=(["未申请","等 A","等 A","等 A","等 A","已就绪","已取走","已取走","已取走","已取走"],
               ["未申请","未申请","等 B","等 B","等 B","等 B","等 B","等 B","已就绪","已取走"])[j][i]
        tile(1338,y,388,99,name+"  ·  "+state,G if state=="已就绪" else Y if state.startswith("等") else DIM)
    b.d.ellipse((632,311,968,378),fill=PANEL,outline=BLUE,width=6)
    b.d.arc((657,324,943,365),0,180,fill=SOFT,width=3)
    if k in (4,5,6,7,8,9):
        apple=k<=6
        y=237 if apple else 366
        if k in (4,7):
            if t>0:
                fruit(519+281*t,y+(283-y)*t-48*sin(pi*t),apple)
        elif k in (6,9):
            if t<1:
                fruit(800+270*t,283+(y-283)*t-60*sin(pi*t),apple)
        else:
            fruit(800,283,apple)
            path(949,y,1132,y,t,Y,"V(A)" if apple else "V(B)")
    if k==3:
        path(630,271,470,271,t,Y,"取 E")
    label(800,456,["E 管空位，A 和 B 各管一种水果","P(A)  阻塞，加入苹果队列","P(B)  阻塞，加入橙子队列",
        "空盘已预留，另一人不能再放","苹果还在盘里，应该通知谁？","V(A)  只交付许可，苹果仍在盘中",
        "苹果取走后 V(E)","P(E) 成功，再放橙子","V(B)  只交付给取橙子的人","取橙子，再 V(E) 归还空盘"][k],Y,36,1380)
    return ("交付许可",Y) if k in (5,8) else ("移动实物",G) if k in (4,6,7,9) else ("看队列",BLUE)


def part(x,y,shell):
    if shell:
        box(x-86,y-52,172,104,"#526d83",SOFT,14)
        box(x-71,y-40,142,80,DEEP,BLUE,10)
        for dx in (-76,76):
            dot(x+dx,y,4,WHITE)
    else:
        box(x-63,y-37,126,74,"#12604f",G,7)
        for j in (-24,-8,8,24):
            line(x-48,y+j,x+48,y+j,G,4)
            dot(x+48,y+j,4,Y)
        box(x-27,y-28,54,56,DARK,SOFT,6)


def assembly(k,i,t,p,item):
    heading("甲槽  ·  外壳","装配工","乙槽  ·  电路板")
    for j,(x,put) in enumerate([(262,2),(1338,6)]):
        box(x-167,213,334,153,DEEP,BLUE,20)
        if put<=k<=7:
            if k==put:
                if t>0:
                    part(x,245+45*t,j==0)
            elif k==7:
                end=689 if j==0 else 911
                part(x+(end-x)*t,290-37*sin(pi*t),j==0)
            else:
                part(x,290,j==0)
        active=item["cells"][i][j].lstrip("+!")=="1"
        tile(x,426,340,68,"空位可用" if active else "空位已占",G if active else DIM,32)
    if k<7:
        for j,code in enumerate(("A","B")):
            have=i>=(3,6)[j]
            wait=j==1 and 4<=i<6
            tile(695+210*j,286,190,97,("已得 " if have else "等待 " if wait else "未取 ")+code,
                 G if have else RED if wait else DIM,33)
        if k in (3,6):
            start,end=(440,587) if k==3 else (1160,1013)
            path(start,298,end,298,t,Y,"P(A)" if k==3 else "V(B)")
    elif k>=8:
        dx=111*(1-t) if k==9 else 111
        part(800-dx,290,True)
        part(800+dx,290,False)
        if k==8:
            path(563,290,440,290,t,Y,"还甲")
            path(1037,290,1160,290,t,Y,"还乙")
    label(800,431,["各需一件","乙槽仍可用","V(A) 发布甲","预订甲，实物留在槽内","P(B) 等待，乙还能放吗？",
        "乙取走本槽空位","V(B) 交给等待者","两份许可 → 两个实物","归还两个空位","装成一件产品"][k],Y,34,620)
    return ("交付许可",Y) if k in (3,6,8) else ("独立单槽",BLUE)


SCENES = {"01h":bios, "01i":boot_order, "01j":map_key, "01k":parameters,
          "15h":early_root, "04h":pid_one, "07h":signed, "07i":full_slot,
          "07m":fruits, "07o":assembly}
POSTERS = {"01h":3, "01i":3, "01j":4, "01k":4, "15h":3, "04h":4,
           "07h":4, "07i":3, "07m":4, "07o":4,
           "05h":4, "07j":2, "07k":5, "07l":5, "07n":5, "08h":5,
           "08a":3, "08b":1, "08c":2, "08d":4, "08e":2, "08f":3, "08g":3,
           "09b":4, "09d":5, "09f":6, "09g":7, "10b":4, "10c":6,
           "10d":6, "10e":4, "10f":5, "10g":7,
           "11a":5, "11b":4, "11c":6, "11d":5, "11e":4, "11f":5, "11g":7,
           "02a":5, "12a":3, "12b":4, "12c":5, "12d":5, "12e":5, "12f":6, "12g":9,
           "13a":4, "13b":5, "13c":5, "13d":4, "13e":5, "13f":7, "13g":5,
           "14a":5, "14b":4, "14c":7, "15a":4}
