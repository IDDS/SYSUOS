"""File names, open file descriptions and on-disk structures in chapters 13–15."""
import board as b
from board import arrow, box, line, BLUE, DIM, SOFT, G, Y, RED, WHITE
from focus import tile, label, heading, PANEL
from pv_scenes import span, LILAC
from io_paths import phase, note, send


def folder(x,y,name,c):
    box(x-141,y-66,124,38,c,None,9)
    box(x-141,y-47,282,111,c,None,11)
    box(x-135,y-40,270,98,PANEL,None,9)
    label(x,y+7,name,c,39,246)


def lookup(key,k,p):
    relative=k==5
    tile(800,178,824,79,"笔记" if relative else "/课程/笔记",Y,43)
    folder(238,351,"工作目录" if relative else "根目录 /",BLUE)
    if relative:
        send(390,621,350,span(p))
        folder(800,351,"在此查名字",Y)
        tile(1318,352,392,105,"可能是另一文件",LILAC,36)
        send(951,1112,350,span(p,.50,.88))
        label(800,511,"相对路径的起点随工作目录改变",SOFT,38,1200)
    else:
        send(394,605,353,phase(k,1,p))
        folder(761,351,"课程",G if k>=2 else BLUE)
        if k>=2:
            label(761,486,"目录可搜索",G,35)
        if k>=1:
            label(238,486,"查找「课程」",BLUE,35)
        send(916,1084,353,phase(k,3,p))
        tile(1316,350,434,112,"笔记  →  节点 18" if k>=3 else "待查找",Y if k>=3 else DIM,39)
        if k>=4:
            tile(1316,486,430,81,"类型、权限、数据位置",G,34)
    note(("开头的斜杠指定进程看到的根目录","先在根目录里查第一个名字","中间分量必须可作为目录继续搜索",
          "在课程目录中，用文件名找到索引节点号","文件名在目录项中，文件属性由索引节点描述",
          "省略开头的斜杠，普通相对路径从当前工作目录查起")[k])
    return "路径查找",BLUE


def symlink(key,k,p):
    tile(800,176,1120,76,"/甲/入口/../图" if k<3 else "/乙/丙/../图",Y,43)
    folder(220,369,"根目录 /",SOFT)
    folder(688,298,"甲",BLUE)
    folder(688,481,"乙",G)
    folder(1155,481,"丙",G)
    tile(1155,298,334,96,"入口 → /乙/丙" if k>=2 else "入口",LILAC,35)
    arrow([(373,350),(449,350),(449,298),(534,298)],phase(k,1,p),BLUE)
    send(839,976,298,phase(k,2,p),LILAC)
    if k==3:
        arrow([(1155,356),(1155,386),(396,386),(396,402),(371,402)],span(p),Y)
    arrow([(373,402),(449,402),(449,481),(534,481)],phase(k,4,p,.04,.40),G)
    send(839,1002,453,phase(k,4,p,.42,.84),G)
    send(1002,839,519,phase(k,5,p),Y)
    if k>=6:
        tile(1430,481,165,94,"图",G,43)
        arrow([(688,549),(688,564),(1430,564),(1430,535)],phase(k,6,p),G)
    if k==7:
        tile(1430,298,165,82,"错误",RED,35)
    note(("按顺序处理路径分量，先保留两个点","当前目录为 /甲","入口保存了一个绝对路径",
          "把目标接到剩余的 ../图 前面，回到根目录","先走到 /乙，再进入 /乙/丙",
          "此时才处理 .. ，从丙退回它的父目录乙","在 /乙 中查图，结果为 /乙/图",
          "提前消去入口和 .. 会误到 /甲/图，本例假设没有额外挂载")[k])
    return "符号链接",LILAC


