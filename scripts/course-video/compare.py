"""Two aligned tracks for worked examples. Cell order is time, address or queue order."""
import board as b
from board import text, box, line, dot, WHITE, DIM, SOFT, BLUE, G, RED, Y, SANS, NUM, unit, ease

COLORS={"+":(G,"#10423e"),"!":(RED,"#502832"),"*":(Y,"#493922")}


def fit(s,limit,size,face=SANS):
    while size>24 and b.label(s,size,WHITE,face).width>limit:
        size-=2
    assert b.label(s,size,WHITE,face).width<=limit,s
    return size


def draw(item,k,p,poster):
    _,caption,_,states=item["steps"][k]
    prior=item["steps"][max(0,k-1)][3]
    width=max(len(r) for step in item["steps"] for r in step[3])
    stride=min(228,1180/width)
    start=340
    if not poster:
        text(1420,51,f"{k+1} / 8",31,SOFT,NUM)
    for i,(name,values) in enumerate(zip(item["lanes"],states)):
        y=337+193*i
        color=BLUE if i==0 else G
        box(61,y-76,1478,153,"#102c3d","#345563",20,2)
        line(87,y-38,87,y+38,color,6)
        text(206,y,name,fit(name,208,38),WHITE,SANS)
        prev=prior[i]
        changes=[j for j in range(max(len(prev),len(values))) if values[j:j+1]!=prev[j:j+1]]
        for j in range(max(len(prev),len(values))):
            x=start+stride*(j+.5)
            changed=j in changes
            phase=1 if poster or not changed else ease((p-.12-.39*changes.index(j)/max(1,len(changes)-1))/.32)
            seq=values if phase>=.5 else prev
            if j>=len(seq):continue
            raw=seq[j]
            tint,fill=COLORS.get(raw[:1],(color,"#17384b"))
            value=raw[1:] if raw[:1] in COLORS else raw
            if value==".":
                tint,fill=DIM,"#0a2030"
            w=stride-12
            dy=round(14*(1-abs(2*phase-1)))
            box(x-w/2,y-43-dy,w,86,fill,tint,12,3)
            if value!=".":
                text(x,y-dy,value,fit(value,w-9,44),WHITE,SANS)
            else:
                line(x-10,y,x+10,y,DIM,3)
            if changed and .04<phase<.99:
                b.arrow([(x,y+72),(x,y+48)],1,Y)
        if not changes and not poster:
            line(start,y+59,start+stride*len(values)*ease(p),y+59,color,2)
    text(800,688,caption,fit(caption,1450,48),WHITE,SANS,p=1 if poster else unit(.08+p*3.6))
    if not poster:
        for j in range(8):
            x=450+100*j
            if j<7:line(x,746,x+100,746,G if j<k else DIM,3)
            dot(x,746,9 if j==k else 5,Y if j==k else G if j<k else DIM)
