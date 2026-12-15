"""Animated walkthrough of one x86-64 Linux run. Trace excerpts omit unrelated calls and arguments."""
import board as b
from board import text,line,dot,box,arrow,WHITE,G,BLUE,Y,RED,DIM,DEEP,SOFT,SANS,NUM,KAI,unit,ease

# Each row is one narrated cue. The middle field is the concurrently highlighted line.
SCENES = [
("终端",0,["bash-5.2$ ./hello","Hello World!","bash-5.2$"]),
("hello.c",2,['#include <stdio.h>','int main(void) {','    puts("Hello World!");','    return 0;','}']),
("编译过程",2,["gcc -E hello.c -o hello.i","gcc -S hello.i -o hello.s","gcc -c hello.s -o hello.o"]),
("链接",0,["gcc hello.o -o hello","hello    ELF 64-bit PIE","libc.so.6"]),
("当前目录",1,["./","  hello","  hello.c","  hello.o"]),
("readelf · 文件偏移",1,["LOAD    0x0000    R","LOAD    0x1000    R E","LOAD    0x2000    R","LOAD    0x2db8    RW"]),
("readelf -h / -sW",1,["Type: DYN (PIE)","Entry:   0x1060","_start   0x1060","main     0x1149"]),
("objdump -d hello",2,["1151  lea   ...,%rax","1158  mov   %rax,%rdi","115b  call  1050 <puts@plt>","1160  mov   $0x0,%eax"]),
("交互终端",0,["bash-5.2$ ./hello"]),
("strace · 父进程 1616966",1,["clone(... | SIGCHLD, ...)","    = 1616967"]),
("继承的描述符",1,["0   stdin","1   stdout","2   stderr"]),
("strace · 前台作业",2,["ioctl(255, TIOCSPGRP,","      [1616967])","wait4(-1, <unfinished ...>"]),
("strace · 子进程 1616967",0,['execve("./hello",','       ["./hello"], ...)','    = 0']),
("内核装入过程",1,["./hello","ELF   7f 45 4c 46","EM_X86_64"]),
("程序段权限",1,["R E     .text","R       .rodata","RW      .data","RW      .bss"]),
("readelf -lW hello",1,["INTERP","/lib64/ld-linux-x86-64.so.2","argv[0] = ./hello"]),
("strace · 动态链接器",3,['openat(..., "/etc/ld.so.cache",','       O_RDONLY|O_CLOEXEC) = 3','close(3) = 0','openat(..., ".../libc.so.6",','       O_RDONLY|O_CLOEXEC) = 3']),
("strace · 子进程",3,[r'read(3, "\177ELF"..., ...)',"mmap(NULL, 2170256,","     PROT_READ, ..., 3, 0)","  = 0x725f3f200000"]),
("strace · 节选",1,["close(3) = 0","mprotect(0x725f3f3ff000,","         16384, PROT_READ)","    = 0"]),
("用户态启动路径",2,["ld-linux-x86-64.so.2","_start","__libc_start_main","main"]),
("取指示意",0,["RIP = base + 0x1149","TLB hit","access: execute"]),
("快表未命中示意",1,["TLB miss","page table: present","execute: allowed"]),
("缺页分支示意",1,["page not present","page cache: hit","install PTE"]),
("需要设备读入的分支",1,["page cache: miss","submit I/O","map page","retry instruction"]),
("用户态 · 调用 puts",1,["1158  mov  %rax,%rdi","115b  call 1050 <puts@plt>",'puts("Hello World!");']),
("strace · 标准输出",0,[r'write(1, "Hello World!\n", 13)','fd = 1','count = 13']),
("Linux x86-64 · 调用约定",0,["RAX = 1     SYS_write","RDI = 1     fd","RSI = buf   address","RDX = 13    count","syscall"]),
("strace · 实测返回值",1,[r'write(1, "Hello World!\n", 13)','    = 13']),
("伪终端 · 数据方向",0,["write(1, buf, 13)","/dev/pts/N","PTY slave"]),
("终端行规程示意",1,[r'last byte: 0A   \n',r'ONLCR + OPOST',r'0D 0A         \r\n']),
("图形终端示意",1,["terminal emulator","Hello World!"]),
("输出的字节",0,[r'"Hello World!\n"',"12 + 1 = 13",r"00   C string terminator"]),
("用户态 · 返回值",1,["1160  mov   $0x0,%eax","1166  ret","return 0;"]),
("strace · 子进程",0,["exit_group(0) = ?","+++ exited with 0 +++"]),
("子进程 1616967",2,["release memory","close files","status = 0"]),
("strace · 父进程 1616966",0,["<... wait4 resumed>","WIFEXITED(s)","WEXITSTATUS(s) == 0","    = 1616967","ioctl(255,TIOCSPGRP,","      [1616966]) = 0"]),
("单核调度示例",0,["A    ./hello","B    ./hello","1 logical CPU"]),
("一次可能的切换",1,["A    save registers","B    restore registers","B    running"]),
("两次独立输出",0,["B    Hello World!","A    Hello World!"]),
("交互终端 · 回到起点",2,["bash-5.2$ ./hello","Hello World!","bash-5.2$"]),
]