def descriptors(key,k,p):
    shared=key=="13c"
    second=phase(k,2 if shared else 5,p)
    end=4 if shared else 5
    first=phase(k,5 if shared else 2,p)
    last=phase(k,7 if shared else 4,p)
    pos=2*first+(end-2)*last
    label(244,158,"进程描述符表",SOFT)
    label(805,158,"打开文件描述",SOFT)
    label(1331,158,"同一个文件",SOFT)
    tile(244,252,305,81,"描述符 3",BLUE)
    tile(244,372,305,81,"描述符 4" if second else "空闲",LILAC if second else DIM)
    send(405,591,252,phase(k,1,p),BLUE)
    tile(805,252,405,81,f"A    偏移 {int(pos)}",G,41)
    if shared:
        arrow([(406,372),(500,372),(500,279),(589,279)],second,LILAC)
        label(805,371,"共用 A 的偏移" if second else "一条记录",LILAC if second else SOFT,35)
    elif second:
        send(405,591,372,second,LILAC)
        tile(805,372,405,81,"B    偏移 0",LILAC,40)
        send(1019,1156,372,second,LILAC)
    send(1019,1156,252,phase(k,1,p),G)
    tile(1331,310,330,191,"文件内容",BLUE,39)
    label(204,503,"字节位置",SOFT,34)
    for j in range(end+1):
        x=463+184*j
        value=("甲乙丙丁戊"[j] if j<end else "末尾")
        tile(x,505,161,76,f"{j}   {value}",G if j<int(pos) else DIM,35)
    pointer(463+184*pos,448,Y)
    if not shared and second:
        pointer(463,448,LILAC)
    if shared:
        note(("甲乙丙丁各代表一个字节","描述符是查表编号，A 记录下一次读的位置","dup(3) 得到 4，两条路径汇入 A",
              "只复制描述符，共用一个打开文件描述","描述符 3 从偏移 0 开始请求 2 字节","读回甲乙，A 的偏移前进到 2",
              "4 还没有读过，第一次读取会从哪里开始？","4 读回丙丁，更新同一个偏移","3 再读一个字节，当前位置已经到达末尾",
              "文件未变，本次 read 返回 0，偏移仍为 4")[k])
    else:
        note(("本例用一个 5 字节的普通文件","黄色指针表示 A 下一次读取的起点",
              "成功读取位置 0、1，偏移前进 2","再请求 3 字节，起点由哪条记录决定？",
              "成功读取位置 2、3、4，偏移到 5","再次 open 建立 B，紫色指针从 0 开始，A 仍指向 5")[k])
    return ("共享偏移",G) if shared else ("独立打开",BLUE)


def pointer(x,y,c):
    b.d.polygon([(x-15,y-10),(x+15,y-10),(x,y+11)],fill=c)


def seek(key,k,p):
    pos=4*phase(k,3,p)-2*phase(k,5,p)+3*phase(k,8,p)
    label(238,164,"文件偏移",SOFT)
    for i in range(7):
        x=421+170*i
        label(x,164,str(i),SOFT,35)
        tile(x,253,150,99,"甲乙丙丁戊己"[i] if i<6 else "末尾",
             Y if k in (2,3) and i<4 else G if k>=7 and 2<=i<=4 else DIM,42)
    b.d.polygon([(421+pos*170,308),(407+pos*170,333),(435+pos*170,333)],fill=Y)
    label(235,254,"文件内容",SOFT)
    label(235,397,"第一次读",Y)
    label(235,504,"第二次读",G)
    for n in range(4):
        x=421+170*n
        if k>=3:
            tile(x,397,150,76,"甲乙丙丁"[n],Y,40)
        if k>=7 and n<3:
            tile(x+340,504,150,76,"丙丁戊"[n],G,40)
    tile(1360,445,316,102,f"下一位置  {round(pos)}",BLUE,40)
    note(("每个字代表 1 字节，末尾位置为 6","从偏移 0 请求 4 字节","选中偏移 0 到 3，下一位置在哪里？",
          "成功读完甲乙丙丁，偏移变为 4","lseek(fd, -2, SEEK_CUR) 只改变位置","4 - 2 = 2，从丙开始",
          "从偏移 2 再读 3 字节，哪些位置会读到两次？","两行对齐，偏移 2 和 3 重叠","第二次读回丙丁戊，下一位置为 5",
          "共读 7 字节，其中 2 字节重复，最后的己还没有读过")[k])
    return "相对定位",Y


