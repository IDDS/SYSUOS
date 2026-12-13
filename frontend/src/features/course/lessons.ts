import rows from './lessons.json'
import examples from './cases.json'
import extensions from './extensions.json'

export const lessons=rows.map(row=>{
  const first=rows.find(item=>item.slide===row.slide)!
  const extension=extensions.find(item=>item.key===first.id)!
  const example=examples[row.id as keyof typeof examples]
  return {...row,...example,extension,showDeck:'./lessons/show-unit-'+first.id+'.pptx',deck:'./lessons/unit-'+first.id+'.pptx'}
})
export type Lesson=typeof lessons[number]
export const units=Array.from(new Set(lessons.map(item=>item.number)),number=>{
  const videos=lessons.filter(item=>item.number===number)
  const name=number===4?'进程':number===16?'安全与虚拟化':videos[0].slide.split(' · ')[1]
  const materials=videos.filter(item=>item.id===item.extension.key)
  return {number,name,videos,materials}
})
export const clock=(seconds:number)=>Math.floor(seconds/60)+':'+String(Math.floor(seconds%60)).padStart(2,'0')
