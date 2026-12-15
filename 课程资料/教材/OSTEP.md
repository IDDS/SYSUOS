# OSTEP · 操作系统导论

[Operating Systems: Three Easy Pieces](https://pages.cs.wisc.edu/~remzi/OSTEP/)　英文 1.10 版，Remzi H. Arpaci-Dusseau、Andrea C. Arpaci-Dusseau 著，安全章节由 Peter Reiher 撰写。

点击章名可阅读官方 PDF。仓库提供中文导读和原文链接，不附教材全文。「可检索」指已配置相应章节正文索引的教学实例支持按章检索和选段提问。

[系统综合精讲](../../动画微课.html#systems) · [配套 PPT](../../frontend/course-public/lessons/systems.pptx) · [文件系统精讲动画](../../动画微课.html#files) · [文件系统精讲 PPT](../../frontend/course-public/lessons/files.pptx) · [存储精讲动画](../../动画微课.html#storage) · [存储与输入输出 PPT](../../frontend/course-public/lessons/storage.pptx) · [内存精讲动画](../../动画微课.html#memory) · [内存精讲 PPT](../../frontend/course-public/lessons/memory.pptx) · [并发精讲动画](../../动画微课.html#deep) · [同步与死锁精讲 PPT](../../frontend/course-public/lessons/deep.pptx) · [官方练习](https://github.com/remzi-arpacidusseau/ostep-homework)

| 章节 | 官方原文 | 资料库 | 阅读问题 |
|---|---|---|---|
| 1 | [三条主线](https://pages.cs.wisc.edu/~remzi/OSTEP/dialogue-threeeasy.pdf) | 导读 | 同时打开浏览器和编辑器，处理器时间、共享状态和磁盘数据分别由谁管理？<br>**课程示例**　假设编辑器正在保存，浏览器同时播放视频。调度器分配处理器时间，地址空间隔离两个进程，文件系统负责保存内容。编辑器内部若有两个线程同时改一份缓存，还需要同步。 |
| 2 | [操作系统概览](https://pages.cs.wisc.edu/~remzi/OSTEP/intro.pdf) | 可检索 | 同一段程序启动两次，为什么有各自的地址空间，却能访问同一文件？ |
| 3 | [处理器虚拟化引言](https://pages.cs.wisc.edu/~remzi/OSTEP/dialogue-virtualization.pdf) | 导读 | 只有一个核心时，系统如何让两个程序看起来同时向前推进？<br>**课程示例**　单核系统可用时钟中断定期收回处理器，保存当前任务的执行现场，再恢复另一任务。任务交替运行能形成并发效果，同一时刻仍只有一个执行流在该核心上运行。 |
| 4 | [进程](https://pages.cs.wisc.edu/~remzi/OSTEP/cpu-intro.pdf) | 可检索 | 系统调度任务时要保存程序计数器、寄存器和哪些运行状态？ |
| 5 | [进程接口](https://pages.cs.wisc.edu/~remzi/OSTEP/cpu-api.pdf) | 可检索 | fork、exec 和 wait 怎样配合完成一次命令执行？ |
| 6 | [受限直接执行](https://pages.cs.wisc.edu/~remzi/OSTEP/cpu-mechanisms.pdf) | 可检索 | 用户程序直接在处理器上运行，内核如何用时钟中断取回控制权？ |
| 7 | [处理器调度](https://pages.cs.wisc.edu/~remzi/OSTEP/cpu-sched.pdf) | 可检索 | 用相同的一组作业比较 FIFO、SJF、轮转调度的周转时间和响应时间。 |
| 8 | [多级反馈队列](https://pages.cs.wisc.edu/~remzi/OSTEP/cpu-sched-mlfq.pdf) | 可检索 | MLFQ 如何根据过去的处理器使用行为调整优先级，怎样防止饥饿？ |
| 9 | [彩票调度](https://pages.cs.wisc.edu/~remzi/OSTEP/cpu-sched-lottery.pdf) | 可检索 | 拥有七成彩票的任务，是否在任意十个时间片中都恰好运行七次？ |
| 10 | [多处理器调度](https://pages.cs.wisc.edu/~remzi/OSTEP/cpu-sched-multi.pdf) | 可检索 | 跨核迁移能均衡负载，却会损失哪些缓存局部性？ |
| 11 | [处理器虚拟化回顾](https://pages.cs.wisc.edu/~remzi/OSTEP/cpu-dialogue.pdf) | 导读 | 切换机制和调度策略各自解决什么问题？<br>**课程示例**　切换机制负责保存和恢复现场。选择下一个就绪任务属于调度策略。把轮转调度改为按优先级调度时，同一套保存和恢复操作仍能复用。 |
| 12 | [内存虚拟化引言](https://pages.cs.wisc.edu/~remzi/OSTEP/dialogue-vm.pdf) | 导读 | 为什么两个进程能使用相同的虚拟地址？<br>**课程示例**　设甲、乙都访问虚拟页 3。处理器分别使用两份页表，可能把它们翻译到不同物理页框。若两份页表有意映射同一页框，又能实现共享。 |
| 13 | [地址空间](https://pages.cs.wisc.edu/~remzi/OSTEP/vm-intro.pdf) | 可检索 | 栈、堆和代码段在地址空间里承担什么职责？ |
| 14 | [内存接口](https://pages.cs.wisc.edu/~remzi/OSTEP/vm-api.pdf) | 可检索 | malloc 成功后忘记 free，长期运行的服务会怎样？ |
| 15 | [地址转换](https://pages.cs.wisc.edu/~remzi/OSTEP/vm-mechanism.pdf) | 可检索 | 基址和界限寄存器如何同时完成地址转换与访问检查？ |
| 16 | [分段](https://pages.cs.wisc.edu/~remzi/OSTEP/vm-segmentation.pdf) | 可检索 | 不同逻辑段独立映射后，哪些空间可以不占用物理内存？ |
| 17 | [空闲空间管理](https://pages.cs.wisc.edu/~remzi/OSTEP/vm-freespace.pdf) | 可检索 | 剩余空间总量足够时，为什么一次连续分配仍可能失败？ |
| 18 | [分页](https://pages.cs.wisc.edu/~remzi/OSTEP/vm-paging.pdf) | 可检索 | 已知页大小，如何从虚拟地址拆出页号和页内偏移？ |
| 19 | [地址转换缓存](https://pages.cs.wisc.edu/~remzi/OSTEP/vm-tlbs.pdf) | 可检索 | TLB 未命中时一定会发生缺页吗？ |
| 20 | [多级页表](https://pages.cs.wisc.edu/~remzi/OSTEP/vm-smalltables.pdf) | 可检索 | 稀疏地址空间如何用多级页表减少内存占用？ |
| 21 | [换入换出机制](https://pages.cs.wisc.edu/~remzi/OSTEP/vm-beyondphys.pdf) | 可检索 | 访问不在内存的页时，内核如何安排读盘和指令重试？ |
| 22 | [页面置换策略](https://pages.cs.wisc.edu/~remzi/OSTEP/vm-beyondphys-policy.pdf) | 可检索 | 同一条访问序列下，FIFO 和 LRU 会淘汰哪一页？ |
| 23 | [完整虚拟内存系统](https://pages.cs.wisc.edu/~remzi/OSTEP/vm-complete.pdf) | 可检索 | 对照实际系统，找出页表、保护和换页策略之间的联系。 |
| 24 | [内存虚拟化回顾](https://pages.cs.wisc.edu/~remzi/OSTEP/vm-dialogue.pdf) | 导读 | 地址转换怎样兼顾隔离、共享与性能？<br>**课程示例**　页表记录映射与访问权限，TLB 缓存近期翻译。即便映射到同一物理页，不同地址空间也能设定不同的读写权限。修改映射时需要处理失效的缓存翻译。 |
| 25 | [并发引言](https://pages.cs.wisc.edu/~remzi/OSTEP/dialogue-concurrency.pdf) | 导读 | 两个执行流共享一个计数器时，怎样构造一次丢失更新？<br>**课程示例**　设计数器初值为 5。甲乙分别读到 5，再各自计算 6 并写回。最终为 6，少了一次更新。把读取、计算和写回放进同一临界区可排除这种交错。 |
| 26 | [线程与并发](https://pages.cs.wisc.edu/~remzi/OSTEP/threads-intro.pdf) | 可检索 | 同一进程内的线程共享哪些内存，各自保留哪些寄存器和栈？ |
| 27 | [线程接口](https://pages.cs.wisc.edu/~remzi/OSTEP/threads-api.pdf) | 可检索 | 创建和回收线程时，参数与返回值的生命周期如何保证？ |
| 28 | [互斥锁](https://pages.cs.wisc.edu/~remzi/OSTEP/threads-locks.pdf) | 可检索 | 竞争时应该自旋还是阻塞？比较临界区长度和上下文切换成本。 |
| 29 | [加锁的数据结构](https://pages.cs.wisc.edu/~remzi/OSTEP/threads-locks-usage.pdf) | 可检索 | 给整个链表加锁与逐节点加锁，对并发度和推理难度有何影响？ |
| 30 | [条件变量](https://pages.cs.wisc.edu/~remzi/OSTEP/threads-cv.pdf) | 可检索 | 两个消费者争用一个槽时，为什么要在 while 循环中重查，并分开非空和非满队列？ |
| 31 | [信号量](https://pages.cs.wisc.edu/~remzi/OSTEP/threads-sema.pdf) | 可检索 | 信号量的 P、V 如何表达互斥与先后关系？在生产者消费者问题中交换两次申请会怎样？ |
| 32 | [常见并发错误](https://pages.cs.wisc.edu/~remzi/OSTEP/threads-bugs.pdf) | 可检索 | 分辨原子性、顺序和死锁问题，给多把锁规定全局顺序能消除哪一类等待环？ |
| 33 | [事件驱动并发](https://pages.cs.wisc.edu/~remzi/OSTEP/threads-events.pdf) | 可检索 | 如果事件循环执行一次阻塞读，其他就绪任务会怎样？ |
| 34 | [并发回顾](https://pages.cs.wisc.edu/~remzi/OSTEP/threads-dialogue.pdf) | 导读 | 测试通过一次能说明所有交错都正确吗？试着构造反例。<br>**课程示例**　在一次执行中，生产者可能先发布数据，消费者随后取走。换个顺序，消费者可能先等待。推理时应列出每次挂起点、持有的资源和能唤醒它的执行流。 |
| 35 | [持久化引言](https://pages.cs.wisc.edu/~remzi/OSTEP/dialogue-persistence.pdf) | 导读 | 重启后仍能读取数据，需要哪些软硬件共同工作？<br>**课程示例**　将编辑器内容保存到文件时，数据可能依次经过进程缓冲区、内核缓存和存储设备。推断断电后能恢复哪些数据，要明确每一步的完成条件。 |
| 36 | [输入输出设备](https://pages.cs.wisc.edu/~remzi/OSTEP/file-devices.pdf) | 可检索 | 从发出读请求到 DMA 完成，哪些动作由处理器负责？ [缓冲区交接](../../动画微课.html#12p-quiz) · [中断合并](../../动画微课.html#12q-quiz) |
| 37 | [机械硬盘](https://pages.cs.wisc.edu/~remzi/OSTEP/file-disks.pdf) | 可检索 | 寻道、旋转和传输时间如何影响随机读与顺序读？ |
| 38 | [磁盘阵列](https://pages.cs.wisc.edu/~remzi/OSTEP/file-raid.pdf) | 可检索 | RAID 的条带化、镜像和校验分别影响哪些性能和容错指标？ [单块更新](../../动画微课.html#11p-quiz) |
| 39 | [文件与目录](https://pages.cs.wisc.edu/~remzi/OSTEP/file-intro.pdf) | 可检索 | 文件名、文件描述符和索引节点之间有什么联系？ [原子替换](../../动画微课.html#13p-quiz) · [稀疏文件](../../动画微课.html#13q-quiz) |
| 40 | [文件系统实现](https://pages.cs.wisc.edu/~remzi/OSTEP/file-implementation.pdf) | 可检索 | 创建文件时需要修改哪些目录项、位图与索引节点？ [路径查找与缓存](../../动画微课.html#14p-quiz) |
| 41 | [快速文件系统](https://pages.cs.wisc.edu/~remzi/OSTEP/file-ffs.pdf) | 可检索 | FFS 为什么把经常一起访问的数据放在邻近位置？ |
| 42 | [崩溃一致性与日志](https://pages.cs.wisc.edu/~remzi/OSTEP/file-journaling.pdf) | 可检索 | 写入过程中突然断电，文件系统检查与日志重放分别能恢复什么？ [重放中再次断电](../../动画微课.html#14q-quiz) |
| 43 | [日志结构文件系统](https://pages.cs.wisc.edu/~remzi/OSTEP/file-lfs.pdf) | 可检索 | LFS 如何把随机更新转成顺序写入，段清理有什么代价？ [段清理](../../动画微课.html#15p-quiz) |
| 44 | [固态硬盘](https://pages.cs.wisc.edu/~remzi/OSTEP/file-ssd.pdf) | 可检索 | 闪存不能直接覆盖写时，地址映射和垃圾回收怎样配合？ [回收净收益](../../动画微课.html#11q-quiz) |
| 45 | [数据完整性](https://pages.cs.wisc.edu/~remzi/OSTEP/file-integrity.pdf) | 可检索 | 校验和能发现哪些静默损坏？发现后还需要什么才能修复？ [校验碰撞](../../动画微课.html#15q-quiz) |
| 46 | [持久化回顾](https://pages.cs.wisc.edu/~remzi/OSTEP/file-dialogue.pdf) | 导读 | 文件可见、写入返回和数据落盘分别发生在什么时候？<br>**课程示例**　写入调用返回时，其他进程可能已能看到新数据，但数据仍可能只在易失缓存里。讨论持久性时应说明同步操作是否成功、存储设备是否兑现了写入保证。 |
| 47 | [分布式系统引言](https://pages.cs.wisc.edu/~remzi/OSTEP/dialogue-distribution.pdf) | 导读 | 如果远端迟迟没有响应，能确定服务器已经停止运行吗？<br>**课程示例**　远端响应迟迟未到，可能是请求丢失、服务器处理过慢或回复丢失。一次超时无法区分这些情形，重试前要考虑原请求是否已经生效。 |
| 48 | [分布式系统](https://pages.cs.wisc.edu/~remzi/OSTEP/dist-intro.pdf) | 可检索 | 消息丢失时，重试为什么可能让一次操作执行两次？ |
| 49 | [网络文件系统](https://pages.cs.wisc.edu/~remzi/OSTEP/dist-nfs.pdf) | 可检索 | NFS 的客户端缓存如何影响不同机器看到的文件版本？ |
| 50 | [安德鲁文件系统](https://pages.cs.wisc.edu/~remzi/OSTEP/dist-afs.pdf) | 可检索 | AFS 的回调机制如何减少客户端重复验证缓存的次数？ |
| 51 | [分布式系统回顾](https://pages.cs.wisc.edu/~remzi/OSTEP/dist-dialogue.pdf) | 导读 | 在网络不可靠的情况下怎样衡量一致性与可用性？<br>**课程示例**　若两个副本无法通信，一侧仍接收更新时，另一侧无法立即获知新值。讨论读操作时，需要明确能否接受旧结果，以及是否允许暂时拒绝请求。 |
| 52 | [安全引言](https://pages.cs.wisc.edu/~remzi/OSTEP/dialogue-security.pdf) | 导读 | 操作系统需要保护哪些资源，保护目标由谁确定？<br>**课程示例**　以共享实验机为例，学生应能读公共讲义、修改自己的实验文件，同时不能修改别人的文件。先列清主体、对象和操作，再讨论身份确认及权限检查。 |
| 53 | [系统安全基础](https://pages.cs.wisc.edu/~remzi/OSTEP/security-intro.pdf) | 可检索 | 身份、权限与审计记录分别回答什么问题？ |
| 54 | [身份认证](https://pages.cs.wisc.edu/~remzi/OSTEP/security-authentication.pdf) | 可检索 | 系统如何区分身份声明和身份证明？ |
| 55 | [访问控制](https://pages.cs.wisc.edu/~remzi/OSTEP/security-access.pdf) | 可检索 | 用访问矩阵描述进程对文件的读写权限，如何贯彻最小权限原则？ [助教角色切换](../../动画微课.html#16p-quiz) |
| 56 | [密码学基础](https://pages.cs.wisc.edu/~remzi/OSTEP/security-crypto.pdf) | 可检索 | 保密性和完整性分别需要什么保障？ |
| 57 | [分布式系统安全](https://pages.cs.wisc.edu/~remzi/OSTEP/security-distributed.pdf) | 可检索 | 跨机器服务如何确定信任边界与对端身份？ |
| 前置 | [献辞](https://pages.cs.wisc.edu/~remzi/OSTEP/dedication.pdf) | 导读 | 了解教材的写作背景。 |
| 前置 | [前言](https://pages.cs.wisc.edu/~remzi/OSTEP/preface.pdf) | 导读 | 如何把问题、机制、策略和练习结合起来阅读？ |
| 前置 | [原书目录](https://pages.cs.wisc.edu/~remzi/OSTEP/toc.pdf) | 导读 | 对照英文原书目录和中文导读，定位需要精读的小节。 |
| 附录 | [虚拟机引言](https://pages.cs.wisc.edu/~remzi/OSTEP/dialogue-vmm.pdf) | 导读 | 从虚拟进程到虚拟整台机器，抽象层次怎样变化？ |
| 附录 | [虚拟机](https://pages.cs.wisc.edu/~remzi/OSTEP/vmm-intro.pdf) | 可检索 | 客户操作系统和虚拟机监控器怎样分工？ [预复制迁移](../../动画微课.html#16q-quiz) · [NSDI 2005 论文](https://www.usenix.org/legacy/events/nsdi05/tech/full_papers/clark/clark.pdf) |
| 附录 | [管程引言](https://pages.cs.wisc.edu/~remzi/OSTEP/dialogue-monitors.pdf) | 导读 | 如何把共享状态和允许的操作组织在一起？ |
| 附录 | [管程](https://pages.cs.wisc.edu/~remzi/OSTEP/threads-monitors.pdf) | 可检索 | 比较管程内的互斥与条件等待，哪些状态需要在锁内检查？ |
| 附录 | [实验引言](https://pages.cs.wisc.edu/~remzi/OSTEP/dialogue-labs.pdf) | 导读 | 实验前如何提出可验证的预测？ |
| 附录 | [实验入门](https://pages.cs.wisc.edu/~remzi/OSTEP/lab-tutorial.pdf) | 导读 | 怎样记录输入、执行过程和实际结果？ |
| 附录 | [系统编程实验](https://pages.cs.wisc.edu/~remzi/OSTEP/lab-projects-systems.pdf) | 导读 | 选择一个用户态实验，结合系统调用追踪执行路径。 |
| 附录 | [xv6内核实验](https://pages.cs.wisc.edu/~remzi/OSTEP/lab-projects-xv6.pdf) | 导读 | 选择一个内核实验，找出用户态入口与内核实现。 |
