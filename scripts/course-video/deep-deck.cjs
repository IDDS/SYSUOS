// Chapter supplements use the same 4:3 page size as the two editable lectures.
const fs=require('node:fs')
const {execFileSync}=require('node:child_process')
const Pptx=require('pptxgenjs')
const ppt=new Pptx()
ppt.layout='LAYOUT_4x3'
ppt.author='操作系统课程组'
const themes={
  memory:['内存管理',require('./memory-deck.cjs')],
  storage:['存储与输入输出',require('./storage-deck.cjs')],
  files:['文件系统',require('./files-deck.cjs')],
  systems:['典型文件系统、安全与虚拟化',require('./systems-deck.cjs')]
}
const choice=Object.keys(themes).find(key=>process.argv.includes('--'+key))
const [subject,build]=choice?themes[choice]:['信号量与死锁',null]
ppt.title=subject+'的四次推演'
const navy='102D3B',paper='F6F9F7',teal='006C61',mint='78EAC7',amber='FFCF69',white='FFFFFF'
const font='Microsoft YaHei'
let ostep='https://pages.cs.wisc.edu/~remzi/OSTEP/threads-sema.pdf'
const little='https://greenteapress.com/semaphores/LittleBookOfSemaphores.pdf'
const lockdep='https://docs.kernel.org/locking/lockdep-design.html'
let key,chapter,n=0
function label(page,t,x,y,w,h,size,color,bold=false,align='left'){
  page.addText(t,{x,y,w,h,fontFace:font,fontSize:size,bold,color,align,margin:0,
    valign:'middle',paraSpaceBefore:0,paraSpaceAfter:0,lang:'zh-CN'})
}
function slide(title,tag,notes,dark=false,link=ostep){
  const p=ppt.addSlide()
  p.background={color:dark?navy:paper}
  label(p,chapter+'    /    '+tag,.48,.22,8.25,.43,17,dark?mint:teal)
  label(p,String(++n).padStart(2,'0'),8.84,.22,.67,.43,17,dark?mint:teal,false,'right')
  label(p,title,.46,.78,9.1,.85,35,dark?white:navy,true)
  p.addNotes(notes+'\n配套视频 '+key+'.mp4\n参考资料 '+link)
  return p
}
function shot(title,step,question,notes){
  const vtt=fs.readFileSync('media/'+key+'.vtt','utf8').trim().split(/\n\n+/)
  const t=vtt[step].split(' --> ')[1].split('\n')[0].split(':').reduce((t,u)=>t*60+Number(u),0)-.24
  const file='frames/'+key+'-'+step+'.jpg'
  execFileSync('ffmpeg',['-v','error','-y','-ss',String(t),'-i','media/'+key+'.mp4','-frames:v','1','-vf','crop=1280:508:0:84','-q:v','2',file])
  const p=slide(title,'第 '+step+' 步定格',notes,true,ostep)
  p.addImage({path:file,x:.48,y:1.83,w:9.04,h:3.588,altText:title+'，视频第 '+step+' 步'})
  label(p,question,.52,5.65,8.96,1.42,24,amber,true)
}
function table(title,intro,data,widths,end,notes,link=ostep){
  const p=slide(title,'逐步推演',notes,false,link)
  label(p,intro,.49,1.7,9.02,.85,20,teal)
  const rows=data.map((r,i)=>r.split('|').map((text,j)=>({text,options:{
     bold:!i||!j,color:!i?white:j===0?teal:navy,fill:!i?teal:i%2?'E5F1EE':white,align:!j?'left':'center'
  }})))
  p.addTable(rows,{x:.48,y:2.73,w:9.04,colW:widths,rowH:2.96/rows.length,
     fontFace:font,fontSize:18,margin:[.035,.09,.035,.09],valign:'middle',lang:'zh-CN',
     border:{type:'solid',pt:1,color:paper},autoPage:false,paraSpaceAfter:0,paraSpaceBefore:0})
  label(p,end,.49,5.86,9.02,1.23,21,navy,true)
}
function proof(title,claim,lines,end,notes,link=ostep){
  const p=slide(title,'推理与验证',notes,false,link)
  label(p,claim,.48,1.76,9.04,.92,24,teal,true)
  lines.forEach(([tag,t],i)=>{
    label(p,tag,.48,2.91+i*.95,1.55,.83,19,teal,true)
    label(p,t,2.07,2.91+i*.95,7.45,.83,19,navy)
  })
  label(p,end,.48,5.97,9.04,1.1,22,teal,true)
}
fs.mkdirSync('frames',{recursive:true})
function concurrency(){
key='07p'
chapter='同步   /   两槽缓冲区'
shot('明明有数据，为什么 F 为零？',8,'乙取出旧数据后，空位许可 E 会立刻增加吗？','先遮住下一步。E 数空位许可，F 数成品许可，M 保护队列修改。此刻两份许可都已被预留，空位要到第 11 步才归还。')
table('把两份预留也记入总数','E 数可用空位，F 数可用成品。甲预留空位，乙预留成品。',[
'操作完成后|E|F|甲预留|乙预留|总数','一空一满|1|1|0|0|2','甲执行 P(E)|0|1|1|0|2','乙执行 P(F)|0|0|1|1|2','甲写入新数据|0|0|1|1|2'
],[2.65,1,1,1.5,1.5,1.39],'每次成功申请，都把一份许可从可用列移到预留列。写入本身不发布许可。','用两张纸片代表两个名额。P 成功时移动纸片，数据写入时只改槽内容。让学生用纸片说明为什么 E 与 F 可以同时为零。')
table('取走数据和归还空位相隔几步？','甲已写入新数据并解锁。乙拿到 M，准备取走旧数据。',[
'操作完成后|槽 0|槽 1|E|F|预留者','乙取出旧数据|空|新|0|0|甲、乙','乙释放 M|空|新|0|0|甲、乙','乙执行 V(E)|空|新|1|0|甲','甲执行 V(F)|空|新|1|1|无'
],[2.8,1.32,1.32,.85,.85,1.9],'槽内容先变化，许可随后发布。只看空槽数量，会高估此刻还能成功申请几次。','对应第 9 到 12 步。乙先执行 V(E)，甲后执行 V(F) 是一种合法交错。两人预留的是名额，不绑定具体槽的身份。')
shot('数量守恒，双方却都走不动',16,'甲等空位，乙等互斥许可 M。哪一步让甲占着乙需要的资源？','满槽时甲先 P(M) 再 P(E)，乙成功执行 P(F) 后等 M。问学生调度器再多切换几次能否解开这个环。')
table('把等待移到临界区外','甲生产，乙消费。两人都先等条件，再进入临界区。',[
'阶段|甲的操作|乙的操作','申请名额|P(E)|P(F)','取得互斥许可|P(M)|P(M)','修改队列|写入并推进写指针|取出并推进读指针','解锁后发布|V(M) 后 V(F)|V(M) 后 V(E)'
],[2.52,3.26,3.26],'满槽时甲在第一步等待，乙仍能取得 M。空槽时乙在第一步等待，甲也能进入。','对照第 17 到 20 步。直接把空位交给等待的甲时，可用 E 仍为零，甲的预留变为一。')
proof('容量为 N 时，怎样检查许可？','E + F + 生产者预留数 + 消费者预留数 = N',[
['初始','每个名额属于空位或成品，两种预留数都为零。'],['申请','成功的 P 把可用许可转为预留。阻塞不扣第二次。'],['发布','V 结束一份预留，转为可用许可或直接交给等待者。']
],'只要没有重复发布或漏还，每一步都保持总数。','本页使用非负可用许可模型。预留从申请成功持续到对应发布为止，包含解锁至发布之间的时间。此式检查配额守恒，单凭等式不能证明没有死锁。')
proof('写入前取消，怎样归还许可？','甲已取得 E 和 M，尚未改动队列就决定取消。',[
['先检查','没有写入，也没有推进写指针，队列仍保持原状。'],['再释放','执行 V(M) 后执行 V(E)，把名额退回空位一侧。'],['错误分支','若误发 V(F)，消费者会收到一份不存在的成品。']
],'如果已改动队列，必须先恢复一致状态或完成提交。','这是受控取消案例，假定清理动作能可靠执行。不要把此顺序直接套在任意异步终止上。即使空位错误地转为成品，总数也可能仍然正确。')
key='07q'
chapter='同步   /   单车道桥'
shot('甲已经到出口，为什么还走不了？',7,'丙等桥，甲等共用计数锁。谁能先释放对方需要的许可？','登记数包含还没上桥的首车。西向的丙拿着共用计数锁等 B，东向的甲必须取得同一把锁才能退出。')
table('找出环上的两条等待关系','B 代表桥的方向许可。每侧首车申请，末车归还。',[
'参与方|已占用|还需要','东向车队的甲|桥许可 B|共用计数锁','西向首车丙|共用计数锁|桥许可 B','甲能否离桥|无法登记离开|等丙放锁','丙能否上桥|无法获得 B|等甲还桥'
],[2.85,3.04,3.15],'甲等丙，丙又等甲。增加处理器或让线程轮流运行，都无法打破这个等待环。','B 由车队共享，末车可能与首车不同。用允许跨线程发布的二元信号量表示 B。',little)
proof('把两边的登记锁分开','东向用东锁，西向用西锁。两边仍竞争同一个 B。',[
['登记','取得本侧锁并加一。若是首车，就在锁内申请 B。'],['过桥','拿到通行资格后释放本侧锁，同向后车可以加入。'],['离桥','取得本侧锁并减一。若是末车，归还 B，再解锁。']
],'丙持西锁等 B 时，甲仍能取得东锁办理离桥。','如果首车未获得 B 就先放开本侧锁，后车可能误以为车队已获通行权。锁内等 B 能阻止后车越过首车。',little)
table('桥上没有车，B 为什么还是零？','B 列只记录未分配的桥许可。西向的丙已登记。',[
'关键时刻|东登记|西登记|桥上车辆|B','乙加入东向|2|1|甲、乙|0','甲先离开|1|1|乙|0','乙把 B 交给丙|0|1|无|0','丙得到调度|0|1|丙|0','丙离开|0|0|无|1'
],[2.89,1.6,1.6,1.95,1],'丙已获许可时仍可能没有运行。登记数、实际占桥数和可用许可各有不同含义。','对应第 11 到 15 步。让学生分别指出桥空、许可空闲和丙开始执行的时刻。',little)
shot('有人不断通过，丙却一直等',19,'乙走之前丁赶到。若每次都赶在末车离开前来一辆东行车，丙会怎样？','这里不是全体死锁。只要东向登记始终不归零，就没有 V(B)，因此仅仅把 B 的等待队列改成先进先出也无济于事。')
proof('怎样给对向车队一次机会？','一旦对向有人排队，暂停接纳新的同向车辆。',[
['封住入口','在同一把状态锁内检查方向和等待人数，再决定放行。'],['保留出口','被挡住的车辆等待时释放状态锁，让桥上车辆离开。'],['交接方向','最后一车离桥时优先选择对向队首，并通知它重新检查。']
],'两边都有人等待时，轮流给队首通行机会。','这是另一种入口调度设计。空桥时显式指定下一方向，避免双方都因对侧有人等待而不走。用条件变量时要在循环内复查条件。讨论有界等待须假设每次通行有限、队内按序且调度公平。',little)
table('把同样的判断用在读写锁上','把一队东行车换成一批读者，把西向首车换成写者。',[
'问题|单车道桥|共享文档','谁可同时进入|同向车辆|多个读者','谁申请共享资格|同向首车|首位读者','谁释放共享资格|同向末车|末位读者','谁可能长期等|对向车辆|排队的写者'
],[2.84,3.1,3.1],'类比有边界。西向车辆之间也能结伴，两个写者却不能同时修改同一份文档。','追问怎样防止读者不断加入。写者取得入口许可后阻挡新读者，已有读者退出时不能再申请入口。',little)
key='07r'
chapter='同步   /   条件变量'
const cv='https://pages.cs.wisc.edu/~remzi/OSTEP/threads-cv.pdf'
const semaphores=ostep
ostep=cv
shot('甲被唤醒后，数据去了哪里？',7,'甲从等待中返回，手里已经有锁。现在能直接取数据吗？','参考 OSTEP 第 30 章。这里有两个消费者、一个生产者、一个槽。先问甲收到通知时谁持锁，再看返回时槽里还有没有数据。')
table('锁能保护操作，却不预留数据','甲、乙消费，丙生产。三人用同一个 M 保护槽。',[
'执行到哪里|持锁者|槽内件数|甲的状态','甲等非空|无|0|等待通知','丙放入并通知|丙|1|等锁','乙先拿锁取走|乙|0|等锁','甲从等待中返回|甲|0|可重新检查'
],[3.12,1.6,1.78,2.54],'通知到达时槽里有一件，甲重新拿到锁时槽却已空。两个时刻之间，乙改变了共享状态。','让学生用手遮住最后一行再推断。等待时释放锁，等待返回前重新取得锁。通知者在此例中仍持有 M。',cv)
proof('为什么要用 while 重新检查？','消费者只有在持锁且槽内件数大于零时才能取。',[
['检查','拿到 M，若槽空，就等待“非空”并原子地释放 M。'],['返回','等待返回时已重新持有 M，再检查槽内件数。'],['取出','槽里有数据才取走，通知“非满”，最后解锁。']
],'只用 if 检查一次，甲就可能在乙取走数据后取空槽。','对照 OSTEP 第 30 章图 30.10。这里即使没有虚假唤醒，也必须在循环中重新检查。生产者对满槽做对称处理。',cv)
shot('已经循环检查，为什么还会停住？',16,'甲取走数据后，通知恰好选中了乙。此时谁最需要收到通知？','接着播放第 17 步。乙和甲都因槽空进入等待，丙还在睡。反例假设每次只通知一人，没有后续外部通知或虚假唤醒。')
table('同一条队列可能叫醒错误的一方','每次只通知一人。队列中既有消费者，也有生产者。',[
'时刻|槽内件数|等数据|等空位','甲乙等数据|0|甲、乙|无','丙放入并通知甲|1|乙|无','丙再次生产受阻|1|乙|丙','甲取出却通知乙|0|无|丙','乙与甲相继等待|0|乙、甲|丙'
],[3.35,1.75,2,1.94],'空位已经出现，能使用它的丙却还在睡。循环检查保护了数据，仍缺少正确的通知。','表中“等数据”和“等空位”是同一条件变量的两类等待原因。获通知后等待重新取锁的线程不再计入两列。',cv)
table('两条等待队列共用一把锁','单槽容量为 1。检查、修改和通知都在 M 保护下完成。',[
'阶段|消费者|生产者','等待条件|槽空就等非空|槽满就等非满','重新取得锁|再检查是否有数据|再检查是否有空位','修改槽|取出一件|放入一件','通知对象|通知等非满的线程|通知等非空的线程'
],[2.24,3.40,3.40],'条件变量决定叫谁，循环检查决定能否继续。两者分别解决不同问题。','参考 OSTEP 第 30 章图 30.12 和 30.14。谓词由共享状态决定，两个条件变量都配合同一把锁。',cv)
table('信号量和条件变量能互换吗？','假设只有一次发布或通知，且此时还没有等待者。',[
'观察点|成品信号量|非空条件变量','无人等待|V 增加许可|通知不会留下名额','稍后到达|P 可取得许可|先在锁内检查槽','状态存放处|许可计数|受锁保护的共享状态','取出之前|申请许可并保护队列|持锁确认槽非空'
],[2.36,3.34,3.34],'条件变量的通知不会累积。只要数据还在，后来者检查条件后仍能直接取出。','迁移题，若生产者先运行，消费者是否一定要睡一次？参考 OSTEP 第 30 和 31 章。已有成品时无需等待。',cv)
ostep=semaphores
key='08p'
chapter='死锁   /   哲学家就餐'
shot('沿着等待关系走一圈',4,'每人都已拿到左筷。顺着甲正在等的那根筷子，能走回甲吗？','每根筷子只有一份，所有人都在等右筷，拿到两根才能进餐并释放。等待关系为甲、乙、丙、丁、戊、甲。')
table('先找出哪一条边能被打断','筷子按顺时针编号。戊的相邻筷子是 5 号和 1 号。',[
'就餐者|已持有|正在等|要等谁','甲|1|2|乙','乙|2|3|丙','丙|3|4|丁','丁|4|5|戊','戊|5|1|甲'
],[2.26,2.26,2.26,2.26],'如果戊还在门外，丁要的 5 号就空着。丁吃完后，丙需要的 4 号也会空出来。','先让学生删去一行，检查哪里出现了可用资源。这里只针对每根筷子一份的模型。')
shot('只发四份入场许可',8,'丁拿到了两根筷子。一次成功运行，能保证其他执行顺序也不会死锁吗？','让学生先给出一个反例尝试。说明入场许可必须在取筷之前申请，归还两根筷子后才能释放。')
proof('为什么四份入场许可足够？','统一先拿左筷时，持筷等待只能指向下一位。',[
['假设','如果形成死锁环，环上每人都持左筷、等右筷。'],['沿环走','每次只能前进一位。绕回起点，必须经过五个人。'],['找矛盾','取筷前先申请入场许可，最多四人能同时在场。']
],'一般地，N 人围桌且规则相同，可把上限设为 N−1。','门外者不持筷，不能在等待环上。假定进餐者会归还两根筷子，且没有额外资源依赖。证明只排除死锁，不承诺公平性。',little)
shot('撤掉门槛，统一按编号取筷',15,'甲到丁都先申请小号筷子。戊是先取 5 号，还是先取 1 号？','先取 1 号。哪怕甲持有 1 号，戊也只会空手等，5 号仍可供丁申请。')
proof('假设存在等待环，哪里矛盾？','每个人先申请小号筷子，再申请大号筷子。',[
['记录编号','沿环记下每个人持有的筷子编号。'],['比较相邻项','下一人持有我正在等的筷子，编号必定更大。'],['回到起点','若能回到第一人，就要求起点编号大于它自己。']
],'严格递增的编号无法首尾相接，因此不会形成等待环。','只考虑这组受统一顺序约束的资源。空手等第一根的人没有持有环上资源，无法构成环。')
table('内核怎样发现潜在的等待环？','Linux 的 lockdep 会记录锁类之间的依赖关系。',[
'观察到的路径|新增依赖|判断','持有 A 再申请 B|A → B|先记录','持有 B 再申请 C|B → C|出现间接依赖','持有 C 再申请 A|C → A|可能形成环','统一按 A、B、C 取锁|只从小到大|排除这类环'
],[3.58,2.52,2.94],'观察到潜在环时，三条路径未必正在同时执行。没看到报警也无法证明未执行的路径安全。','简化为普通互斥锁类，忽略读写模式、中断上下文和子类。lockdep 检查已观察到的锁依赖，不能据此证明无饥饿。',lockdep)
return [
 ['第 30 章   条件变量','比较图 30.10 与 30.12，为什么还要分开两类等待者？',cv],
 ['第 31 章   信号量','重排生产者的申请顺序，找出让消费者无法取走数据的那一步。',ostep],
 ['第 32 章   常见并发错误','对照资源顺序和循环等待，画出一个包含三把锁的依赖环。','https://pages.cs.wisc.edu/~remzi/OSTEP/threads-bugs.pdf']
]
}
const sources=build?build({shot,table,proof,
  topic(id,name,url){key=id;chapter=name;ostep=url}
}):concurrency()
const read=ppt.addSlide()
read.background={color:navy}
label(read,'操作系统   /   '+(choice?subject:'并发')+'阅读',.48,.28,9,.45,18,mint)
label(read,'从课堂反例回到教材',.48,.89,9,.8,35,white,true)
label(read,'Operating Systems: Three Easy Pieces',.48,1.88,9,.66,24,amber)
for(const [i,[name,task,url]] of sources.entries()){
 const y=sources.length===4?2.62+i*1.16:2.8+i*1.33
 label(read,name,.48,y,7,.47,21,mint,true)
 read.addText('阅读原文',{x:7.6,y,w:1.9,h:.47,fontFace:font,fontSize:18,color:white,margin:0,align:'right',hyperlink:{url}})
 label(read,task,.48,y+.54,9.05,.63,18,white)
}
read.addNotes('Remzi H. Arpaci-Dusseau 与 Andrea C. Arpaci-Dusseau 著。课堂例题与动画为本课程独立设计。\n'+sources.map(r=>r[2]).join('\n'))
if(n!==28)throw Error('incomplete supplement')
ppt.writeFile({fileName:'media/'+(choice||'deep')+'.pptx',compression:true}).catch(err=>{console.error(err);process.exitCode=1})
