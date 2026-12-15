import rows from './knowledge.tsv?raw'
import core from './core.tsv?raw'
export const coreTopics=new Map(core.trim().split(/\r?\n/).map(row=>{
  const [id,name,aliases,setup]=row.split('\t')
  return [name,{id,aliases,setup}]
}))
export const helloSections=new Map([
  ['Hello World',0],['ELF 装入',3],['动态链接',4],['系统调用约定',6],['伪终端',7],['进程回收',8]
])
export const topics = rows.trim().split('\n').map(line => {
  const [name, ch, parent, next, explanation, question, book] = line.trim().split('\t')
  return {name, ch:Number(ch), parent, next:next.split(','), explanation, question, book}
})
export function topicChapter(topic:typeof topics[number],chapters:string[]){
  const titles=chapters.filter(title=>title.startsWith('第 '+topic.ch+' 章'))
  if(topic.ch===4) {
    const part=['进程间通信','管道','共享页与同步'].includes(topic.name)?'part2':'part1'
    return titles.find(t=>t.endsWith(part)) || titles[0] || ''
  }
  const keyword=['访问控制','最小权限','文件创建掩码'].includes(topic.name)?'安全':'虚拟化'
  return titles.find(t=>t.includes(keyword)) || titles[0] || ''
}
export function quizPrompt(name:string){
  return '请根据本课“'+name+'”的知识点考我一道题。一次只问一题，等我回答后再点评，并给出课件出处。'
}
export const systems:[string, string, number[]][]=[
  ['xv6 · 进程与调度','https://github.com/mit-pdos/xv6-riscv/blob/riscv/kernel/proc.c',[1,2,4,5,6]],
  ['xv6 · 中断与异常','https://github.com/mit-pdos/xv6-riscv/blob/riscv/kernel/trap.c',[3,10,12]],
  ['xv6 · 地址映射','https://github.com/mit-pdos/xv6-riscv/blob/riscv/kernel/vm.c',[9,10]],
  ['xv6 · 文件系统','https://github.com/mit-pdos/xv6-riscv/blob/riscv/kernel/fs.c',[11,13,14,15]],
  ['Linux · 调度器','https://github.com/torvalds/linux/tree/master/kernel/sched',[4,5,6,7,8]],
  ['Linux · 内存管理','https://github.com/torvalds/linux/blob/master/mm/memory.c',[9,10,16]],
  ['rCore · Rust 教学内核','https://github.com/rcore-os/rCore-Tutorial-v3',[1,2,3,4,5,7,8,9,10,12,13,14]],
  ['ArceOS · 模块化内核','https://github.com/arceos-org/arceos',[1,2,3,16]],
  ['RT-Thread · 进程间通信','https://github.com/RT-Thread/rt-thread/blob/master/src/ipc.c',[4,5,7,8,12]],
  ['FreeRTOS · 任务管理','https://github.com/FreeRTOS/FreeRTOS-Kernel/blob/main/tasks.c',[3,5,6,7,8]],
  ['FreeBSD · 文件系统实现','https://github.com/freebsd/freebsd-src/tree/main/sys/fs',[11,12,13,14,15]]
]
