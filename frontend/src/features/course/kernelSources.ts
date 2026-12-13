import table from './code.tsv?raw'

const kernels = {
  xv6: {name:'xv6', repo:'mit-pdos/xv6-riscv', revision:'fa2ddcb7ca87a77af579380a6eafd5aff163b44f', label:'RISC-V · fa2ddcb', license:'LICENSE'},
  rcore: {name:'rCore', repo:'rcore-os/rCore-Tutorial-v3', revision:'3b1bc659ffdbbe0dcf457ddd81ed45261bf3dc75', label:'ch8 · 3b1bc65', license:'LICENSE'},
  linux: {name:'Linux', repo:'torvalds/linux', revision:'adc218676eef25575469234709c2d87185ca223a', label:'v6.12', license:'COPYING'}
}
export type Kernel = keyof typeof kernels
export const sources = table.trim().split(/\r?\n/).slice(1).map(row=>{
  const [id,file,start,symbol,tags,note,kind] = row.split('\t')
  const kernel = id as Kernel
  const {name,repo,revision,label,license} = kernels[kernel]
  const line = Number(start)
  const root = './code/'+kernel+'/'
  return {
    kernel,name,revision,label,file,line,symbol,note,kind,topics:tags.split(','),
    url:'https://github.com/'+repo+'/blob/'+revision+'/'+file+'#L'+line,
    local:root+file+'.txt', license:root+license+'.txt'
  }
})
export type SourceEntry = typeof sources[number]
export function sourcesFor(topic:string){
  return sources.filter(entry=>entry.topics.includes(topic))
    .sort((a,b)=>Number(a.kind==='对照')-Number(b.kind==='对照'))
}
