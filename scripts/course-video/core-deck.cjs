// Companion to decks.cjs. Run in the remote render directory with media/ mounted read-only.
const fs=require('node:fs')
const path=require('node:path')
const {execFileSync}=require('node:child_process')
const assert=require('node:assert/strict')
const Pptx=require('pptxgenjs')
const data=path.resolve(__dirname,'../../frontend/src/features/course')
const rows=file=>fs.readFileSync(file,'utf8').trim().split(/\r?\n/).map(r=>r.split('\t'))
const catalog=require(data+'/lessons.json').filter(v=>v.series==='核心微课').sort((a,b)=>a.sequence-b.sequence)
const examples=require(data+'/cases.json')
const core=new Map(rows(data+'/core.tsv').map(([key,name,,setup])=>[key,{name,setup}]))
const principles=new Map(rows(data+'/knowledge.tsv').map(r=>[r[0],r[4]]))
const readings=rows(path.join(__dirname,'core-reading.tsv'))
const names='计算机系统概述 操作系统结构 中断和异常 进程 线程 处理器调度 同步 死锁 物理内存管理 虚拟内存管理 大容量存储 输入输出系统 文件系统 文件系统实现 典型文件系统 安全与虚拟化'.split(' ')
const out='core-output'
fs.mkdirSync(out,{recursive:true})
fs.mkdirSync('frames',{recursive:true})
const navy='102C3C', mint='72E6CB', teal='00685F', white='FFFFFF', gold='FFDA84', paper='F6FAF9'
function label(s,value,x,y,w,h,fontSize,color,bold=false,extra={}){
  assert.ok(value && x>=0 && y>=0 && x+w<=13.334 && y+h<=7.5,value)
  s.addText(value,{x,y,w,h,fontFace:'Microsoft YaHei',lang:'zh-CN',fontSize,bold,color,
    margin:0,align:'left',valign:'middle',paraSpaceBefore:0,paraSpaceAfter:0,wrap:true,...extra})
}
const mediaDir=process.env.LESSON_MEDIA || 'media'
const timestamps=v=>fs.readFileSync(mediaDir+'/'+v.id+'.vtt','utf8').trim().split(/\n\n+/).slice(1)
  .map(s=>s.split('\n')[0].split(' --> ')[1].split(':').reduce((t,x)=>60*t+Number(x),0))
