"""Ten-step demonstrations with an indexed data strip below the moving components."""
from functools import lru_cache
import board as b
import deadlock
import paging
import drives
import io_paths
import file_paths
from board import text, line, dot, box, arrow, Y, G, SOFT, RED, DIM, WHITE, BLUE, DEEP, SANS, KAI, NUM, ease, unit
from journeys import icon, CENTERS

DIAGRAMS = {**deadlock.SCENES, **paging.SCENES, **drives.SCENES, **io_paths.SCENES, **file_paths.SCENES}

@lru_cache(maxsize=2048)
def fit(s, width, preferred):
    for size in range(preferred, 25, -1):
        if b.label(s,size,WHITE,SANS).width < width:
            return size
    raise ValueError((s,width))

def strip(title, headers, values, selected=(), note="", warning=False):
    """Each cell pairs its unit or index with the corresponding value."""
    assert len(headers)==len(values)
    tint=RED if warning else G
    text(184,550,title,fit(title,277,37),Y,SANS)
    if note:text(184,611,note,fit(note,277,32),SOFT,SANS)
    width=1190/len(values)
    for i,(name,value) in enumerate(zip(headers,values)):
        x=345+width*(i+.5)
        on=i in selected
        color=tint if on else DIM
        text(x,534,str(name),fit(str(name),width-10,31),color if on else SOFT,SANS)
        box(x-width/2+4,564,width-8,75,("#522832" if warning else "#10443f") if on else DEEP,color,10,3)
        text(x,601,str(value),fit(str(value),width-16,39),WHITE if on else SOFT,SANS)

def move_cursor(old,new,n,p):
    x=345+1190*(old+(new-old)*p+.5)/n
    b.d.polygon([(x-12,663),(x+12,663),(x,644)],fill=Y)

def shared_offset(i,k,p):
    offsets=[0,0,0,0,0,2,2,3,3,4]
    lo,hi={4:(0,2),5:(0,2),6:(2,3),7:(2,3),9:(3,4)}.get(i,(0,0))
    strip("共享偏移",["0","1","2","3","末尾"],list("甲乙丙丁")+["结束"],range(lo,hi),
          "尚未打开" if i==0 else "下一位置 "+str(offsets[i]))
    if k:
        move_cursor(offsets[k-1],offsets[k],5,p)

def timeline(i):
    # Two concurrent jobs on separate cores. Only the merge runs at t=5..6.
    end=[0,0,1,3,3,5,5,6,6,6][i]
    text(179,552,"并行时间线",38,Y,SANS)
    text(179,615,"单位：毫秒",30,SOFT,SANS)
    for j in range(7):
        x=420+j*177
        line(x,544,x,649,DIM,2)
        text(x,520,str(j),30,WHITE,NUM)
    for name,lo,hi,y,c in [("甲",0,3,544,BLUE),("乙",0,5,602,G),("合并",5,6,544,Y)]:
        if lo==0:text(360,y+24,name,34,c,SANS)
        if end>lo:
            x=420+lo*177
            box(x,y,(min(hi,end)-lo)*177,47,c,None,6)
            if end>=hi:text(x+(hi-lo)*88.5,y+23,name+"完成" if lo==0 else name,31,DEEP,SANS)
    line(420+end*177,542,420+end*177,651,Y,4)

WALL=[0,0,1,2,3,3,6,9,10,10]

def quota_used(i):
    return min(3,WALL[i]) if WALL[i]<10 else 0

def cache_zero(i):
    return ["空","空","空","块0","块0","块2","块2","块0","块0","块0"][i]

