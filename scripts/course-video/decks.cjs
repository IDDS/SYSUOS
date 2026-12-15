// Run from the remote render directory, with media/ and frontend/ available.
const fs=require('node:fs')
const {execFileSync}=require('node:child_process')
const assert=require('node:assert/strict')
const Pptx=require('pptxgenjs')
// The 4:3 deep dives have separate, editable teaching pages in deep-deck.cjs.
const allVideos=require('../../frontend/src/features/course/lessons.json')
// Preserve lecture references. Core exercises and the Linux walkthrough have separate materials.
const videos=allVideos.filter(v=>!v.series?.endsWith('精讲') && v.series!=='核心微课' && v.id!=='01v')
const extras=require('../../frontend/src/features/course/extensions.json')
const answers=require('../../frontend/src/features/course/cases.json')
const reading={
  '02a':'https://man7.org/linux/man-pages/man2/read.2.html',
  '04a':'https://man7.org/linux/man-pages/man2/fork.2.html',
  '04b':'https://man7.org/linux/man-pages/man7/pipe.7.html',
  '08a':'https://docs.kernel.org/locking/lockdep-design.html',
  '12a':'https://docs.kernel.org/core-api/dma-api-howto.html',
  '13b':'https://man7.org/linux/man-pages/man2/open.2.html',
  '14b':'https://docs.kernel.org/filesystems/ext4/journal.html',
  '15a':'https://man7.org/linux/man-pages/man2/unlink.2.html',
  '15b':'https://docs.kernel.org/filesystems/ext4/ifork.html',
  '16b':'https://docs.kernel.org/virt/kvm/x86/mmu.html'
}
const slides=new Set(videos.map(v=>v.slide))
assert.equal(slides.size,18)
assert.equal(videos.length,128)
assert.equal(Object.keys(answers).length,allVideos.length)
fs.mkdirSync('frames',{recursive:true})
for(const v of videos){
  const cues=fs.readFileSync('media/'+v.id+'.vtt','utf8').trim().split(/\n\n+/).slice(1)
  const end=cues[/[cf-o]$/.test(v.id)?8:/[de]$/.test(v.id)?6:4].split('\n')[0].split(' --> ')[1].split(':').reduce((t,x)=>t*60+Number(x),0)
  const jpg='frames/'+v.id+'.jpg'
  execFileSync('ffmpeg',['-v','error','-y','-ss',String(v.id==='fault'?152:end-0.65),'-i','media/'+v.id+'.mp4','-frames:v','1','-q:v','2',jpg])
}
const navy='102C3C', mint='72E6CB', ink='142E41', teal='00685F'
function label(page,text,x,y,w,h,fontSize,color,opts={}){
  page.addText(text,{x,y,w,h,fontFace:'Microsoft YaHei',lang:'zh-CN',fontSize,color,
    margin:0,align:'left',valign:'middle',paraSpaceBefore:0,paraSpaceAfter:0,breakLine:false,...opts})
}
async function deck(units,filename,cover=false){
  const ppt=new Pptx()
  ppt.layout='LAYOUT_WIDE'
  ppt.author='操作系统课程组'
  ppt.title=cover?'操作系统 · 动画微课':units[0]
  if(cover){
    const page=ppt.addSlide()
    page.background={color:navy}
    label(page,'操作系统',0.84,1.9,11.65,1.4,68,'FFFFFF',{bold:true})
    label(page,'从开机引导到进程隔离',0.88,3.6,11.6,.74,32,mint)
    label(page,'16 章   /   '+videos.length+' 部动画微课配套讲义',.89,6,11.5,.55,18,'D4E3F1')
  }
  for(const unit of units){
    const list=videos.filter(v=>v.slide===unit)
    const ext=extras.find(e=>e.key===list[0].id)
    assert(ext)
    const unitName=unit.replace('-part1','（上）').replace('-part2','（下）')
    for(const v of list){
      const {setup,result,answer}=answers[v.id]
      const prompt=ppt.addSlide()
      prompt.background={color:navy}
      label(prompt,unitName+'    /    课堂预测',.72,.54,11.9,.54,18,mint)
      label(prompt,v.title,.72,1.4,11.9,1.03,36,'FFFFFF',{bold:true})
      label(prompt,setup,.72,2.75,11.9,1.08,21,'FFDA84')
      label(prompt,v.question,.72,3.98,11.9,1.64,30,'FFFFFF')
      label(prompt,'配套动画    '+v.chapters.map(c=>c.title).join('   /   '),.72,6.31,11.9,.78,16,mint)
      prompt.addNotes('在课程助教的微课目录中播放《'+v.title+'》。播放后请学生解释预测依据。'+
        (answers[v.id].pauseStep?'\n第 '+answers[v.id].pauseStep+' 步暂停。'+(answers[v.id].quiz?.prompt || answers[v.id].focus[Math.floor((answers[v.id].pauseStep-1)/2)]):'')+
        (answers[v.id].quiz?'\n'+answers[v.id].quiz.explanation:''))
      const reveal=ppt.addSlide()
      reveal.background={color:'F6FAF9'}
      label(reveal,unitName+'    /    结果复盘',.58,.31,12,.53,17,teal)
      label(reveal,v.title,.58,.98,12.17,.87,35,ink,{bold:true})
      reveal.addImage({path:'frames/'+v.id+'.jpg',x:.58,y:2.33,w:7.04,h:3.96,altText:v.title})
      label(reveal,'动画中的结果',8,2.03,4.78,.52,24,teal,{bold:true})
      label(reveal,result,8,2.71,4.78,1.68,18,ink,{valign:'top'})
      label(reveal,'预测题解析',8,4.56,4.78,.52,24,teal,{bold:true})
      label(reveal,answer,8,5.24,4.78,2.08,18,ink,{valign:'top'})
      reveal.addNotes(v.question+'\n'+answer+'\n插图选自本课动画 '+v.id+'.mp4。\n'+(reading[v.id]||''))
    }
    if(ext.key==='14a'){
      const note=ppt.addSlide()
      note.background={color:'F6FAF9'}
      const f2fs='https://docs.kernel.org/filesystems/f2fs.html'
      label(note,unitName+'    /    概念辨析',.72,.52,11.89,.54,17,teal)
      label(note,'两种“日志”分别解决什么问题？',.72,1.32,11.89,.9,36,ink,{bold:true})
      label(note,'带日志的文件系统如何恢复？',.72,2.61,11.89,.59,24,teal)
      label(note,'以 ext4 默认的有序模式为例，日志记录元数据事务。崩溃后可以重放已提交的事务，修复还没写回目标位置的元数据。',.72,3.37,11.89,1.05,20,ink,{valign:'top'})
      label(note,'日志结构文件系统如何组织写入？',.72,4.64,11.89,.59,24,teal)
      label(note,'F2FS 借鉴了日志结构设计。典型的异地更新把新内容写到新位置，调整映射，再通过清理回收旧空间。',.72,5.40,11.89,1.05,20,ink,{valign:'top'})
      label(note,'ext4 日志文档',.72,6.62,4,.46,16,teal,{hyperlink:{url:reading['14b']}})
      label(note,'F2FS 设计文档',5.12,6.62,6,.46,16,teal,{hyperlink:{url:f2fs}})
      note.addNotes('对照原课件第 42 页。两种概念可以同时出现在一个系统中，不能作为同义词互换。\n'+reading['14b']+'\n'+f2fs)
    }
    const tech=ppt.addSlide()
    tech.background={color:'F6FAF9'}
    label(tech,unitName+'    /    技术延伸',.72,.52,11.89,.54,17,teal)
    label(tech,ext.name,.72,1.32,11.89,.9,36,ink,{bold:true})
    label(tech,ext.prompt,.72,2.57,11.89,1.09,25,teal)
    label(tech,ext.concept,.72,3.84,11.89,1.12,21,ink,{valign:'top'})
    label(tech,ext.caseText,.72,5.1,11.89,1.12,21,ink,{valign:'top'})
    const site=new URL(ext.url).hostname
    label(tech,'查阅原文    '+site,.72,6.52,11.89,.48,16,teal,{hyperlink:{url:ext.url}})
    tech.addNotes(ext.name+'\n'+ext.url)
  }
  await ppt.writeFile({fileName:'media/'+filename+'.pptx',compression:true})
}
async function main(){
  await deck([...slides],'course',true)
  for(const unit of slides)await deck([unit],'unit-'+videos.find(v=>v.slide===unit).id)
}
main().catch(err=>{console.error(err);process.exitCode=1})
