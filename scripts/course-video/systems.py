"""Segment liveness, parity columns, role activation and a pre-copy timeline."""
from board import text, line, dot, box, arrow, G, Y, SOFT, RED, DIM, WHITE, BLUE, DEEP, NUM, ease
from filesystem import label, card


def cleaner(k,p,now,counts):
    pointers,copied,op=now
    current=list(map(int,pointers.split(',')))
    blocks=['甲0','甲1','乙0','乙1','甲0','乙1','甲1','乙0']
    for i,name in enumerate(blocks):
        x=772+209*(i%4)
        y=211 if i<4 else 365
        empty=i>=6+int(copied) or i<4 and counts[2]
        c=G if empty else SOFT if k<3 else BLUE if 20+i in current else Y if i>=6 else DIM
        text(x,y-57,str(20+i),28,SOFT,NUM)
        card(x,y,178,'空' if empty else name,c)
        if not empty and c==DIM:line(x-59,y+22,x+59,y-22,DIM,4)
    for y,name in ((211,'旧段'),(365,'新段')):label(573,y,name,WHITE,140)
    if op in ('复制甲','复制乙'):
        x=981 if op=='复制甲' else 1190
        arrow([(x,253),(x+50,284),(x+117,284),(x+164,322)],ease(2*p),Y,p)
    if k<3:note='每段 4 个位置   /   数字为磁盘地址'
    elif k<16:note='当前指针    '+'    '.join(name+' → '+str(address) for name,address in zip(blocks,current))
    else:note='清理前 2 块    /    清理后 4 块    /    净增 2 块'
    label(1008,455,note,G,1020,34)
    if k<3:return '每格标明文件名和逻辑块号   ·   还需查当前指针才能判断是否有效'
    return '蓝色为当前版本   ·   划线为失效块   ·   黄色为待切换的副本   ·   绿色为空位'


def checksum(k,p,now,counts):
    raw,source,op=now
    data=list(map(int,raw.split(',')))
    label(666,144,source,WHITE,240)
    for j in range(4):
        x=855+114*j
        text(x,143,str(8>>j),28,SOFT,NUM)
        for i,n in enumerate(data+[counts[1]]):
            y=204+65*i
            masked=k==7 and i<3
            changed=i<3 and ((n^[6,3,12][i])&(8>>j))
            c=(DIM if masked else Y if changed else BLUE) if i<3 else G if counts[1]==counts[0] else RED
            box(x-47,y-26,94,53,DEEP,c,9)
            text(x,y,'?' if masked else str((n>>(3-j))&1),35,c,NUM)
        if op in ('异或','重算','抵消','前两行'):
            dot(x,447,8,G if p*4>=j else DIM)
    for i,n in enumerate(data):label(666,204+i*65,'第'+str(i+1)+'行    '+('?' if k==7 else str(n)),SOFT)
    label(666,399,'按列异或',WHITE)
    card(1390,225,238,'参考值  9',SOFT)
    ok=counts[0]==counts[1]
    card(1390,320,238,'实算值  '+str(counts[1]),G if ok else RED)
    label(1390,405,'校验相同' if ok else '校验不同',G if ok else RED,252,34)
    if k==7:return '此时只给出实算校验和参考值，请判断能否定位出错的行'
    return '列权从左到右为 8、4、2、1   ·   黄框标出相对原始数据发生变化的位'


def roles(k,p,now,counts):
    role,action,result=now
    for j,name in enumerate(['读教材','写草稿','发布讲义']):
        label(900+245*j,148,name,SOFT)
    for i,name in enumerate(['检索','起草','审核']):
        y=220+81*i
        active=role==name
        label(640,y,name+(' · 教师' if i==2 else ''),G if active else SOFT,240)
        if active:dot(540,y,9,G)
        for j,a in enumerate('读写发'):
            x=900+245*j
            allowed=a in ('读','读写','发')[i]
            focus=active and a==action
            c=(G if allowed else RED) if focus else BLUE if allowed else DIM
            box(x-100,y-31,200,62,DEEP,c,10,5 if focus else 2)
            label(x,y,'允许' if allowed else '—',c,170,31)
            if focus:line(x-76,y+24,x-76+152*ease(2*p),y+24,c,4)
    desc={'读':'读教材','写':'写草稿','发':'发布讲义','审':'申请审核角色'}
    note='当前角色    '+('无' if role=='-' else role)
    if action in desc:note+='     /     '+desc[action]+'    →    '+result
    if k==19:note='7 次资源请求 + 1 次选角申请 = 3 次允许 + 5 次拒绝'
    label(1008,466,note,RED if result=='拒绝' else G)
    return '绿点为当前角色   ·   横线表示无授权   ·   助教只能激活检索或起草角色'


def migration(k,p,now,counts):
    sent,dirty,op=now
    sent,dirty=int(sent),int(dirty)
    transfers={'传前':[1,2],'传中':[3,4,5],'传尾':[6,7,8],'重传':[2,5,7],'补传':[5]}
    batch=transfers.get(op,[])
    for j in range(8):
        x=744+101*j
        flag=1<<j
        c=DIM if not sent&flag else Y if dirty&flag else G
        for y,col in [(208,BLUE),(354,c)]:
            box(x-42,y-34,84,68,DEEP,col,9)
            text(x,y,'-' if y==354 and c==DIM else str(j+1),33,col,NUM)
        if j+1 in batch:
            t=max(0,min(1,p*len(batch)-batch.index(j+1)))
            arrow([(x,246),(x,316)],ease(t),G,t)
        if c==Y:label(x,278,'重传',Y,86,29)
    label(582,208,'源端',SOFT,140)
    label(582,354,'目标端',SOFT,140)
    state='源端运行' if k<11 else '源端暂停' if k<14 else '目标端运行'
    label(1008,139,state,G if k<11 or k>=14 else Y,500,32)
    note=f'传页用时  {counts[2]/2:g} 毫秒     /     暂停  {counts[3]/2:g} 毫秒'
    if k==15:note='总历时   6 + 0.5 = 6.5 毫秒，已包含暂停'
    if k==16:note='对照    直接停机    8 ÷ 2 + 0.5 = 4.5 毫秒'
    if k==17:note='预复制多传    12 − 8 = 4 页'
    if k==19:note='总历时增加 2 毫秒    /    暂停缩短 3.5 毫秒'
    label(1008,455,note,G)
    return '每格时间为 0.5 毫秒   ·   绿色为已同步   ·   黄色为过期副本   ·   横线为未传'


def scene(key,k,p,now,counts):
    return {'15p':cleaner,'15q':checksum,'16p':roles,'16q':migration}[key](k,p,now,counts)
