# Hello World! 一行输出经过了哪些系统调用？

[播放视频](../../frontend/course-public/lessons/01v.mp4) · [逐步观看](../../动画微课.html#01v) · [第 28 步定格题](../../动画微课.html#01v-quiz) · [可编辑讲义](../../frontend/course-public/lessons/hello.pptx) · [投影 PDF](../../frontend/course-public/lessons/hello.pdf) · [字幕](../../frontend/course-public/lessons/01v.vtt)

先看这条实际记录。左边是进程号，括号里是三个参数，最右边是返回值。

```text
1616967 write(1, "Hello World!\n", 13) = 13
```

为什么源码里只有 `puts`，这里却出现了 `write`？两个 13 分别是谁给出的？先在 04:02 观察调用前后的寄存器，再到 04:45 预测屏幕上的状态。

## 动手对照两条记录

在「全部微课」搜索 `strace`，打开 Hello World。右侧「系统调用」会跟随播放进度，手机上面板在画面下方。左边的数字是视频步骤。点击记录可以定格，点击「对照」可在相关记录之间往返。点击「带到提问框」会将当前记录和问题放进草稿，由你决定是否发送。

离线版请保留 `动画微课.html` 和 `frontend/course-public/lessons/` 的相对位置，用浏览器打开 HTML。下面的步骤链接可直接定位。MP4 文件本身只含动画、字幕和旁白。

[![父进程正在等待，可以点击对照回收子进程](../../界面预览/HelloWorld调用追踪.jpg)](../../动画微课.html#01v-step12)

| 定格后选中 | 点「对照」看另一条 | 先预测再核对 |
|---|---|---|
| [第 12 步 · ioctl 交出前台](../../动画微课.html#01v-step12) | 第 36 步 · 收回前台 | 终端描述符 255 没变，哪一个进程组号变了？ |
| [第 12 步 · wait4 开始等待](../../动画微课.html#01v-step12) | 第 36 步 · 回收子进程 | 等待恢复后，怎样分别找到进程号和退出码？ |
| [第 17 步 · openat 打开缓存](../../动画微课.html#01v-step17) | 同一步 · 打开 libc | 两次都返回 3，中间哪条调用让这个编号可以复用？ |
| [第 17 步 · close 释放编号](../../动画微课.html#01v-step17) | 第 19 步 · 关闭库文件 | 关闭描述符以后，哪一项操作建立的映射仍然存在？ |
| [第 18 步 · mmap 映射 libc](../../动画微课.html#01v-step18) | 同一步 · 映射代码段 | 两个返回地址相差多少？哪一个权限标志允许取指？ |
| [第 26 步 · write 准备写入](../../动画微课.html#01v-step26) | 第 28 步 · 写入返回 | 先看[第 27 步的寄存器](../../动画微课.html#01v-step27)，再判断两个 13 的含义。 |

面板列出 19 个讲解条目。同一次 `wait4` 分为等待和恢复，同一次 `write` 分为准备和返回。第 27 步展示寄存器约定，条目数量不能当作实际调用次数。

## 按时间找证据

| 起点 | 要跟踪的对象 | 画面里的证据 |
|---|---|---|
| 00:00 | 编译和链接 | 从 hello.c 到 .i、.s、.o，再到可执行文件 |
| 00:37 | 磁盘文件与入口 | 目录项、文件数据、ELF 装入段、入口与 main 的偏移 |
| 01:19 | 交互式 Bash | clone 的返回值、前台进程组、父进程的 wait4 |
| 02:00 | 替换程序映像 | execve 前后的进程号、权限、解释器与初始栈 |
| 02:40 | 动态链接 | openat、read、mmap、close、mprotect 与启动代码 |
| 03:21 | 取指和访存 | 快表、页表、缺页、页缓存与设备读取的不同路径 |
| 04:02 | 从用户态进入内核 | puts、write 的寄存器约定、syscall 指令和返回值 |
| 04:45 | 终端显示 | 伪终端从端到主端、换行处理、字符网格和字形 |
| 05:24 | 程序退出 | exit_group、wait4 恢复、命令提示符重新出现 |
| 06:07 | 一个逻辑处理器运行两份程序 | 调度顺序与两次独立输出 |

本次记录来自 Linux x86-64、交互式 Bash 5.2、动态链接的 C 程序和伪终端。系统调用画面节选了 `strace` 实测结果。寄存器按调用约定示意，取指、缺页、图形终端绘制和双进程调度为机制推演。仅凭这份记录无法确定实际缺页次数、屏幕刷新时刻或每次上下文切换。

## 1　从源文件找到 CPU 将要执行的指令

在独立的 Linux 实验目录中保存为 `hello.c`。

```c
#include <stdio.h>
int main(void) {
    puts("Hello World!");
    return 0;
}
```

```sh
gcc -E hello.c -o hello.i
gcc -S hello.i -o hello.s
gcc -c hello.s -o hello.o
gcc hello.o -o hello
readelf -lW hello
readelf -h -sW hello
objdump -d hello
```

注意原课件示例中的文件后缀。即便指定 `-o hello.o`，`gcc -S hello.c` 这一步仍然生成汇编文本。需要可重定位目标文件时，可直接执行 `gcc -c hello.c -o hello.o`。[GCC 分阶段选项](https://gcc.gnu.org/onlinedocs/gcc/Overall-Options.html)

本次构建得到位置无关可执行文件（PIE）。`readelf` 的 `LOAD` 行给出不同段的权限，`INTERP` 指向动态链接器。内核装入解释器后先交给它执行。动态链接器准备好共享库，再转到可执行文件入口 `_start`。启动代码通过运行库调用 `main`。[ELF 文件结构](https://man7.org/linux/man-pages/man5/elf.5.html) · [动态链接器](https://man7.org/linux/man-pages/man8/ld.so.8.html)

本例的 `_start` 在 0x1060，`main` 在 0x1149，字符串在 0x2004。反汇编中 0x115b 处的 `call 1050 <puts@plt>` 通过链接跳板调用标准库函数。运行时地址要加上本次装载基址。编译选项和工具链变化也会改变这些偏移。

## 2　同时观察父进程和子进程

在有交互式终端的实验环境中执行下列命令。只在新出现的提示符下输入 `./hello`，等提示符再次出现后输入 `exit`。追踪期间只运行本例，避免把个人输入带进记录。

```sh
HISTFILE=/dev/null strace -f -o hello.trace \
  -e trace=clone,execve,wait4,write,exit_group,read,openat,mmap,close,ioctl,mprotect \
  bash --noprofile --norc -i
```

`-f` 跟踪子进程。若只追踪 `./hello`，就看不到外层 Bash 如何创建和回收它。下面省略了不相关的调用和部分参数。再次运行时，进程号、描述符、地址、调用顺序及库路径可能变化。

```text
1616966 clone(... | SIGCHLD, ...) = 1616967
1616966 ioctl(255, TIOCSPGRP, [1616967]) = 0
1616966 wait4(-1, <unfinished ...>
1616967 execve("./hello", ["./hello"], ...) = 0
```

父进程 1616966 得到子进程号 1616967。Bash 将终端交给前台作业，等待子进程状态变化。`<unfinished ...>` 表示这次调用尚未返回。子进程继承标准输入、输出和错误描述符。`execve` 成功后，进程号保留，原程序映像被替换。追踪器显示成功值 0，旧程序不会继续执行调用之后的那条指令。[execve 手册](https://man7.org/linux/man-pages/man2/execve.2.html)

## 3　为什么还没打印就要打开文件？

```text
1616967 openat(AT_FDCWD, "/etc/ld.so.cache", O_RDONLY|O_CLOEXEC) = 3
1616967 mmap(NULL, 36083, PROT_READ, MAP_PRIVATE, 3, 0) = 0x725f3f444000
1616967 close(3) = 0
1616967 openat(AT_FDCWD, "/lib/x86_64-linux-gnu/libc.so.6", O_RDONLY|O_CLOEXEC) = 3
1616967 read(3, "\177ELF"..., 832) = 832
1616967 mmap(NULL, 2170256, PROT_READ, MAP_PRIVATE|MAP_DENYWRITE, 3, 0) = 0x725f3f200000
1616967 mmap(0x725f3f228000, 1605632, PROT_READ|PROT_EXEC, MAP_PRIVATE|MAP_FIXED|MAP_DENYWRITE, 3, 0x28000) = 0x725f3f228000
1616967 close(3) = 0
1616967 mprotect(0x725f3f3ff000, 16384, PROT_READ) = 0
```

先看两次 `openat` 返回的 3。第一次指向动态链接缓存，关闭后这个编号可以分配给标准库。`close` 释放描述符，既有映射仍然有效。[mmap 手册](https://man7.org/linux/man-pages/man2/mmap.2.html)

再看标准库的两次映射。用第二次的起始地址减去第一次的起始地址，得到 `0x725f3f228000 − 0x725f3f200000 = 0x28000`。本次差值与代码段映射的文件偏移相同。权限中的 `PROT_EXEC` 允许执行。后面的 `mprotect` 修改的是另一处地址开始的 16 KiB 区域。[mprotect 手册](https://man7.org/linux/man-pages/man2/mprotect.2.html)

暂停在 03:21，沿着虚拟地址追踪一次取指。若快表未命中，但页表已经有允许执行的有效映射，处理器就能继续取指。若页面尚未映射，内核会检查访问是否合法。文件页在页缓存中时可以直接建立映射，缺少数据时才可能需要等待设备。

## 4　把 write 的每个参数放回寄存器

[![第 27 步，调用号和三个参数通过寄存器进入内核](../../界面预览/HelloWorld系统调用.jpg)](../../frontend/course-public/lessons/01v.mp4)

`puts` 是标准库函数，负责输出字符串并追加换行。本例中标准输出连接终端，记录里能看到一次完整的写入。改变缓冲方式或重定向后，库调用和内核调用的次数、时刻都可能变化。[puts](https://man7.org/linux/man-pages/man3/puts.3.html) · [标准 I/O 缓冲](https://man7.org/linux/man-pages/man3/setbuf.3.html)

| 位置 | 本例的值 | 含义 |
|---|---|---|
| 调用前 RAX | 1 | Linux x86-64 的 write 系统调用号 |
| RDI | 1 | 目标描述符，指向本例的标准输出 |
| RSI | buf | 用户空间待写字节的起始地址，追踪器把内容解码成字符串 |
| RDX | 13 | 用户程序请求写入的字节数 |
| 返回后 RAX | 13 | 内核报告本次成功写入的字节数 |

执行 `syscall` 后，处理器进入内核入口。内核根据调用号找到写操作，再通过当前进程的描述符表找到对应文件。进入内核本身不要求切换到另一个进程。[寄存器约定](https://man7.org/linux/man-pages/man2/syscall.2.html) · [x86-64 调用号表](https://github.com/torvalds/linux/blob/v6.12/arch/x86/entry/syscalls/syscall_64.tbl) · [write 返回语义](https://man7.org/linux/man-pages/man2/write.2.html)

**在第 28 步暂停。** 让学生先数这 13 个字节，再解释写入成功时屏幕是否一定已经更新。

```text
 H  e  l  l  o     W  o  r  l  d  !  LF
48 65 6c 6c 6f 20 57 6f 72 6c 64 21 0a
```

12 个 ASCII 字符含一个空格，再加换行。C 字符串末尾的零没有写出。写入伪终端从端后，终端行规程还可能把换行转换为回车加换行。图形终端模拟器读取主端、更新字符网格、绘制字形。返回 13 只说明本次写入成功接受的字节数，无法推断屏幕已刷新。[伪终端数据方向](https://man7.org/linux/man-pages/man7/pty.7.html)

## 5　从返回 13 到退出 0

```text
1616967 write(1, "Hello World!\n", 13) = 13
1616967 exit_group(0) = ?
1616966 <... wait4 resumed>[{WIFEXITED(s) && WEXITSTATUS(s) == 0}], WSTOPPED|WCONTINUED, NULL) = 1616967
1616966 ioctl(255, TIOCSPGRP, [1616966]) = 0
```

`main` 返回 0 后，运行库处理退出回调和缓冲，随后终止进程。`exit_group` 不会返回到调用者，因此显示问号。父进程的 `wait4` 恢复，返回被回收的子进程号 1616967。状态字段表明子进程正常退出，退出码为 0。Bash 重新取得终端前台控制权并显示提示符。[等待与回收](https://man7.org/linux/man-pages/man2/waitpid.2.html)

**课堂追问**　若两个进程都打印相同的文字，只看终端能判断谁先执行了写调用吗？比较两条 `write` 左侧的进程号，再区分进程创建顺序、实际运行顺序和屏幕刷新顺序。
