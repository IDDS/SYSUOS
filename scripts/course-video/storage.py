"""Synchronized diagrams for storage and I/O. All quantities refer to completed events."""
from board import text, line, dot, box, arrow, Y, G, SOFT, RED, DIM, WHITE, BLUE, DEEP, SANS, NUM, ease
from details import fit


def label(x,y,s,c=WHITE,w=780,size=35):
    text(x,y,s,fit(s,w,size),c,SANS)


def raid(k,now,before,p):
    blocks,cache,op=now
    values=list(map(int,blocks.split(',')))
    old=before[0].split(',')
    bad=values[0]^values[1]^values[2]!=values[3]
    for j,(name,value) in enumerate(zip(('甲','乙','丙','校验'),values)):
        x=637+j*243
        tint=RED if bad and j==3 else Y if j==3 else BLUE
        label(x,148,name,tint)
        box(x-108,189,216,117,DEEP,tint,14)
        text(x,225,f'{value:04b}',43,tint,NUM)
        label(x,277,'值 '+str(value),SOFT,size=28)
        if (str(value)!=old[j] and k!=16) or (k==18 and j==0):
            arrow([(x,362),(x,313)],ease(3*p),G,p)
        elif (j==0 and k==4) or (j==3 and k==5):
            arrow([(x,313),(x,362)],ease(3*p),Y,p)
    stage=['同一条带   /   三份数据，一份校验','校验位置随条带轮转','6  XOR  3  XOR  5  =  0',
           '主机请求    甲  6 → 9','缓存    旧甲 = 6','缓存    旧甲 = 6     旧校验 = 0',
           '旧校验 0   XOR   旧甲 6   XOR   新甲 9   =  ?',
           '消去旧值    0000  XOR  0110  =  0110','加入新值    0110  XOR  1001  =  1111',
           '独立核对    9  XOR  3  XOR  5  =  15','待写入    甲 = 9     校验 = 15',
           '盘上校验 0   ≠   应有校验 15','此时掉电有风险','回到正常写入路径',
           '9  XOR  3  XOR  5  =  15','单块更新    读 2 块，写 2 块',
           '主机给齐新值    9、1、4','9  XOR  1  XOR  4  =  12','整条带写    读 0 块，写 4 块',
           '每个主机数据块平均对应 4 / 3 次设备块操作']
    label(1008,419,stage[k],RED if bad else G,996,39)
    return '上排是盘上内容   ·   XOR 表示按位异或   ·   每个块等长'


def flash(k,now,before,p):
    a,b,op=now
    for j,(name,block) in enumerate((('旧块',a),('目标块',b))):
        y=203+j*144
        label(593,y,name,WHITE,176)
        for i,v in enumerate(block):
            x=790+i*201
            tint=G if v=='.' else DIM if v=='-' else Y if v.islower() else BLUE
            box(x-82,y-46,164,92,DEEP,tint,10)
            data={'A':'甲','B':'乙','C':'丙','D':'丁','.':'空','-':'×'}[v.upper()]
            label(x,y,data+(' 副本' if v.islower() else ''),tint,154,39)
            if j and v.isalpha() and v!=before[1][i] and v.upper() in before[0]:
                origin=790+before[0].index(v.upper())*201
                arrow([(origin,254),(x,293)],ease(p*2),Y,p)
    free=a.count('.')+b.count('.')
    label(1000,456,'可写空页   '+str(free)+'     /     回收前   4      /     变化   '+f'{free-4:+d}',G,958,37)
    return '空表示已擦除   ·   × 表示失效   ·   写放大 = 闪存写入量 ÷ 主机写入量'


def dma(k,now,p):
    owner,value,op=now
    active=owner=='CPU'
    for x,name,tint in [(638,'处理器',G if active else SOFT),(1392,'设备',SOFT if active else BLUE)]:
        box(x-106,210,212,130,DEEP,tint,12,4)
        label(x,272,name,tint,192,41)
    box(868,191,286,166,DEEP,G if active else BLUE,12,4)
    label(1011,231,'数据缓冲区',SOFT)
    label(1011,304,value,WHITE,200,54)
    label(1009,143,'处理器可访问' if active else '尚未交回处理器',G if active else BLUE)
    if op in ('写入','读取','清零'):
        a,z={'写入':(1267,1167),'读取':(855,755),'清零':(755,855)}[op]
        arrow([(a,279),(z,279)],ease(p*3),G,p)
    if op in ('核对','中断','完成','提交','描述'):
        pts=[(1392,354),(1392,396),(638,396),(638,354)]
        arrow(pts[::-1] if op in ('提交','描述') else pts,ease(p*2),Y,p)
    label(1009,462,{'同步':'dma_sync_single_for_cpu','交还':'dma_sync_single_for_device',
        '映射':'dma_map_single','解除':'dma_unmap_single','核对':'驱动核对独立的完成记录',
        '提交':'发出启动通知','中断':'中断通知驱动','完成':'完成状态记录在独立控制区',
        '描述':'驱动发布描述符','准备':'先准备内存，再建立映射'}.get(op,'本例使用双向流式映射'),Y,927,35)
    return '绿色箭头表示数据流   ·   黄色虚线表示控制流   ·   计数只跟踪本缓冲区'


def batch(k,now,p):
    t,events,timer=now
    t=int(t)
    events=[] if events=='-' else list(map(int,events.split(',')))
    at=[1,2,3,8,10,15]
    def x(i):return 557+48*i
    label(1008,145,'逐条通知' if not int(timer) else '满 3 条或首条等满 '+timer+' 毫秒就通知',WHITE,936)
    line(x(0),269,x(20),269,DIM,3)
    for i in range(21):
        line(x(i),260,x(i),278,WHITE if i<=t else DIM,2)
        text(x(i),303,str(i),24,SOFT,NUM)
    for i in at:
        dot(x(i),222,16 if i<=t else 10,BLUE if i<=t else DIM)
        line(x(i),237,x(i),254,DIM,2)
    for idx,i in enumerate(events):
        line(x(i),326,x(i),357,Y,4)
        dot(x(i),360,11,Y)
        for j in at:
            if (events[idx-1] if idx else 0)<j<=i and i>j:
                y=374+(j%3)*14
                line(x(j),y,x(j)+(x(i)-x(j))*ease(2*p),y,G,5)
                dot(x(j),y,5,G)
    line(x(t),186,x(t),253,G,4)
    waits=[min([i for i in events if i>=j]+[t])-j for j in at if j<=t]
    eq=' + '.join(map(str,waits))
    label(1008,460,'时刻 '+str(t)+' ms   /   已等 '+(eq+' = ' if len(waits)>1 else '')+str(sum(waits))+' ms',G,1010,33)
    return '蓝点为完成记录   ·   黄点为通知   ·   等待从各自完成时刻开始累计'


def scene(key,k,now,before,p):
    if key=='11p':return raid(k,now,before,p)
    if key=='11q':return flash(k,now,before,p)
    if key=='12p':return dma(k,now,p)
    if key=='12q':return batch(k,now,p)
    raise ValueError(key)