function picture(s,v,step){
  const file='frames/core-'+v.id+'-'+step+'.jpg'
  const time=timestamps(v)[step-1]-.17
  if(!fs.existsSync(file)||fs.statSync(file).mtimeMs<fs.statSync(mediaDir+'/'+v.id+'.mp4').mtimeMs)
    execFileSync('ffmpeg',['-v','error','-nostdin','-y','-ss',time.toFixed(3),'-i',mediaDir+'/'+v.id+'.mp4',
      '-vf','crop=1280:350:0:184','-frames:v','1','-q:v','2',file])
  s.addImage({path:file,x:.65,y:2.47,w:12.03,h:3.29,altText:v.title+' 第 '+step+' 步'})
}
function title(s,title,color){label(s,title,.65,.70,12.03,.84,36,color,true,{wrap:false})}
function strap(s,n,kind,page,color){
  label(s,'第 '+n+' 章    '+names[n-1]+'     /     '+kind,.65,.14,10.6,.46,18,color)
  label(s,String(page).padStart(2,'0'),11.56,.14,1.12,.46,18,color,false,{align:'right'})
}
const precise={
  '09t':['页号占 20 位，每个表项占 4 字节，整张表有多大？','1 MiB','4 MiB'],
  '14s':['下层块和槽位都从 0 编号，编号 6 落在哪里？','块号 1，槽号 2','块号 2，槽号 1'],
  '10u':['用全局最近最少使用策略，会淘汰哪一页？','右侧的丙页','左侧的甲页'],
  '04t':['乙等到许可后读取共享页，能读到多少？','42','初始值 0'],
  '06u':['时刻 2，乙在 5 截止，甲在 8 截止。谁先运行？','乙','甲'],
  '13u':['下一次普通读取会得到什么？','字母 C','文件结束'],
  '01u':['按小端序存放，地址 100 中的字节值是多少？','1','2'],
  '10s':['一次缺页总耗时 1 毫秒，平均每次访问约需多久？','200 纳秒','100 纳秒']
}
function exercise(ppt,v,page){
  const {name,setup}=core.get(v.id),ex=examples[v.id],q=ex.quiz
  const [question,...options]=precise[v.id]||[q.prompt,...q.options]
  assert.equal(options.length,2)
  const prompt=ppt.addSlide()
  prompt.background={color:navy}
  strap(prompt,v.number,'课堂预测',page,mint)
  title(prompt,name,white)
  label(prompt,setup,.65,1.54,12.03,.86,21,white)
  picture(prompt,v,ex.pauseStep)
  label(prompt,question,.65,5.84,12.03,.70,24,gold,true)
  label(prompt,'A.  '+options[0]+'            B.  '+options[1],.65,6.63,12.03,.60,22,white)
  prompt.addNotes('配套动画《'+v.title+'》第 '+ex.pauseStep+' 步。请先根据图中的状态说明判断依据。')
  const reveal=ppt.addSlide()
  reveal.background={color:paper}
  strap(reveal,v.number,name+'    /    推演结果',page+1,teal)
  title(reveal,'答案 '+(q.correct?'B':'A')+'    '+options[q.correct],navy)
  label(reveal,q.explanation,.65,1.54,12.03,.86,21,navy)
  picture(reveal,v,q.throughStep)
  label(reveal,principles.get(name),.65,5.89,12.03,1.38,23,teal,true)
  reveal.addNotes(v.title+'\n'+setup+'\n'+question+'\n'+q.explanation+'\n'+principles.get(name))
}
function applied(ppt,n,page){
  const [source,question,setup,analysis,follow,url]=readings[n-1]
  const s=ppt.addSlide()
  s.background={color:paper}
  strap(s,n,'系统实例',page,teal)
  title(s,question,navy)
  for(const [i,entry] of [['场景',setup],['推演',analysis],['追问',follow]].entries()){
    const y=1.85+1.46*i
    label(s,entry[0],.65,y,1.44,1.17,24,teal,true)
    label(s,entry[1],2.22,y,10.46,1.17,23,navy)
  }
  label(s,source+'    阅读原文',.65,6.63,12.03,.53,18,teal,false,{hyperlink:{url}})
  s.addNotes(source+'\n'+url+'\n'+follow)
}
async function build(n=0){
  const ppt=new Pptx()
  ppt.layout='LAYOUT_WIDE'
  ppt.author='操作系统课程组'
  ppt.title=n?'第 '+n+' 章  '+names[n-1]:'操作系统核心微课'
  let page=1
  if(!n){
    const s=ppt.addSlide()
    s.background={color:navy}
    label(s,'操作系统核心微课',.83,2.0,11.7,1.33,60,white,true)
    label(s,'从第一条指令到容器中的进程',.86,3.63,11.7,.81,30,mint)
    label(s,'16 章     /     48 道课堂预测题     /     16 个系统实例',.86,6.1,11.7,.62,20,white)
    page++
  }
  const chapters=n?[n]:names.map((_,i)=>i+1)
  for(const number of chapters){
    const group=catalog.filter(v=>v.number===number)
    assert.equal(group.length,3)
    for(const v of group){exercise(ppt,v,page);page+=2}
    applied(ppt,number,page++)
  }
  await ppt.writeFile({fileName:out+'/core'+(n?'-'+String(n).padStart(2,'0'):'')+'.pptx',compression:true})
}
async function walkthrough(){
  const ppt=new Pptx()
  ppt.layout='LAYOUT_WIDE'
  ppt.author='操作系统课程组'
  ppt.title='Hello World! 从启动到进程回收'
  const v=require(data+'/lessons.json').find(row=>row.id==='01v')
  const cover=ppt.addSlide()
  cover.background={color:navy}
  label(cover,'Hello World!',.8,1.82,11.7,1.35,64,white,true)
  label(cover,'从一行命令到终端显示',.85,3.45,11.6,.88,35,mint)
  label(cover,'Linux  /  x86-64     ·     交互式 Bash     ·     动态链接的 C 程序',.85,6.1,11.6,.56,19,white)
  const topics=[
    [3,'怎样把 C 程序变成可执行文件？','预处理得到 .i，编译得到 .s，汇编得到 .o，最后再链接。','gcc -S 生成汇编文本。要得到能参与链接的目标文件，还需执行 gcc -c。'],
    [7,'程序入口为什么和 main 不一样？','用 readelf 核对入口，用 objdump 查看 main 中的调用。','本次构建的入口偏移是 0x1060，main 在 0x1149。运行地址还要加上装载基址。'],
    [10,'谁创建了运行程序的子进程？','在交互式 Bash 中运行 ./hello，追踪父子进程的调用顺序。','父进程建立前台作业并用 wait4 等待。子进程保留标准描述符，准备执行新程序。'],
    [13,'execve 成功后，进程号变了吗？','子进程请求执行 ./hello。内核检查权限并根据 ELF 程序头建立映射。','进程号仍是 1616967。原程序映像被替换，控制权先交给 ELF 指定的动态链接器。'],
    [18,'为什么关闭文件后仍能用共享库？','动态链接器用 openat 打开共享库，用 read 读文件头，再请求 mmap 建立映射。','close 释放文件描述符。已有映射仍然有效，直到程序撤销映射或地址空间被释放。'],
    [23,'取指时发生缺页，一定要读盘吗？','这里推演可能的缺页路径。系统调用记录无法确定每次取指是否缺页。','缺页时如果文件页在页缓存中，内核可直接建立映射。即使快表未命中，也可能查到有效页表项。'],
    [27,'两个数字 1 分别表示什么？','Linux x86-64 的系统调用约定把调用号和参数放在不同的寄存器中。','RAX 中的 1 选择 write，RDI 中的 1 代表标准输出。RSI 指向缓冲区，RDX 保存长度 13。'],
    [32,'为什么这行输出写了 13 字节？','puts 把换行加在字符串末尾。写入端接受数据后，终端模拟器还要从主端取走并绘制。','12 个字符含一个空格，再加 1 个换行。字符串末尾的零不写出，返回 13 也不保证已经显示。'],
    [36,'父进程怎样知道程序已正常退出？','main 返回 0，运行库处理退出工作后调用 exit_group。父进程恢复等待调用。','wait4 返回子进程号，退出状态为 0。命令解释器重新接管前台终端，显示提示符。'],
    [39,'两份程序共用一个核心，谁先写？','这是一个可能的调度顺序。两份程序各自保存寄存器状态，共用一个逻辑处理器。','甲启动后被抢占，乙先写。若两行文字完全相同，可以用追踪记录中的进程号辨认写入者。']
  ]
  const times=timestamps(v)
  for(const [i,[step,heading,lead,answer]] of topics.entries()){
    const s=ppt.addSlide()
    const stamp=Math.floor(v.chapters[i].time)
    s.background={color:paper}
    strap(s,1,'Hello World   /   '+v.chapters[i].title,i+2,teal)
    title(s,heading,navy)
    label(s,lead,.65,1.54,12.03,.86,21,navy)
    const file='frames/hello-'+step+'.jpg'
    execFileSync('ffmpeg',['-v','error','-nostdin','-y','-ss',String(times[step-1]-.18),'-i',mediaDir+'/01v.mp4',
      '-vf','crop=1216:356:32:156','-frames:v','1','-q:v','2',file])
    s.addImage({path:file,x:.65,y:2.46,w:12.03,h:3.52,altText:v.chapters[i].title})
    label(s,answer,.65,6.01,12.03,1.35,22,teal,true)
    s.addNotes('配套视频 '+Math.floor(stamp/60)+':'+String(stamp%60).padStart(2,'0')+'  '+heading+'\n'+answer+'\n实验环境、复现命令和手册链接见 HelloWorld.md。')
  }
  await ppt.writeFile({fileName:out+'/hello.pptx',compression:true})
}
async function main(){
  if(process.argv.includes('--hello'))return walkthrough()
  assert.equal(core.size,48)
  assert.equal(readings.length,16)
  await build()
  for(let n=1;n<=16;n++)await build(n)
}
main().catch(error=>{console.error(error);process.exitCode=1})
