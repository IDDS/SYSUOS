import rows from './competitions.tsv?raw'

export const tracks = [
  {name:'内核实现', label:'全国赛 · 内核实现', list:'https://github.com/oscomp/os-competition-info/blob/main/os-kernel-winners.md'},
  {name:'功能挑战', label:'全国赛 · 功能挑战', list:'https://github.com/oscomp/os-competition-info/blob/main/os-funtion-winners.md'},
  {name:'区域赛', label:'操作系统设计赛 · 区域赛'},
  {name:'嵌入式 GUI', label:'RT-Thread · 嵌入式 GUI', list:'https://api.rt-thread.io/announcement.html'}
]

export const works = rows.trim().split(/\r?\n/).slice(1).map(line => {
  const [origin, track, date, result, school, team, title, tags, url, task, entry] = line.split('\t')
  const category = tracks.find(item => item.name === track)!
  const source = origin === '赛事名单' ? category.list : url
  return {
    title, track, origin, year:Number(date), school, team, result, topics:tags.split(','),
    competition:[school, date, category.label, result].filter(Boolean).join(' · '),
    url, task:task || undefined, entry, source
  }
})
