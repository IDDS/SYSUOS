"""Animated memory experiments. Each row is a completed snapshot of the teaching model."""
from board import text, line, dot, box, arrow, Y, G, SOFT, RED, DIM, WHITE, BLUE, DEEP, SANS, NUM, ease
from details import fit

def label(x,y,s,tint=WHITE,size=34,w=620):
    text(x,y,s,fit(s,w,size),tint,SANS)

def tile(x,y,w,h,s,tint=WHITE,on=False):
    box(x-w/2,y-h/2,w,h,"#155149" if on else DEEP,tint,10,4 if on else 2)
    label(x,y,s,tint,36,w-10)

def array(now,before,p,counts):
    order,n,cap=now
    n,cap=int(n),int(cap)
    start=int(before[1]) if before[2]==now[2] and before[0]==order else 0
    pos=start+int((n-start)*ease(p*1.2))
    stamps,cache=[],[]
    def cell(i):
        r,c=divmod(i,4)
        return (r,c) if order=="行" else (c,r)
    colors=[BLUE,G,Y,"#DCB5FF"]
    for i in range(pos):
        page=cell(i)[0]
        stamps.append(page in cache)
        if page in cache:cache.remove(page)
        cache.insert(0,page)
        cache=cache[:cap]
    label(742,151,"按"+order+"访问   /   每行一页",WHITE,32)
    for i in range(16):
        row,col=cell(i)
        x,y=610+102*col,221+70*row
        if col==0:label(515,y,"页"+str(row+1),colors[row],27)
        tile(x,y,88,57,str(i+1) if i<pos else "·",colors[row] if i<pos or not n else DIM,i==pos-1)
        if i==pos-1:dot(x+31,y-17,6,Y)
    label(1270,151,"快表   /   最近使用在上",SOFT,31)
    for j in range(cap):
        s="页 "+str(cache[j]+1)+" 的翻译" if j<len(cache) else "空"
        tile(1270,220+j*68,343,57,s,colors[cache[j]] if j<len(cache) else DIM,j==0 and bool(cache))
    counts[:]=[pos,sum(stamps),pos-sum(stamps),0]
    if pos:
        y=221+cell(pos-1)[0]*70
        arrow([(973,y),(1035,y),(1035,220),(1085,220)] if y!=220 else [(973,y),(1085,y)],ease(p*4),G if stamps[-1] else Y)
    return "格内数字为访问次序   ·   "+("尚未访问" if not pos else "最近一次"+("命中" if stamps[-1] else "未命中")+"   /   已访问 "+str(pos)+" 格")

