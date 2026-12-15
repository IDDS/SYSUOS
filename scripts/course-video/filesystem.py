"""File lifetime, sparse byte ranges, lookup costs and physical redo."""
from board import text, line, dot, box, arrow, G, Y, SOFT, RED, DIM, WHITE, BLUE, DEEP, SANS, NUM, ease
from details import fit


def label(x,y,s,c=WHITE,w=970,size=35):
    text(x,y,s,fit(s,w,size),c,SANS)


def card(x,y,w,s,c):
    box(x-w//2,y-36,w,72,DEEP,c,12)
    label(x,y,s,c,w-16,36)


def versions(k,p,now,counts):
    a,b,op=now
    for i,(name,node) in enumerate(zip(('正式名','临时名','读者甲','读者乙'),counts)):
        x=635 if i<2 else 1380
        y=210+136*(i%2)
        c=(BLUE if i<2 else G) if node else DIM
        read=(a if i==2 else b) if i>=2 else '-'
        card(x,y,228,name+(' · '+read if read!='-' else ''),c)
        if node:
            h=210 if node==41 else 346
            start,end=(755,862) if i<2 else (1260,1154)
            arrow([(start,y),(end,h)],ease(2.4*p) if i in {1:(2,),4:(1,),7:(0,),9:(3,),14:(2,)}.get(k,()) else 1,c,p)
    card(1008,210,275,'41   旧版' if 41 in counts else '41   可回收',Y if 41 in counts else DIM)
    if k>=4:card(1008,346,275,'72   空文件' if k==4 else '72   新版',Y)
    for x,name in zip((635,1008,1380),('目录项','索引节点','打开引用')):
        label(x,134,name,SOFT,240,30)
    note={4:'编辑器创建临时文件',5:'编辑器已写完并关闭临时文件',6:'下一步    rename 替换正式名',
          7:'正式名已改变    /    甲没有重新打开',12:'节点 41    硬链接数为 0，仍有打开引用',
          13:'旧版的最后一个打开引用已关闭',16:'正式名在成功替换时保持可查',17:'运行时可见性与掉电持久性要分别判断',
          19:'没有打开引用    /    正式名仍在'}
    label(1008,453,note.get(k,'蓝线表示名称指向    /    绿线表示读者持有的引用'),G)
    return '节点号是示例编号    ·    计数栏中的 0 表示没有对应项'


def sparse(k,p,now,counts):
    mask,filled,op=now
    position,length,_,_=counts
    def x(j):return 536+60*j+12*(j//4)
    for j in range(16):
        value={0:'A',1:'B',2:'C',3:'D',12:'Z'}.get(j,'0')
        if filled=='1' and j==5:value='X'
        c=DIM if j>=length else BLUE if value!='0' else SOFT if int(mask)&(1<<(j//4)) else Y
        text(x(j),174,str(j),27,SOFT,NUM)
        box(x(j)-27,201,54,72,DEEP,c,6)
        text(x(j),237,value if j<length else '-',36,c,NUM)
        if op=='跨读' and 3<=j<=12 and p>=(j-3)/11:line(x(j)-22,286,x(j)+22,286,G,6)
    for i in range(4):
        allocated=int(mask)&(1<<i)
        card(x(4*i)+90,346,223,'已分配' if allocated else '未分配',BLUE if allocated else DIM)
    arrow([(x(position),110),(x(position),152)],ease(3*p),G,p)
    line(x(length)-30,194,x(length)-30,279,G,4)
    note=['每格 1 字节    /    每块 4 字节','写入 A B C D','文件尾位置 4','目标偏移    4 + 8 = 12',
          '仅定位，尚未写入','偏移 12    /    长度 4','超出文件尾，读请求返回 0 字节','若在偏移 12 写入 Z，长度会变为多少？',
          '偏移 12 写入 Z    /    新文件尾 13','偏移 4 至 11    /    共 8 个零字节','2 个块 × 每块 4 字节 = 8 字节',
          '偏移 13 至 15 在文件尾之外','从偏移 3 请求 10 字节','D  +  8 个零字节  +  Z','已到文件尾，读取量为 0',
          '读空洞不分配新块','在偏移 5 准备写 X','第二块已分配，其余三个字节仍为零','文件长度仍为 13','偏移 8 至 11 对应的块仍未分配']
    label(1008,451,note[k],G)
    return '绿箭头表示偏移   ·   绿竖线表示文件尾   ·   黄色 0 表示空洞中的零字节'


def lookup(k,p,now,counts):
    mask,active,op=now
    names=['根节点 2','目录项  课 → 7','目录节点 7','目录项  表 → 19','文件节点 19','文件数据']
    label(1008,138,'打开  /课/表    ·    读第 1 个字节',WHITE)
    for i,name in enumerate(names):
        x,y=656+(i//2)*350,219+(i%2)*139
        c=G if int(active)==i+1 else BLUE if int(mask)&(1<<i) else DIM
        card(x,y,313,name,c)
        if i%2==0:
            arrow([(x,258),(x,318)],ease(p*3) if int(active)==i+2 else 1,c,p)
        elif i<5:
            arrow([(x+157,351),(x+190,225)],ease(p*3) if int(active)==i+2 else 1,c,p)
    visits,hits,reads,size=counts
    s=f'{visits} 次访问   =   {hits} 次命中   +   {reads} 次读盘'
    if k==19:s='冷缓存 6 次    /    全命中 0 次    /    仅缺数据 1 次'
    label(1008,459,s,G)
    return '灰色为未缓存   ·   蓝色为已缓存   ·   绿色为本步最后访问的块'


def redo(k,p,now,counts):
    images,home,op=now
    log=images.split(',')
    commit=counts[1]
    for j,name in enumerate(('甲','乙')):
        x=855+304*j
        card(x,201,252,name+'   '+(log[j] if j<len(log) and log[j]!='-' else '—'),BLUE if j<counts[0] else DIM)
        card(x,351,252,name+'   '+home.split(',')[j],G if j<counts[2] else SOFT)
        if op in (('写甲','放甲','重甲') if j==0 else ('放乙',)):
            arrow([(x,242),(x,310)],ease(p*2.4),G,p)
    label(600,201,'日志',BLUE,170)
    label(600,351,'原位置',SOFT,170)
    card(1413,201,207,'已提交' if commit else '无标记',G if commit else DIM)
    restart=op in ('断前','断后','再断')
    notes={'断前':'第一次假设    提交前断电','跳过':'无有效提交，跳过事务','回到':'回到分岔点，改走提交路径',
           '断后':'提交后断电    /    甲已更新，乙未更新','再断':'恢复过程中再次断电','重扫':'重新扫描同一笔有效事务',
           '放甲':'甲覆盖为 9，原值也是 9','重甲':'再写一次 9，结果仍为 9','放乙':'重放写入共 3 次，目标块共 2 个',
           '完成':'全部回写已持久化','回收':'事务退出有效日志范围'}
    label(1008,454,notes.get(op,'目标值    甲 = 9     乙 = 8'),RED if restart else G)
    return '上排保留完整块映像    ·    下排为原位置    ·    只计算已经持久化的写入'


def scene(key,k,p,now,counts):
    return {'13p':versions,'13q':sparse,'14p':lookup,'14q':redo}[key](k,p,now,counts)