# The arrows describe one observed path, or the conditional branch named in the heading.
PATHS=[
("源文件","磁盘上的程序","屏幕上的文字"),("主函数","标准库函数","换行符"),
("预处理","编译","汇编"),("目标文件","链接器","可执行文件"),
("目录项","索引节点","文件数据块"),("文件偏移","装入段","访问权限"),
("装载基址","加上入口偏移","启动地址"),("字符串地址","参数寄存器","函数入口"),
("终端模拟器","伪终端","命令解释器"),("父进程 1616966","创建子进程","子进程 1616967"),
("父进程的表项","子进程的表项","同一终端"),("移交前台","父进程等待","子进程继续"),
("旧的程序映像","替换地址空间","同一进程号"),("解析路径","检查执行权限","识别文件头"),
("代码段","只读数据","可写数据"),("内核准备栈","装入解释器","进入用户态"),
("打开缓存","关闭描述符 3","打开共享库"),("文件描述符 3","建立虚拟映射","返回起始地址"),
("关闭文件描述符","原有映射保留","调整页权限"),("动态链接器","程序启动入口","调用主函数"),
("虚拟地址","快表命中","物理地址"),("快表未命中","硬件查页表","取得有效翻译"),
("缺页异常","命中页缓存","建立页表项"),("进程等待","设备读入内存","恢复并重试"),
("参数指向字符串","复制字符","追加换行"),("文件描述符","缓冲区地址","写入长度"),
("填写寄存器","系统调用指令","进入内核"),("查描述符表","终端接收数据","返回用户态"),
("标准输出","伪终端从端","伪终端主端"),("终端输出处理","主端读取","解释换行"),
("字符网格","绘制字形","窗口显示"),("十二个字符","一个换行","十三个字节"),
("写调用返回","主函数返回","运行库接手"),("退出回调","刷新缓冲区","终止线程组"),
("释放映射","关闭描述符","保留退出状态"),("回收子进程","恢复前台进程组","显示提示符"),
("进程甲","进程乙","单个逻辑核"),("保存甲的现场","恢复乙的现场","乙继续运行"),
("乙先写入","甲恢复执行","甲再写入"),("装入程序","执行并输出","完成回收")]
HINTS=[
"实验环境    Linux · x86-64 · Bash · 动态链接","puts 在字符串后追加一个换行","hello.c      →      hello.i      →      hello.s      →      hello.o","链接完成时，磁盘上已经有了 hello",
"文件可以留在磁盘上，运行时才需要进程","R  可读       W  可写       E  可执行","本次构建    _start 在 0x1060，main 在 0x1149","字符串位于相对地址 0x2004",
"点和斜杠指定当前目录","父进程取得子进程号，子进程从创建调用返回零","1 号描述符指向标准输出","wait4 暂停等待，稍后将从这里返回",
"成功的 execve 不会回到旧程序的下一条指令","开头四个字节标识 ELF 格式","建立映射时，无需一次读完所有页面","此时主函数还没有开始执行",
"同一个编号先后指向两个不同的文件","地址由本次运行决定，换一次运行可能变化","关闭文件描述符与撤销映射是两个操作","程序入口还要经过运行库才能调用 main",
"取指先检查地址翻译和执行权限","快表没有记录，页表里可能仍有有效映射","文件页已在内存时，缺页也可以不读盘","这里展示可能的分支，本次追踪没有记录每次缺页",
"库函数在用户态准备输出数据","1 是描述符，13 是请求写入的字节数","两个 1 含义不同，分别是调用号和描述符","写入成功时，能断定屏幕已经更新了吗？",
"写调用结束和屏幕刷新是两个时刻","开启对应转换时，一个换行可以变成两个字节","图形界面是示意，本次追踪记录到伪终端写入","绿色代表输出字节，黄色代表换行。末尾的零不写出",
"程序的返回值为 0，刚才写入的字节数为 13","问号表示此调用不再返回到调用者","退出和回收分成两步","父进程取回的是退出状态，终端显示的是输出内容",
"以下是调度示意，字母用来标出两份程序","同一个逻辑处理器在同一时刻只执行一个线程","甲和乙是标记，实际输出都只有 Hello World!","从启动到回收，终端又可以接收命令了"]