def tables(now,before,p):
    mode,n,active=now
    n=int(n)
    if mode in ("空","统计"):
        for i,(x,w,h,s) in enumerate(((655,295,"目录索引","高 5 位"),(970,295,"叶表索引","中 5 位"),(1320,369,"页内偏移","低 6 位"))):
            label(x,155,h,SOFT,31)
            tile(x,228,w,78,s,[Y,G,BLUE][i],active in ("目录","叶","偏移") and ("目录","叶","偏移")[i]==active)
        if mode=="统计":
            for i in range(32):
                x=532+61*(i%16)
                y=338+58*(i//16)
                box(x-23,y-22,46,44,"#186451" if i<n else DEEP,G if i<n else DIM,5)
                text(x,y,str(i),24,WHITE,NUM)
            label(1008,470,f"已使用 {n} 个分支    /    共 {n+1} 张表页",G)
        else:
            label(1010,349,"单级表    1024 项 × 2 字节 = 2048 字节" if active=="比较" else "每张表页    64 字节 ÷ 2 字节 = 32 项",G)
            label(1010,436,"两级表    根目录 1 页 + 已分配的叶表" if active=="比较" else "根目录 32 项   ×   每张叶表 32 项",SOFT)
    else:
        label(628,144,"目录项",SOFT,31)
        label(1168,144,"叶表项 0 至 3   /   每张共 32 项",SOFT,31)
        for i in range(4):
            y=208+i*76
            used=i<(1 if mode=="集中" else 4 if mode=="撤销" else n)
            tile(628,y,180,58,str(i),Y if used else DIM)
            if not used:continue
            arrow([(733,y),(887,y)],ease(2*p) if before!=now and i==int(active)//32 else 1,G)
            for j in range(4):
                vpn=32*i+j
                on=j<n if mode=="集中" else j==0 and i<n
                tile(975+j*142,y,132,54,"页"+str(vpn) if on else "空",G if on else DIM,on and vpn==int(active))
            label(1495,y,"…",SOFT)
    return "两级页表开销 = （1 + 已分配的叶表页数）× 64 字节"

def writeback(k,now,p):
    frame,disk,mapping=now
    label(665,158,"文件后备副本",SOFT)
    label(1097,158,"可复用页框",SOFT)
    label(1424,158,"有效映射",SOFT)
    for i,v in enumerate(("甲  "+disk,"乙  4")):
        tile(667,252+116*i,232,81,v,Y if i==0 else BLUE)
    dirty=frame=="A9" and disk=="7"
    tile(1097,310,244,124,{"A7":"甲  7","A9":"甲  9","B4":"乙  4","装入":"读入中"}[frame],Y if dirty else G,True)
    tile(1424,310,203,86,{"A":"甲","B":"乙","无":"无"}[mapping],SOFT if mapping=="无" else G)
    if mapping!="无":arrow([(1312,310),(1236,310)],1,G,p)
    if k in (8,9):arrow([(960,292),(800,252)],ease(p*2),Y,p)
    if k in (10,11,18):arrow([(800,368),(960,343)],ease(p*2),BLUE,p)
    s="脏页" if dirty else "尚未完成" if frame=="装入" else "干净页"
    label(1097,419,s,Y if dirty else G,33)
    label(1424,419,"暂停访问" if mapping=="无" else "映射有效",SOFT,29)
    return ["甲的唯一新值仍在内存","写回请求在途","后备副本已更新","读请求在途","数据就绪，尚未映射"][k-7] if 7<=k<=11 else "数据页传输和指令完成分别计数"

def replacement(now,before,p,count):
    seq="12314213"
    for i,num in enumerate(seq):
        tint=G if i<count else Y if i==count else DIM
        if count==4 and now[2]=="未来" and i>4:tint=BLUE
        tile(614+i*117,182,94,70,num,tint,i==count-1)
    label(1008,250,"黄色为下一次访问" if count<8 else "访问结束",SOFT,27)
    for row,name in enumerate(["LRU","最优"]):
        y=323+100*row
        label(620,y,name,BLUE if row==0 else G,38)
        for i,num in enumerate(now[row]):
            changed=num!=before[row][i]
            tile(829+155*i,y,128,76,num if num!="-" else "空",Y if changed else WHITE if num!="-" else DIM,changed)
            if changed:dot(829+i*155-47+94*ease(p*2),y+38,6,Y)
        if count:
            hit=seq[count-1] in before[row] and now[row]==before[row]
            tag="缺页" if now[row]!=before[row] else "命中" if hit and now[2] in ("命中","差一") else ""
            if tag:label(1352,y,tag,G if hit else Y)
    return {"历史":"LRU 看过去   ·   比较各页上次访问的位置","未来":"最优策略看未来   ·   比较各页下一次访问的位置","下界":"首次访问 4 次 + 至少 1 次重新调入","最优":"下界为 5 次，最优策略恰好达到","复盘":"课后重算    1   2   3   1   4   3   1   2"}.get(now[2],"上排看过去，下排知道完整序列")

def scene(key,k,now,before,p,counts):
    if key=="09p":return array(now,before,p,counts)
    if key=="09q":return tables(now,before,p)
    if key=="10p":return writeback(k,now,p)
    if key=="10q":return replacement(now,before,p,counts[0])
    raise ValueError(key)