def links(key,k,p):
    held=key=="15a"
    node=18 if held else 7
    add=phase(k,1 if held else 2,p)
    changed=phase(k,2 if held else 3,p)==1
    a=phase(k,3 if held else 6,p)<1
    b=add==1 and (not held or phase(k,4,p,.54,.88)<1)
    opened=held and phase(k,4,p,.05,.4)==1
    released=held and phase(k,5,p,.55,.91)==1
    heading("目录中的名字","索引节点","文件数据")
    for j,(name,present,c) in enumerate((("甲",a,BLUE),("乙",b,LILAC))):
        y=246+j*126
        tile(262,y,297,87,name if present else "已移除" if not j or add==1 else "尚未创建",c if present else DIM,39)
        if present or j and 0<add<1:
            send(422,596,y,add if j else 1,c)
    box(604,196,392,223,PANEL,DIM if released else G,18)
    label(800,253,f"节点  {node}",DIM if released else G,42)
    line(628,311,972,311,DIM,2)
    label(800,365,f"链接数   {int(a)+int(b)}",G if a or b else Y,40)
    send(1004,1142,306,1,DIM if released else G)
    tile(1338,306,369,168,"可回收" if released else "新值" if changed else "旧值",DIM if released else G if changed else BLUE,43)
    if held:
        tile(262,503,335,79,"已关闭" if released else "已打开的引用" if opened else "尚未打开",
             Y if opened and not released else DIM,35)
        if opened and not released:
            arrow([(439,503),(800,503),(800,430)],1,Y)
            label(1278,505,"可通过原描述符读取",Y,36)
        note(("目录项把名字甲关联到节点 18","加一个名字，数据仍只有一份","经过任一名字都能看到新值",
              "还可以用乙打开这个文件","先经乙打开，再移除最后一个名字，打开引用仍在",
              "本例没有其他引用，最后关闭后，空间才可回收")[k])
    else:
        label(800,504,("初始链接数为 1","创建乙会复制内容吗？","两个名字直接指向同一节点",
                       "通过甲写入","通过乙读到新值","只移除甲会怎样？","乙仍指向节点 7","乙无需经过甲")[k],Y,37,1090)
        note(("文件名保存在目录中","在同一文件系统建立硬链接","增加一条目录项，数据块不变",
              "通过甲打开，修改这份文件数据","两个名字看到的是同一份内容","先检查还有几个名字",
              "链接数从 2 降为 1","甲和乙没有主次之分，保留下来的乙仍然有效")[k])
    return "文件回收" if held else "硬链接",G


def redirect(key,k,p):
    heading("描述符表","写入路径","输出目的地")
    redirected=phase(k,4,p)==1
    third=phase(k,2,p)==1 and phase(k,6,p)<1
    written=phase(k,8,p)==1
    for j,name in enumerate(("1   标准输出","2   标准错误","3   打开日志" if third else "3   空闲")):
        tile(262,244+125*j,347,90,name,(G if redirected else BLUE,Y,LILAC if third else DIM)[j],38)
    tile(1311,267,404,132,"终端收到错误提示" if k==9 and p>.7 else "终端",BLUE,37)
    tile(1311,468,404,138,("日志    2 字节" if written else "日志    0 字节") if k>=2 else "尚未打开",G if k>=2 else DIM,38)
    if redirected:
        arrow([(449,244),(633,244),(909,445),(1096,445)],1,G,p if k==7 else 0)
    else:
        send(449,1096,244,1,BLUE)
    arrow([(449,369),(595,369),(939,294),(1096,294)],1,Y,p if k==9 else 0)
    if third:
        send(449,1096,494,1,LILAC)
    label(780,546,("两路输出","编号不同","open","尚未改道","dup2(3, 1)","1 和 3 共享偏移",
                   "close(3)","write(1, …)","偏移到 2","2 仍接终端")[k],SOFT,34,540)
    note(("标准输出和标准错误都连到终端","两条路径可以单独改变","打开空日志，得到描述符 3",
          "仅仅打开文件，描述符 1 的目标不变","源是 3，替换目标 1，描述符 2 保持原样",
          "1 和 3 引用同一个打开文件描述","关闭 3 后，向 1 写入会去哪里？","写入仍然使用编号 1",
          "日志增加两个字节，这里只跟踪写入位置","错误提示走编号 2，它仍指向终端")[k])
    return "重定向",G


