import rows from './lessons.json'
import examples from './cases.json'
import extensions from './extensions.json'

export const supplements=[
  {name:'并发精讲',chapters:[7,8],file:'deep',title:'同步与死锁精讲'},
  {name:'内存精讲',chapters:[9,10],file:'memory',title:'内存管理精讲'},
  {name:'存储精讲',chapters:[11,12],file:'storage',title:'存储与输入输出精讲'},
  {name:'文件系统精讲',chapters:[13,14],file:'files',title:'文件系统精讲'},
  {name:'系统综合精讲',chapters:[15,16],file:'systems',title:'典型文件系统、安全与虚拟化精讲'}
].map(s=>({...s,href:'./lessons/'+s.file+'.pptx',download:s.title+'.pptx'}))

export const lessons=rows.map(row=>{
  const first=rows.find(item=>item.slide===row.slide)!
  const extension=extensions.find(item=>item.key===first.id)!
  const example=examples[row.id as keyof typeof examples]
  const focus="focus" in example ? example.focus : undefined
  const pauseStep="pauseStep" in example ? example.pauseStep : undefined
  const quiz="quiz" in example ? {
    ...example.quiz,
    prompt:"prompt" in example.quiz ? example.quiz.prompt : focus![Math.floor((example.pauseStep-1)/2)]
  } : undefined
  const coreDeck=row.series==='核心微课'?'./lessons/core-'+row.id.slice(0,2)+'.pptx':undefined
  return {...row,...example,coreDeck,supplement:supplements.find(s=>s.name===row.series),quiz,focus,pauseStep,extension,showDeck:'./lessons/show-unit-'+first.id+'.pptx',deck:'./lessons/unit-'+first.id+'.pptx'}
})
export type Lesson=typeof lessons[number]
export const units=Array.from(new Set(lessons.map(item=>item.number)),number=>{
  const videos=lessons.filter(item=>item.number===number)
  const name=number===4?'进程':number===16?'安全与虚拟化':videos[0].slide.split(' · ')[1]
  const materials=videos.filter(item=>item.id===item.extension.key)
  return {number,name,videos,materials}
})
export const clock=(seconds:number)=>Math.floor(seconds/60)+':'+String(Math.floor(seconds%60)).padStart(2,'0')
