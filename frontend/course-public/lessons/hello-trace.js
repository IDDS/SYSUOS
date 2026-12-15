// The same element runs in the course player and the file:// edition.
// Step numbers refer to narration cues, not timestamps from strace.
;(() => {
  if (customElements.get('os-call-trace')) return
  const parent = '父进程 · 1616966'
  const child = '子进程 · 1616967'
  const abi = '调用约定 · x86-64'
  const rows = [
    [10,parent,'clone','创建子进程','clone(... | SIGCHLD, ...) = 1616967',
      '父进程得到新进程号。沿着 1616967 往下找，观察执行新程序后进程号有没有变化。'],
    [12,parent,'ioctl','交出前台','ioctl(255, TIOCSPGRP, [1616967]) = 0',
      '255 是 Bash 在本次运行中使用的终端描述符。方括号内是即将接管前台的进程组号。'],
    [12,parent,'wait4','开始等待','wait4(-1, <unfinished ...>',
      '−1 表示可等待任一子进程。此刻调用还没有返回。第 36 步会继续显示同一次调用。'],
    [13,child,'execve','装入程序','execve("./hello", ["./hello"], ...) = 0',
      '追踪器用 0 标记装入成功。子进程保留进程号，换成新程序映像，旧代码不会从这里接着运行。'],
    [17,child,'openat','打开缓存','openat(AT_FDCWD, "/etc/ld.so.cache", O_RDONLY|O_CLOEXEC) = 3',
      '动态链接器要查找共享库。内核在当前进程的描述符表中分配了 3。'],
    [17,child,'mmap','映射缓存','mmap(NULL, 36083, PROT_READ, MAP_PRIVATE, 3, 0) = 0x725f3f444000',
      '从文件偏移 0 开始，请求只读映射 36,083 字节。返回值是映射的起始虚拟地址。'],
    [17,child,'close','释放编号','close(3) = 0',
      '缓存文件的描述符已关闭，原有映射仍然有效。下一次打开文件可以复用 3。'],
    [17,child,'openat','打开 libc','openat(AT_FDCWD, "/lib/x86_64-linux-gnu/libc.so.6", O_RDONLY|O_CLOEXEC) = 3',
      '这次 3 指向 C 标准库。对比上一条 openat 的路径，两个 3 对应不同的文件。'],
    [18,child,'read','读取文件头','read(3, "\\177ELF"..., 832) = 832',
      '请求读取 832 字节，实际读到 832 字节。开头的八进制 177 对应十六进制 7f，后面是 ELF。'],
    [18,child,'mmap','映射 libc','mmap(NULL, 2170256, PROT_READ, MAP_PRIVATE|MAP_DENYWRITE, 3, 0) = 0x725f3f200000',
      '记住映射起点 0x725f3f200000，接着看动态链接器如何为代码和数据分别设置权限。'],
    [18,child,'mmap','映射代码段','mmap(0x725f3f228000, 1605632, PROT_READ|PROT_EXEC, MAP_PRIVATE|MAP_FIXED|MAP_DENYWRITE, 3, 0x28000) = 0x725f3f228000',
      '起点加 0x28000 正好得到这一段的地址。这段可读、可执行，文件偏移也是 0x28000。'],
    [19,child,'close','关闭库文件','close(3) = 0',
      '映射已经建立。此后即使关闭描述符，进程也能通过虚拟地址访问库中的代码。'],
    [19,child,'mprotect','改为只读','mprotect(0x725f3f3ff000, 16384, PROT_READ) = 0',
      '从给定地址开始，将 16 KiB 区域设为只读。第一个参数是虚拟地址，这次没有传入文件描述符。'],
    [26,child,'write','准备写入','write(1, "Hello World!\\n", 13)',
      '第一个参数是标准输出，最后一个参数是请求写入的字节数。中间显示的是追踪器从缓冲区读出的内容。'],
    [27,abi,'syscall','寄存器示意','RAX = 1    SYS_write\nRDI = 1    fd\nRSI = buf  address\nRDX = 13   count',
      '调用号和描述符恰好都是 1。RSI 保存缓冲区地址。这里按调用约定还原寄存器含义。'],
    [28,child,'write','写入返回','write(1, "Hello World!\\n", 13) = 13',
      '第 26 步的同一次写入已经返回。对比最后一个参数和等号右边的数字，它们分别由谁给出？'],
    [34,child,'exit_group','结束进程','exit_group(0) = ?',
      '参数 0 是退出码。问号表示程序不会从这个调用返回。父进程还要取走退出状态。'],
    [36,parent,'wait4','回收子进程','<... wait4 resumed>\n[{WIFEXITED(s) && WEXITSTATUS(s) == 0}], WSTOPPED|WCONTINUED, NULL) = 1616967',
      '第 12 步的等待结束。返回值 1616967 标识被回收的子进程。状态字段给出的退出码是 0。'],
    [36,parent,'ioctl','收回前台','ioctl(255, TIOCSPGRP, [1616966]) = 0',
      'Bash 把自己的进程组重新设为终端前台进程组，接着显示提示符。']
  ]
  const pairs = new Map()
  for(const [left,right] of [
    ['交出前台','收回前台'],['开始等待','回收子进程'],['打开缓存','打开 libc'],
    ['释放编号','关闭库文件'],['映射 libc','映射代码段'],['准备写入','写入返回']
  ]){
    pairs.set(left,right)
    pairs.set(right,left)
  }
  // Explanations for the parts of the film without a matching trace line.
  const sections = [
    [1,'编译与链接','hello.c → hello.o → hello','第 10 步开始追踪 Bash。点击下面的调用，可直接停到讲解它的画面。'],
    [5,'可执行文件','_start  0x1060\nmain    0x1149','这两个偏移来自本次构建。程序入口和 C 主函数的位置不同。'],
    [9,'交互终端','$ ./hello','接下来区分 Bash 和子进程。每条记录都标有调用者的进程号。'],
    [11,'继承描述符','0  stdin\n1  stdout\n2  stderr','子进程继承了连接到终端的三个标准描述符。稍后注意 write 的第一个参数。'],
    [14,'装入过程示意','ELF → PT_INTERP → ld.so','这几步展开 execve 期间的装入过程。内核检查权限、准备映射和初始栈。'],
    [20,'用户态启动','_start → __libc_start_main → main','动态链接器完成必要的准备后，控制权交给程序入口。这里展示的是用户态执行路径。'],
    [21,'取指示意','RIP = base + 0x1149','快表未命中和缺页需要分开判断。单凭这份系统调用记录无法确定某次取指是否发生缺页。'],
    [25,'标准库函数','puts("Hello World!");','接下来观察同一次 write 的参数、寄存器和返回值。'],
    [29,'终端数据流示意','fd 1 → PTY 从端 → 主端 → 终端模拟器','伪终端连接写入者和读取者。程序的写调用记录不包含终端绘制完成的时刻。'],
    [33,'用户态返回','return 0;','main 的返回值交给运行库。区分退出状态和之前写入的字节数。'],
    [35,'等待回收','PID 1616967 · status 0','内核保留等待父进程读取的退出信息。下一步回到第 12 步发起的 wait4。'],
    [37,'单核调度示意','A → B → A','最后四步是另一种场景，演示两个进程的一种可能顺序。下面保留的是前面单次运行的记录。']
  ]
  class CallTrace extends HTMLElement {
    static observedAttributes = ['step']
    selected = -1
    constructor(){
      super()
      const root=this.attachShadow({mode:'open'})
      root.innerHTML=`
        <style>
          :host{display:block;min-width:0;color:#15334a;container-type:inline-size;font:15px/1.5 system-ui,"Microsoft YaHei",sans-serif}
          :host([hidden]){display:none}
          *{box-sizing:border-box}
          section{display:grid;gap:9px}
          article{background:#fff;border:1px solid #ccdfe6;border-radius:10px;overflow:hidden;min-width:0}
          header,footer{display:flex;align-items:center;justify-content:space-between;gap:6px}
          header{padding:9px 11px;color:#b5f3e5;background:#103144;font-size:13px;font-weight:600}
          pre{margin:0;padding:0 11px 12px;background:#103144;color:white;white-space:pre-wrap;overflow-wrap:anywhere;font:600 14px/1.55 ui-monospace,Consolas,monospace}
          p{margin:0;padding:10px 11px;line-height:1.6;font-size:14px}
          footer{font-size:13px;color:#446171;padding:0 4px 6px}
          .log{max-height:clamp(140px,calc(94dvh - 492px),265px);overflow:auto;overscroll-behavior:contain;scrollbar-width:thin;border-block:1px solid #d5e1e9}
          button{font:inherit;color:inherit;display:grid;width:100%;grid-template-columns:27px 1fr auto;align-items:center;gap:5px;padding:9px 8px;border:0;background:none;text-align:left;border-radius:5px;cursor:pointer}
          button:hover{background:#e6eef5}
          button:focus-visible{outline:2px solid #2563ba;outline-offset:-2px}
          button[aria-current]{background:#d6f4ea;color:#085848;box-shadow:inset 3px 0 #00816f}
          button span{font-size:13px;color:#62788b;font-variant-numeric:tabular-nums}
          button b{font:600 14px ui-monospace,Consolas,monospace}
          button small{font-size:13px}
          footer button{display:block;width:auto;color:#075f56;padding:2px 5px;font-weight:600;background:#daf1eb}
          [hidden]{display:none}
          @container (min-width:570px){section{grid-template-columns:1fr 1fr;gap:16px}.log{max-height:235px}p,pre{font-size:16px}button small{font-size:14px}}
        </style>
        <section aria-label="系统调用追踪">
          <article><header><span></span><span></span></header><pre></pre><p></p></article>
          <div><footer><strong>strace 节选</strong><span>点选记录定位视频</span><button type="button" hidden></button></footer>
          <div class="log" role="group" aria-label="按视频步骤查看调用"></div></div>
        </section>`
      this.log=root.querySelector('.log')
      this.compare=root.querySelector('footer button')
      this.compare.onclick=()=>{
        const other=pairs.get(rows[this.selected]?.[3])
        this.buttons[rows.findIndex(r=>r[3]===other)]?.click()
      }
      this.buttons=rows.map(([step,who,call,label],index)=>{
        const button=document.createElement('button')
        button.type='button'
        button.innerHTML='<span></span><b></b><small></small>'
        button.children[0].textContent=step
        button.children[1].textContent=call
        button.children[2].textContent=label
        button.setAttribute('aria-label',`第 ${step} 步 ${who} ${call} ${label}`)
        button.onclick=()=>{
          // Several calls share a single cue. Preserve the exact row on seek.
          this.selected=index
          this.dispatchEvent(new CustomEvent('inspect',{detail:step}))
          this.render(step)
        }
        this.log.append(button)
        return button
      })
    }
    connectedCallback(){this.render(Number(this.getAttribute('step'))||1)}
    attributeChangedCallback(name,prev,value){
      if(prev!==value && this.isConnected)this.render(Number(value))
    }
    render(step){
      if(rows[this.selected]?.[0]!==step)this.selected=rows.findIndex(row=>row[0]===step)
      const row=rows[this.selected]
      const [,title,code,description]=row?[step,row[1],row[4],row[5]]:sections.filter(s=>s[0]<=step).at(-1)
      this.dispatchEvent(new CustomEvent('callcontext',{detail:row?{step,code,who:title,call:row[2]}:null}))
      const root=this.shadowRoot
      const other=pairs.get(row?.[3])
      this.compare.hidden=!other
      root.querySelector('footer span').hidden=!!other
      if(other)this.compare.textContent='对照「'+other+'」↔'
      root.querySelector('header span').textContent=title
      root.querySelector('header span+span').textContent='第 '+step+' 步'
      root.querySelector('pre').textContent=code
      root.querySelector('p').textContent=description
      this.buttons.forEach((b,i)=>{
        if(i===this.selected)b.setAttribute('aria-current','step')
        else b.removeAttribute('aria-current')
      })
      const active=this.buttons[this.selected]
      if(active){
        const dy=active.getBoundingClientRect().top-this.log.getBoundingClientRect().top
        if(dy<0 || dy+active.offsetHeight>this.log.clientHeight)this.log.scrollTop+=dy-this.log.clientHeight/3
      }
    }
  }
  customElements.define('os-call-trace',CallTrace)
})()