def detail(key,i,k,p):
    if key=="04f":
        shared_offset(i,k,p)
    elif key=="01f":
        v=[["—","—",5],["—","—",5],["—",5,5],[5,5,5],[6,5,5],[6,6,5],[6,6,5],[6,6,5],[6,6,6],[6,"—",6]][i]
        dirty="1" if 5<=i<=7 else "0" if 2<=i<=8 else "—"
        strip("写回记录",["寄存器","缓存行","脏位","主存"],[v[0],v[1],dirty,v[2]],
              [[],[1],[1],[0],[0],[1,2],[1],[0],[2,3],[3]][i],"脏位 1 待写回")
    elif key=="02f":
        n=[0,0,0,3,3,3,3,8,8,8][i]
        strip("接收缓冲区",list(range(8)),["已收"]*n+["—"]*(8-n),
              range(3 if n==8 else 0,n),f"有效 {n} / 8")
    elif key=="02g":
        strip("服务分派",["请求号","表项 2","表项 3","返回字节数"],
              [2 if i else "—","读取","写入",4 if i>=8 else "—"],
              [3] if i>=8 else [1] if i>=4 else [0] if i else [],"教学编号")
    elif key=="03f":
        strip("请求状态",["接收许可","待处理请求","服务程序"],
              ["关闭" if 1<=i<5 else "开启","有" if 2<=i<=5 else "无","执行中" if 6<=i<=8 else "未执行"],
              [1] if 2<=i<=5 else [2] if 6<=i<=8 else [0],"只跟踪一次")
    elif key=="04g":
        cells=list("甲乙丙丁") if i<5 else ["甲","乙","换行","丙","丁","换行"]
        sent=([0,2,4,4,4,0,6,6,6,6][i])
        taken=[0,0,0,0,4,0,0,2,4,6][i]
        strip("字节顺序",list(range(len(cells))),[c if j<sent else "—" for j,c in enumerate(cells)],
              range(taken),"绿色为已读")
    elif key=="05f":
        timeline(i)
    elif key=="05g":
        strip("取消进度",["收到请求","更新完整","释放互斥锁","处理取消","完成回收"],
              ["完成" if i>=x else "—" for x in [3,5,6,7,9]],
              [j for j,x in enumerate([3,5,6,7,9]) if i==x],"延迟取消")
    elif key=="06f":
        strip("单核调度",["占用处理器","锁的持有者","持锁者优先级"],
              [["低","高","高","低","中","中","低","低","低","高"][i],"高" if i==9 else "无" if i==8 else "低",
               "高" if i in (6,7,9) else "—" if i==8 else "低"],[0] if i<6 else [2],
              "普通互斥锁" if i<6 else "启用继承",i in (4,5))
    elif key=="07f":
        table=[("—",0,"—"),("—",0,"—"),("甲",1,"—"),("甲",1,"0"),("乙",1,"—"),("乙",1,"1"),("甲释放",0,"—"),("乙",1,"—"),("乙",1,"0"),("乙释放",0,"—")]
        who,new,old=table[i]
        strip("原子操作",["本次操作","操作前","操作后","返回旧值"],[who,[0,0,0,0,1,1,1,0,0,1][i],new,old],
              [3] if old!="—" else [2],"旧值 0 成功",old=="1")
    elif key=="07g":
        strip("进入条件",["轮次变量","临界区内","仍在等待"],["乙" if 3<=i<8 else "甲",
              "乙" if i==7 else "甲" if i in (2,9) else "无人","甲" if 4<=i<=7 else "无人"],
              [1,2] if 4<=i<=6 else [0],"严格轮换",4<=i<=6)
    elif key=="14f":
        strip("块号链",["逻辑块 0","逻辑块 1","逻辑块 2","最后表项"],[217 if i>0 else "—",618 if i>=3 else "—",339 if i>=5 else "—","结束" if i>=7 else "—"],
              [0] if i<3 else [1] if i<5 else [3] if i==7 else [2],"余 76 字节" if i>=8 else "每块 512 B")
    elif key=="15f":
        strip("查找路径",["目录中的名字","索引节点号","首块号","第一个字节"],["笔记" if i<8 else "草稿",18 if i>=2 else "—",72 if i>=5 else "—","甲" if i>=7 else "—"],
              [0] if i>=8 or i<2 else [1] if i<5 else [2] if i<7 else [3],"同一文件")
    elif key=="16f":
        n=[0,1,2,3,5,6,7,8,9,9][i]
        strip("访存序号",list(range(1,10)),["映射","映射","一级","映射","映射","二级","映射","映射","数据"],
              range(n),f"已读 {n} 次")
    elif key=="01g":
        strip("缓存内容",["本次请求","行 0","行 1","累计命中"],[
            ["—","定行",0,0,2,2,0,0,"0、1",0][i],cache_zero(i),
            "空" if i<8 else "块1",int(i==9)], [1,2] if i==8 else [3] if i==9 else [1],
            "重放" if i>=8 else "行号取余",i in (4,6))
    elif key=="03g":
        strip("中断栈",["栈底","第二层","栈深","正在执行"],[
            "应用" if 2<=i<9 else "空","低优先级" if i in (5,6) else "空",
            [0,0,1,1,1,2,2,1,1,0][i],["应用","应用","入口","低","低","高","高","低","低","应用"][i]],
            [1] if i in (5,6) else [0] if 2<=i<=8 else [3],"先入后出")
    elif key=="06g":
        times=[0,0,2,3,3,4,4,4,7,7]
        n=times[i]
        strip("运行时间线",[f"{j}~{j+1}" for j in range(7)],list("甲甲甲乙甲甲甲")[:n]+["—"]*(7-n),
              [3] if i in (5,6) else range(n),"单位：毫秒")
        move_cursor(times[max(k-1,0)]-.5,times[k]-.5,7,p)
    elif key=="14g":
        strip("逻辑块号",range(7),[100+j if j<4 and i>=1 else 696+j if j>=4 and i>=2 else "—" for j in range(7)],
              [[],range(4),range(4,7),[5],range(4,7),[5],[5],[3],[3,4],[3,4,5]][i],"下排设备块")
    elif key=="15g":
        strip("目录项",["父目录","名字","缓存记录","文件节点号"],
              ["工作区","笔记","无记录" if i<3 else "负目录项" if i<6 else "更新中" if i==6 else "正目录项",
               27 if i>=7 else "—"],[0,1] if i in (0,4,8) else [2] if i<7 else [2,3],
              "本地目录",i in (3,5))
    elif key=="16g":
        now=WALL[i]
        used=quota_used(i)
        strip("本期用时",["时刻","甲用时","乙用时","总用时","剩余预算"],
              [now,used,used,2*used,6-2*used],[0,4] if i>=4 else [1,2,3],
              "单位：毫秒",4<=i<8)
    else:
        raise ValueError(key)

