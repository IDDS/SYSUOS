"""Animate a ten-step trace. The current row is committed when the signal arrives."""
from math import cos, sin, pi
import board as b
from board import box, line, dot, text, arrow, Y, G, WHITE, SOFT, BLUE, RED, DIM, DEEP, SANS, NUM, ease, unit

CENTERS = (264, 800, 1336)


def icon(kind, x, y, state, active, p):
    color = G if active else BLUE
    if kind == "byte":
        value={"写入1":1,"写入2":2}.get(state)
        for j in range(8):
            bit=None if value is None else (value>>(7-j))&1
            cx=x-126+36*j
            box(cx-16,y-29,32,58,"#125044" if bit else DEEP,G if bit else DIM,5)
            if bit is not None:text(cx,y,str(bit),27,G if bit else WHITE,NUM)
        text(x-126,y+56,"128",21,SOFT,NUM)
        text(x+90,y+56,"2",21,Y,NUM)
        text(x+126,y+56,"1",21,SOFT,NUM)
    elif kind in ("bytes","jobs"):
        if state=="未创建":
            text(x,y,"尚无副本",35,DIM,SANS)
            return
        for j,c in enumerate(state):
            cx=x+(j-(len(state)-1)/2)*55
            box(cx-24,y-39,48,78,"#14433e" if c!="-" else DEEP,G if c!="-" else DIM,7)
            if c!="-":text(cx,y,c,33,WHITE,SANS)
    elif kind == "level":
        for dy,label in [(-52,"1"),(52,"0")]:
            line(x-106,y+dy,x+127,y+dy,DIM,2)
            text(x-127,y+dy,label,26,SOFT,NUM)
        dy=-52 if state=="高电平" else 52
        line(x-105,y+52,x-60,y+52,Y,6)
        line(x-60,y+52,x-60,y+dy,Y,6)
        line(x-60,y+dy,x+118,y+dy,Y,6)
        dot(x+118,y+dy,10,G)
    elif kind == "controller":
        box(x-118,y-67,236,134,"#14354b",color,14)
        for j in range(3):
            row=y-39+39*j
            dot(x-91,row,8,G if active and p>j/3 else Y)
            line(x-68,row,x+88,row,DIM,6)
            dot(x-68+156*(p if active else .5),row,7,color)
    elif kind == "barber":
        box(x-69,y-44,138,66,"#283f57",BLUE,16)
        box(x-85,y+12,170,26,"#275369",BLUE,10)
        line(x,y+39,x,y+75,WHITE,12)
        line(x-60,y+76,x+60,y+76,WHITE,8)
        if state!="准备接甲":
            dot(x,y-56,31,Y)
            box(x-41,y-22,82,52,"#145442",G,15)
            if state=="甲在理发":text(x,y+4,"甲",33,WHITE,SANS)
        else:
            text(x,y-9,"空",32,G,SANS)
    elif kind == "process":
        box(x-98,y-77,196,154,DEEP,color,15)
        for j in range(3):
            row=y-48+48*j
            box(x-75,row-19,150,38,"#174453",DIM,5)
            if state!="待创建":text(x,row,("代码","数据","栈")[j],27,WHITE,SANS)
    elif kind == "offset":
        for j in range(5):
            cx=x-104+j*52
            edge=G if j==int(state[-1]) else DIM
            box(cx-23,y-28,46,56,DEEP,edge,6)
            text(cx,y,str(j),32,edge,NUM)
            if edge==G:
                line(cx,y-72,cx,y-48,Y,5)
                b.d.polygon([(cx-12,y-49),(cx+12,y-49),(cx,y-33)],fill=Y)
    elif kind == "translation":
        box(x-129,y-60,258,120,DEEP,color,9)
        text(x,y-30,"虚页 5",31,WHITE,SANS)
        line(x-125,y,x+125,y,DIM,3)
        invalid=state=="已取消映射"
        text(x,y+29,"无映射" if invalid else "页框 3",31,RED if invalid else G,SANS)
    elif kind == "seats":
        free=int(state[-1])
        for j in range(2):
            cx=x-67+134*j
            edge=G if j>=2-free else DIM
            box(cx-47,y-57,94,80,DEEP,edge,14)
            box(cx-54,y+19,108,18,edge,edge,6)
            for side in (-1,1):line(cx+side*40,y+36,cx+side*40,y+69,edge,8)
            text(cx,y-15,"可用" if edge==G else "占用",28,edge,SANS)
    elif kind == "clock":
        dot(x,y,86,color);dot(x,y,80,DEEP)
        for j in range(12):
            a=j*pi/6
            dot(x+68*sin(a),y-68*cos(a),4,WHITE)
        simulated=state.startswith("时刻")
        a=int(state[2:])*pi/6 if simulated else (p if active else 1)*pi*.67
        line(x,y,x+55*sin(a),y-55*cos(a),Y,7)
        if not simulated:line(x,y,x-32,y-16,WHITE,8)
        dot(x,y,8,G)
    elif kind == "barrier":
        n={"目标3人":0,"到达1人":1,"到达2人":2}.get(state,3)
        for j in range(3):
            row=y-52+52*j
            line(x-124,row,x+126,row,DIM,3)
            dot(x+(-5 if j<n else -96) if n<3 else x+90,row,16,G if j<n else BLUE)
        rise=1 if n==3 else 0
        line(x+32,y+82,x+32+rise*92,y+82-(1-rise)*164,Y,10)
        dot(x+32,y+82,11,WHITE)
    elif kind == "bitmap":
        for j in range(4):
            cx=x-96+j*64
            last=j==3
            edge=Y if last else DIM
            text(cx,y-51,str(j+4),27,edge,NUM)
            box(cx-27,y-28,54,62,DEEP,edge,6)
            text(cx,y+3,"0" if last and state!="块7已用" else "1",36,edge,NUM)
        text(x,y+68,"0 空闲   1 已用",27,SOFT,SANS)
    elif kind == "ledger":
        for j in range(3):
            row=y-54+54*j
            box(x-115,row-21,230,42,"#1c3b51",color,8)
            for col in range(4):
                dot(x-83+col*53,row,9,G if col<=j else DIM)
    elif kind == "mirror":
        for j in range(2):
            dx=x-63+126*j
            lost=state=="两份均丢失" or j==0 and state in ("乙盘可读","丁盘可读")
            box(dx-51,y-68,102,136,DEEP,RED if lost else color,8)
            dot(dx,y-11,38,DIM);dot(dx,y-11,13,DEEP)
            line(dx-32,y+42,dx+32,y+42,G,6)
            if lost:
                for side in [-1,1]:line(dx-39,y+side*50,dx+39,y-side*50,RED,8)
    elif kind == "platter":
        for r in (86,70,54,38,22):
            dot(x,y,r,DIM);dot(x,y,r-3,DEEP)
        dot(x,y,11,WHITE)
        angle=270 if state=="到达磁头" else 180
        if active and state=="还差四分之一":
            angle+=90*ease(unit((p-.1)/.59))
        b.d.arc((x-70,y-70,x+70,y+70),angle-11,angle+11,G,17)
        b.d.polygon([(x-13,y-95),(x+13,y-95),(x,y-70)],fill=Y)
        b.d.arc((x-108,y-85,x+108,y+85),305,360,WHITE,4)
        b.d.polygon([(x+99,y-1),(x+117,y-1),(x+108,y+14)],fill=WHITE)
    elif kind == "ranges":
        for j in range(6):
            cx=x-110+j*44
            used=state!="待接收" and not (state=="40到43" and j>=4 or state=="若从45开始" and j==4)
            edge=(G if j<4 or state=="合为一条" else Y) if used else DIM
            box(cx-20,y-32,40,64,DEEP,edge,5)
            text(cx,y,str(40+j),24,edge,NUM)
    elif kind == "hdd":
        box(x-100,y-86,200,172,"#18374b",BLUE,14)
        for r in [72,62,50,38,26]:
            dot(x-16,y,r,DIM);dot(x-16,y,r-3,DEEP)
        dot(x-16,y,12,WHITE)
        tip={"起点50":39,"50到80":22,"80到99":9,"99到20":58,"80到20":58}.get(state,39)
        line(x+78,y+63,x-16+tip,y,WHITE,10)
        dot(x+78,y+63,12,BLUE);dot(x-16+tip,y,9,Y)
    elif kind == "track":
        line(x-117,y,x+117,y,color,6)
        for j in range(6):line(x-115+j*46,y-19,x-115+j*46,y+19,color,5)
        dot(x+(-69 if x<800 else 69),y,16,G if active else Y)
    elif kind == "directory":
        box(x-99,y-64,89,48,"#ca9145",Y,7)
        box(x-99,y-43,198,114,"#bc843a",Y,8)
        for j in range(3):line(x-62,y-18+j*32,x+58,y-18+j*32,WHITE,6)
    elif kind == "disk":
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
    elif kind in ("queue","queue4"):
        count=4 if kind=="queue4" else 3
        for i in range(count):
            cx=x+(i-(count-1)/2)*(67 if count==4 else 81)
            if count==4:box(cx-30,y-41,60,82,DEEP,color,10)
            else:box(x-114+i*81,y-41,67,82,DEEP,color,10)
            if i < len(state) and state[i] in "甲乙丙丁123456789":
                text(cx,y,state[i],40,WHITE,SANS)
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
        if shape=="platter":
            icon(shape,x,398,value,k==4,p)
        else:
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
        count=len(item["steps"])
        for j in range(count):
            x=800+(j-(count-1)/2)*90
            if j<count-1:line(x,751,x+90,751,G if j<k else DIM,3)
            dot(x,751,10 if j==k else 6,Y if j==k else G if j<k else DIM)
        text(1460,696,f"{k+1:02} / {count}",26,SOFT,NUM)
        text(144,696,"数据流" if data else "控制流" if source!=dest else "看状态",31,color,SANS)