def typed(x,y,value,size,color,p):
    tile=b.label(value,size,color,NUM)
    assert tile.width<=820,(value,tile.width)
    text(x+tile.width/2,y,value,size,color,NUM,p)

def console(k,p):
    title,pick,rows=SCENES[k]
    box(60,208,884,420,DEEP,"#34586c",19)
    for i,c in enumerate([RED,Y,G]):dot(98+31*i,245,9,c)
    text(523,245,title,32,SOFT,SANS)
    line(64,279,940,279,DIM,2)
    for i,r in enumerate(rows):
        size=min(43,int(807/(.61*len(r))))
        y=452+(i-(len(rows)-1)/2)*min(73,320/len(rows))
        # Keep trace lines readable for most of the narration. Type commands more slowly.
        t=unit(p*(2.8 if k in (0,8,39) else 5.2)-i*.23)
        highlight=pick
        if k==26:highlight=min(4,int(p*5))
        if k==35:highlight=0 if p<.35 else 2 if p<.7 else 4
        if k==16:highlight=0 if p<.3 else 2 if p<.55 else 3
        if i==highlight:
            box(80,y-25,842,50,"#103e40",None,8)
            line(81,y-20,81,y+20,G,5)
        typed(102,y,r,size,G if i==highlight else WHITE,t)
        if k in (0,8,39) and i==len(rows)-1 and t==1 and int(p*12)%2==0:
            line(115+b.label(r,size,WHITE,NUM).width,y+19,138+b.label(r,size,WHITE,NUM).width,y+19,Y,5)

def path(k,p):
    for i,s in enumerate(PATHS[k]):
        x,y=1261,262+152*i
        t=unit(3*p-i)
        edge=G if t==1 else Y if t else DIM
        box(x-264,y-47,528,94,"#123445",edge,15)
        text(x,y,s,39,WHITE if t else SOFT,SANS)
        if i<2:arrow([(x,y+49),(x,y+100)],ease((t-.32)*1.5),G if k in (4,8,10,16,17,24,28,29,30) else Y)
        dot(x-232,y,7,edge)