def table_icon(x,rows,active):
    h=min(68,165//len(rows))
    top=280-len(rows)*h/2
    for j,(s,on) in enumerate(rows):
        c=G if on else BLUE if active else DIM
        box(x-134,top+j*h,268,h-5,"#10443f" if on else DEEP,c,8)
        text(x,top+(j+.5)*h-2,s,fit(s,249,32),WHITE if on else SOFT,SANS)

def component(key,j,shape,x,value,active,p,i):
    if key=="01g" and j==1:
        table_icon(x,[(f"行 0   {cache_zero(i)}",i<8 or i==9),
                      ("行 1   "+("块1" if i>=8 else "空"),i==8)],active)
    elif key=="03g" and j==1:
        table_icon(x,[("低优先级" if i in (5,6) else "空",i in (5,6)),
                      ("应用" if 2<=i<9 else "空",2<=i<9 and i not in (5,6))],active)
    elif key=="03g" and j==2:
        for n,name in enumerate(["高","低"]):
            y=242+76*n
            box(x-106,y-30,212,60,DEEP,BLUE,8)
            text(x-58,y,name,33,WHITE,SANS)
            dot(x+52,y,15,Y if (4<=i<6 if not n else 1<=i<8) else DIM)
    elif key=="14g" and j==1:
        table_icon(x,[("0 起   4 块   100" if i else "第一段",i in (1,7)),
                      ("4 起   3 块   700" if i>=2 else "第二段",i>=2 and i!=7)],active)
    elif key=="15g" and j==1:
        table_icon(x,[("工作区 / 笔记",True),
                      ("尚无记录" if i<3 else "不存在" if i<6 else "更新中" if i==6 else "节点 27",i>=7)],active)
    elif key=="16g" and j==2:
        left=6-2*quota_used(i)
        box(x-127,229,254,94,DEEP,BLUE,12)
        box(x+126,259,12,34,BLUE,None,3)
        for n in range(6):
            box(x-117+40*n,239,34,74,G if n<left else "#343441",None,6)
    elif (key,j) in (("02g",2),("03f",1)):
        # A dispatch table and an interrupt controller are distinct objects.
        label={ "02g":"调用表", "03f":"控制器" }[key]
        box(x-111,217,222,126,"#153349",G if active else BLUE,14)
        text(x,253,label,34,WHITE,SANS)
        if key=="02g":
            text(x,305,"2 读    3 写",29,G if active else SOFT,SANS)
        else:
            for idx in range(5):
                dot(x-75+idx*38,305,10,Y if idx==2 and value in ("已挂起","已选中") else DIM)
    else:
        icon(shape,x,280,value,active,p)

def state_text(x,value,color):
    if "↵" not in value:
        text(x,424,value,fit(value,362,38),color,SANS)
        return
    # The CJK face has no return-arrow glyph. Draw that symbol on its own.
    for i,c in enumerate(value):
        pos=x+(i-(len(value)-1)/2)*49
        if c=="↵":
            line(pos+14,411,pos+14,431,Y,4)
            line(pos+14,431,pos-14,431,Y,4)
            for dy in (-9,9):line(pos-14,431,pos-4,431+dy,Y,4)
        else:text(pos,424,c,38,color,SANS)

def draw(key,item,k,p,progress,poster):
    from focus import SCENES
    from pv_scenes import LABS
    caption=item['steps'][k][1]
    text(128,54,"第 "+str(item["number"])+" 章",35,SOFT,SANS)
    title=item['title']
    text(800,54,title,fit(title,1080,51),WHITE,SANS)
    stage=item["topic"] if poster else item["sections"][k//2]
    text(1458,54,stage,fit(stage,240,36),G,SANS)
    line(56,104,1544,104,DIM,2)
    if not poster:line(56,104,56+1488*progress,104,G,4)
    if key in DIAGRAMS:
        tag,color=DIAGRAMS[key](key,k,p)
    elif key in LABS:
        shown=k if p>=.77 or k==0 else k-1
        tag,color=LABS[key](k,shown,p,item)
    elif key in SCENES:
        t=ease((p-.12)/.54)
        shown=k if t==1 or k==0 or (key=="07i" and k==5) else k-1
        tag,color=SCENES[key](k,shown,t,p,item)
    else:
        route,_,_,values=item["steps"][k]
        shown,t,tag,color=components(key,item,k,p,poster,route,values)
    if "cells" in item:
        row=item["cells"][shown]
        chosen=[j for j,v in enumerate(row) if v[0] in "+!"]
        warning=any(v.startswith("!") for v in row)
        note="上一步结束时" if (key in SCENES or key in LABS) and shown!=k else "重点观察" if warning else "当前状态"
        headers=["D","已写结果","已获许可","主线程"] if key=="05h" else item["headers"]
        strip(item["topic"],headers,[v[1:] if v[0] in "+!" else v for v in row],
              chosen,note,warning)
    elif key not in DIAGRAMS:
        detail(key,shown,k,t)
    text(800,698,caption,fit(caption,1108,43),WHITE,SANS,p=1 if poster else unit(.1+p*4))
    text(144,698,tag,31,color,SANS)
    if not poster:
        count=len(item["steps"])
        text(1455,698,f"{k+1:02} / {count:02}",30,SOFT,NUM)
        for j in range(count):
            x=800+(j-(count-1)/2)*90
            if j<count-1:line(x,751,x+90,751,G if j<k else DIM,3)
            dot(x,751,10 if j==k else 6,Y if j==k else G if j<k else DIM)
    else:
        text(800,821,"   /   ".join(item["sections"]),39,SOFT)


def components(key,item,k,p,poster,route,values):
    source=int(route[0])-1
    dest=int(route[1])-1 if len(route)>1 else source
    data=route.endswith("d")
    color=G if data else Y
    end=.58 if source!=dest else .35
    ready=poster or not k or p>=end
    t=ease((p-.10)/(end-.10))
    shown=k if ready else k-1
    previous=item["steps"][max(k-1,0)][3]
    for j,(name,shape,x) in enumerate(zip(item["objects"],item["icons"],CENTERS)):
        text(x,149,name,fit(name,454,39),WHITE,SANS)
        value=values[j] if ready else previous[j]
        active=j==(dest if ready else source)
        component(key,j,shape,x,value,active,p,shown)
        changed=ready and previous[j]!=value
        edge=G if changed else color if active else DIM
        box(x-190,387,380,74,"#103e40" if changed else DEEP,edge,14)
        state_text(x,value,edge if active or changed else SOFT)
    if source!=dest:
        a,z=CENTERS[source],CENTERS[dest]
        d=1 if z>a else -1
        path=[(a+d*150,278),(z-d*150,278)] if abs(dest-source)==1 else [(a,468),(a,490),(z,490),(z,468)]
        arrow(path,min(1,t*1.9),color,t if 0<t<1 else 0)
    elif not poster:
        b.ring(CENTERS[source],280,155,99,unit((p-.05)*3))
    tag="数据流" if data else "控制流" if source!=dest else "看状态"
    return shown,t,tag,color
