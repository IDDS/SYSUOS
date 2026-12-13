import explanations from './relations.tsv?raw'
import {topics, systems, topicChapter} from './knowledge'
import {sourcesFor} from './kernelSources'
import {works} from './competitions'

export const concepts=new Map(topics.map(topic=>[topic.name,topic]))
export const chapters=[
  '计算机系统概述','操作系统结构','中断和异常','进程','线程','CPU 调度','同步','死锁',
  '物理内存管理','虚拟内存管理','大容量存储','I/O 系统','文件系统','文件系统实现','典型文件系统','安全与虚拟化'
].map((title,index)=>({title,number:index+1,items:topics.filter(topic=>topic.ch===index+1)}))

// Prerequisites are directed. A relationship suggested in both directions is one association.
type Edge={from:string,to:string,kind:'prerequisite'|'association',reason?:string}
const key=(a:string,b:string)=>[a,b].sort().join('|')
const edges=new Map<string,Edge>()
for(const {name,parent} of topics){
  if(parent!=='-')edges.set(key(parent,name),{from:parent,to:name,kind:'prerequisite'})
}
for(const {name,next} of topics){
  for(const dest of next){
    if(!edges.has(key(name,dest)))edges.set(key(name,dest),{from:name,to:dest,kind:'association'})
  }
}

// Notes can also define an additional association between two existing concepts.
for(const line of explanations.trim().split('\n')){
  const [from,to,reason]=line.trim().split('\t')
  const id=key(from,to)
  edges.set(id,{...(edges.get(id) || {from,to,kind:'association'}),reason})
}
export const relations=[...edges.values()]

// Only the shared course catalogue belongs in this file. Do not export session or growth state.
export function graphData(slides:string[]){
  return {
    course:'操作系统',
    chapters:chapters.map(({number,title})=>({number,title})),
    nodes:topics.map(t=>({
      id:t.name,chapter:t.ch,
      sources:sourcesFor(t.name).map(({name,revision,file,line,symbol,kind,note,url})=>({name,revision,file,line,symbol,kind,note,url})),
      description:t.explanation,question:t.question,
      slides:topicChapter(t,slides),reading:'https://pages.cs.wisc.edu/~remzi/OSTEP/'+t.book+'.pdf'
    })),
    edgeTypes:{prerequisite:'建议先学 from 再学 to',association:'双向关联'},
    edges:relations,
    systems:systems.map(([title,url,chapters])=>({title,url,chapters})),
    projects:works
  }
}

export function prerequisites(name:string){
  const path:string[]=[]
  let current=concepts.get(name)
  while(current && !path.includes(current.name)){
    path.unshift(current.name)
    current=concepts.get(current.parent)
  }
  return path
}

export function connections(name:string){
  return relations.filter(e=>e.from===name || e.to===name).map(e=>{
    const forward=e.from===name
    const target=forward?e.to:e.from
    const role=e.kind==='association'?'关联':forward?'进阶':'先学'
    return {target,role,reason:e.reason,ch:concepts.get(target)!.ch}
  })
}
export type Connection=ReturnType<typeof connections>[number]

export function relationNote(from:string,to:string){
  return edges.get(key(from,to))?.reason
}

// Breadth-first search finds a minimum-hop connection. Prerequisites can also be
// followed backwards for review, so this route is distinct from the study path.
export function findRoute(start:string,end:string){
  if(!concepts.has(start) || !concepts.has(end))return []
  const queue=[start]
  const previous=new Map<string,string>([[start,'']])
  for(const name of queue){
    if(name===end)break
    for(const {target} of connections(name)){
      if(previous.has(target))continue
      previous.set(target,name)
      queue.push(target)
    }
  }
  if(!previous.has(end))return []
  const route:string[]=[]
  for(let current=end;current;current=previous.get(current) || '')route.unshift(current)
  return route
}