def index_block(key,k,p):
    target=k==5
    label(281,165,"单个索引块",SOFT)
    label(796,165,"指针表",SOFT)
    label(1321,165,"文件数据",SOFT)
    tile(281,272,376,100,"4096 字节" if k else "一层索引",BLUE,41)
    if k:
        tile(281,416,376,92,"每项 4 字节",BLUE,36)
    send(481,608,273,phase(k,1,p),BLUE)
    for i,name in enumerate(("0","1","…","1023" if k>=2 else "?")):
        y=242+85*i
        c=G if target and i==1 else DIM if i==2 else BLUE
        tile(797,y,356,73,("下标 "+name) if i!=2 else name,c,35)
        if i!=2:
            send(987,1112,y,phase(k,2,p) if not target or i!=1 else span(p),c)
            tile(1322,y,392,73,"逻辑块 "+name if k>=2 else "数据块",c,35)
    if target:
        x=1140+356*904/4096
        b.d.polygon([(x,371),(x-13,394),(x+13,394)],fill=Y)
        label(1392,407,"偏移 904",Y,32)
    note(("一个表项只指向一个数据块","假设索引块没有额外开销","4096 ÷ 4 = 1024 项，下标 0 到 1023",
          "1024 × 4096 = 4 MiB，不含索引块自身","从 0 编号，字节偏移 5000 在第几个逻辑块？",
          "5000 = 1 × 4096 + 904，查下标 1，再按块内偏移定位")[k])
    return "一级索引",BLUE


def indirect(key,k,p):
    heading("索引节点","间接块","数据块")
    tile(262,254,370,96,"直接指针 0 到 11",BLUE,37)
    tile(262,462,370,96,"一级间接指针",LILAC,37)
    tile(1338,254,374,96,"盘块 80" if k>=2 else "逻辑块 11",BLUE,39)
    arrow([(460,254),(1140,254)],phase(k,2,p),BLUE)
    if k>=1:
        label(795,210,"最后一个直接指针，下标 11",BLUE,32,620)
    if k>=5:
        label(800,345,"盘块 90   ·   存放地址",LILAC,35,520)
    send(458,574,462,phase(k,5,p),LILAC)
    tile(800,462,430,103,"下标 0  →  105" if k>=7 else "选择下标 0" if k==6 else "地址表" if k==5 else "？",LILAC if k>=5 else DIM,38)
    send(1026,1140,462,phase(k,7,p),G)
    tile(1338,462,374,103,"盘块 105" if k>=7 else "逻辑块 12",G if k>=7 else DIM,39)
    note(("本例使用 12 个直接指针，另有 1 个一级间接指针","第 12 块的编号为 11",
          "沿直接指针即可找到数据","第 13 块的编号为 12，超出直接指针范围","第一跳会到达数据块吗？",
          "盘块 90 保存地址，还需要查表","间接表下标 = 逻辑块号 12 - 直接块数 12 = 0",
          "查表得到地址 105，再到盘块 105 读内容","一个间接块可放 4096 ÷ 4 = 1024 项",
          "最多 12 + 1024 = 1036 个数据块，命中缓存可省去读索引块的 I/O")[k])
    return "间接寻址",LILAC


def journal(key,k,p):
    label(301,161,"重做日志",SOFT)
    label(802,161,"恢复决策",SOFT)
    label(1312,161,"目标位置",SOFT)
    commit=phase(k,3,p,.55,.88)==1
    started=phase(k,1,p,.04,.47)==1
    complete=phase(k,3,p,.05,.48)==1
    for i,name in enumerate(("目录项","分配信息")):
        ready=(started,complete)[i]
        replay=phase(k,4,p,.10+i*.38,.44+i*.38)
        y=260+125*i
        tile(301,y,401,85,name+("  新" if ready else "  待写"),BLUE if ready else DIM,36)
        tile(1312,y,413,85,name+("  新" if replay==1 else "  旧"),G if replay==1 else DIM,36)
        if k>=4:
            send(515,1090,y,replay,G)
    tile(301,508,401,82,"提交已持久化" if commit else "没有有效提交",G if commit else RED,35)
    if k<4:
        tile(802,325,441,116,("成组修改","先写日志","断电，跳过","有效提交" if commit else "重新写入")[k],
             G if commit else RED if k==2 else Y,38)
    else:
        label(802,318,"恢复时重放",G,37)
    label(1312,509,"元数据一致" if k>=5 or k==4 and p>.82 else "保留原值" if k<3 else "尚未全部回写",SOFT,33)
    note(("只改目录就断电，分配信息可能与目录冲突","先把变更记入日志，目标位置仍保留旧值",
          "情形一，日志不完整，恢复时保留两处旧值","情形二，先持久化全部日志内容，再持久化提交记录",
          "提交后、回写前断电，依据有效日志恢复两处修改","元数据恢复一致，文件内容的持久性还取决于数据写入策略")[k])
    return "重做日志",G


SCENES = {"13a":lookup, "13b":descriptors, "13c":descriptors, "13d":links,
          "13e":symlink, "13f":seek, "13g":redirect, "14a":index_block,
          "14b":journal, "14c":indirect, "15a":links}
