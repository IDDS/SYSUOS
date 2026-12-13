"""Animate a ten-step trace. The current row is committed when the signal arrives."""
from math import sin, pi
import board as b
from board import box, line, dot, text, arrow, Y, G, WHITE, SOFT, BLUE, RED, DIM, DEEP, SANS, NUM, ease, unit

CENTERS = (264, 800, 1336)


def icon(kind, x, y, state, active, p):
    color = G if active else BLUE
    if kind == "disk":
        b.disk(x, y)
    elif kind == "file":
        b.folder(x, y)
    elif kind == "kernel":
        b.kernel(x, y)
    elif kind == "cpu":
        for j in range(-3,4):
            for d in (-1,1):
                line(x+22*j,y+d*73,x+22*j,y+d*91,Y,7)
                line(x+d*89,y+j*19,x+d*108,y+j*19,Y,7)
        box(x-92,y-74,184,148,"#264967",BLUE,12)
        box(x-74,y-58,148,116,DEEP,color,8)
        text(x,y-11,"CPU",44,WHITE,NUM)
        for j in range(6):
            dot(x-50+20*j,y+33,5,color if active and j<=p*6 else DIM)
    elif kind == "ram":
        box(x-133,y-54,266,108,"#14433e",color,7)
        for i in range(4):
            box(x-119+i*62,y-39,52,65,DEEP,color if active and i<=p*4 else DIM,5)
        for i in range(22):
            if i!=10:line(x-116+11*i,y+38,x-116+11*i,y+53,Y,6)
    elif kind == "lock":
        b.d.arc((x-46,y-79,x+46,y+32),180,360,WHITE,12)
        line(x-40,y-27,x-40,y+7,WHITE,11)
        if not any(z in state for z in ("空闲","释放","可用","开放")):
            line(x+40,y-27,x+40,y+7,WHITE,11)
        box(x-74,y-7,148,94,Y,WHITE,14)
        dot(x,y+28,14,DEEP)
        line(x,y+28,x,y+62,DEEP,11)
    elif kind == "queue":
        for i in range(3):
            box(x-114+i*81,y-41,67,82,DEEP,color,10)
            if i < len(state) and state[i] in "甲乙丙丁123456789":
                text(x-80+i*81,y,state[i],40,WHITE,SANS)
    elif kind == "app":
        box(x-124,y-76,248,152,"#143149",color,12)
        line(x-124,y-32,x+124,y-32,color,3)
        for i,c in enumerate((RED,Y,G)):dot(x-99+i*23,y-54,6,c)
        text(x-82,y+18,">",40,color,NUM)
        for j in range(3):
            line(x-48,y+1+20*j,x+91-22*j,y+1+20*j,WHITE if active and p*3>j else DIM,6)
    else:
        raise ValueError(kind)


def draw(item,k,p,poster=False):
    route,caption,_,values=item["steps"][k]
    previous=item["steps"][max(k-1,0)][3]
    source=int(route[0])-1
    dest=int(route[1])-1 if len(route)>1 else source
    data=route.endswith("d")
    color=G if data else Y
    t=ease(unit((p-.14)/.55))
    arrived=poster or k==0 or p>=(.69 if dest!=source else .32)
    for i,(name,shape,x) in enumerate(zip(item["objects"],item["icons"],CENTERS)):
        value=values[i] if arrived else previous[i]
        selected=i==(dest if arrived else source)
        text(x,267,name,40,WHITE,SANS)
        icon(shape,x,398,value,selected,p)
        changed=arrived and value!=previous[i]
        edge=G if changed else color if selected else DIM
        box(x-186,519,372,82,"#103e40" if changed else DEEP,edge,16)
        assert b.label(value,39,WHITE,SANS).width<358
        text(x,561,value,39,edge if changed or selected else SOFT,SANS)
    if source!=dest:
        a,z=CENTERS[source],CENTERS[dest]
        direction=1 if z>a else -1
        if abs(source-dest)==1:
            points=[(a+direction*150,396),(z-direction*150,396)]
        else:
            points=[(a,612),(a,642),(z,642),(z,612)]
        arrow(points,min(1,t*1.85),color,t if 0<t<1 else 0)
    elif not poster:
        b.ring(CENTERS[source],398,162,106,unit((p-.05)*2))
    text(800,696,caption,46,WHITE,p=1 if poster else unit(.03+p*4))
    if not poster:
        for j in range(10):
            x=395+j*90
            if j<9:line(x,751,x+90,751,G if j<k else DIM,3)
            dot(x,751,10 if j==k else 6,Y if j==k else G if j<k else DIM)
        text(1460,696,f"{k+1:02} / 10",26,SOFT,NUM)
        text(144,696,"数据流" if data else "控制流" if source!=dest else "看状态",31,color,SANS)