def byte_view(k,p):
    text(1261,242,"一号描述符的输出缓冲区",35,SOFT,SANS)
    for j,c in enumerate("Hello World!"):
        x,y=1054+82*(j%6),322+92*(j//6)
        edge=G if j<14*p else DIM
        box(x-35,y-38,70,76,DEEP,edge,9)
        if c==" ":text(x,y,"空格",24,edge,SANS)
        else:text(x,y,c,42,edge,NUM)
    for j,(s,c) in enumerate([(r"0A   \n",Y),("00",DIM)]):
        x=1136+j*248
        box(x-106,482,212,65,DEEP,c,8)
        text(x,515,s,35,c,NUM)
        text(x,589,["第十三字节","不写出"][j],30,c,SANS)
    if p>.74:line(1344,492,1424,536,RED,5)

def screen(p):
    box(988,251,546,293,"#0b1b29",BLUE,18)
    for j in range(12):
        x=1029+42*j
        box(x-19,317,39,65,DEEP,DIM,2)
        if j<unit(p*1.5)*12:
            c="Hello World!"[j]
            if c!=" ":text(x,349,c,39,WHITE,NUM)
    if p>.68:line(1012,453,1043,453,G,5)
    line(1261,545,1261,594,SOFT,14)
    line(1163,596,1359,596,SOFT,13)
    text(1261,489,"终端模拟器",31,BLUE,SANS)

def scheduler(k,p):
    progress=(k-36+ease(p))/3
    text(1260,244,"同一逻辑处理器",38,WHITE,SANS)
    for i,(name,c) in enumerate([("甲",G),("乙",Y)]):
        y=345+i*123
        text(1020,y,name,38,c,SANS)
        line(1070,y,1526,y,DIM,3)
    for start,end,num,caption in [(0,.37,0,"运行"),(.37,.71,1,"写出"),(.71,1,0,"写出")]:
        x=1072+start*450
        w=max(0,min(progress,end)-start)*450
        y=345+num*123
        if w>3:box(x,y-39,w,78,[G,Y][num],None,4)
        if w>87:text(x+w/2,y,caption,32,DEEP,SANS)
    x=1072+progress*450
    line(x,288,x,531,WHITE,3)
    arrow([(1070,562),(1522,562)],1,BLUE)
    text(1280,600,"时间",29,SOFT,SANS)

def mapping(k,p):
    text(1260,240,"虚拟地址空间" if k==14 else "程序装入段",34,SOFT,SANS)
    for j,(name,addr,flags) in enumerate([("文件头","0000","R"),("指令","1000","R E"),("常量","2000","R"),("数据","3DB8","RW")]):
        y=312+81*j
        c=[BLUE,G,Y,BLUE][j] if p*4>j else DIM
        box(1005,y-31,510,65,DEEP,c,6)
        text(1104,y,name,32,c,SANS)
        text(1279,y,"0x"+addr,32,c,NUM)
        text(1442,y,flags,32,c,NUM)
    text(1255,613,"起始虚拟地址相对装载基址",26,SOFT,SANS)

def descriptor_table(p):
    for j in range(3):
        x=1060+187*j
        text(x,260,["输入","输出","错误"][j],32,WHITE,SANS)
        box(x-54,312,108,75,DEEP,G if j==1 else BLUE,9)
        text(x,349,str(j),42,G if j==1 else BLUE,NUM)
        arrow([(x,394),(x,493)],ease(p*2-j*.4),G if j==1 else BLUE)
    box(986,504,541,90,"#14433e",G,12)
    text(1256,548,"同一个伪终端从端",36,WHITE,SANS)

def privilege(p):
    for i,s in enumerate(["用户态","内核态"]):
        y=234+244*i
        box(995,y,530,136,"#133746" if i==0 else "#173249",BLUE,12)
        text(1260,y+36,s,31,SOFT,SANS)
        text(1260,y+91,["准备 write 参数","按调用号分派"][i],36,WHITE,SANS)
    arrow([(1260,376),(1260,471)],ease(p*1.8),Y,p)
    text(1380,424,"syscall",30,Y,NUM)

def storage(p):
    b.folder(1102,313)
    b.disk(1392,520)
    text(1100,434,"目录项",31,WHITE,SANS)
    text(1390,625,"文件数据",29,SOFT,SANS)
    box(1278,260,237,103,DEEP,BLUE,12)
    text(1397,310,"索引节点",35,BLUE,SANS)
    arrow([(1220,310),(1270,310)],ease(p*2))
    arrow([(1395,367),(1395,422)],ease(p*2-1),Y)

def draw(k,item,p,progress,poster):
    text(218,53,"Hello World!",40,G,NUM)
    line(425,28,425,78,DIM,2)
    text(702,53,item["sections"][k//4],39,WHITE,SANS)
    text(1300,53,"Linux  /  x86-64",30,SOFT,NUM)
    for i in range(10):
        x=60+149*i
        line(x,102,x+138,102,DIM,4)
        if i<progress*10:line(x,102,x+138*unit(progress*10-i),102,G,5)
    title=item["steps"][k][1]
    text(800,157,title,51,WHITE,KAI)
    console(k,p)
    if k==4:storage(p)
    elif k in (5,14):mapping(k,p)
    elif k==10:descriptor_table(p)
    elif k==26:privilege(p)
    elif k in (24,25,31):byte_view(k,p)
    elif k==30:screen(p)
    elif 36<=k<=38:scheduler(k,p)
    else:path(k,p)
    hint=HINTS[k]
    assert b.label(hint,36,WHITE,SANS).width<1310,hint
    text(735,691,hint,36,Y,SANS,unit(p*3+.15))
    text(1454,692,f"{k+1:02}/40",31,SOFT,NUM)
    if poster:text(800,820,"一条命令怎样变成屏幕上的文字？",49,WHITE,KAI)
