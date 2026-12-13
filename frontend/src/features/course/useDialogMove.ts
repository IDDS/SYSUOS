import {onBeforeUnmount,onMounted,shallowRef,useTemplateRef,watch} from 'vue'
import {useResponsive} from '../../composables/useResponsive'

export function useDialogMove(minWidth:number,visible:()=>boolean){
  const handle = useTemplateRef<HTMLButtonElement>('handle')
  const moved = shallowRef(false)
  const {isMobile}=useResponsive(minWidth)
  let dialog:HTMLDialogElement|null=null
  let drag:{id:number,dx:number,dy:number}|undefined
  function center(){
    drag=undefined
    if(dialog)dialog.style.removeProperty('translate')
    moved.value=false
  }
  function position(x:number,y:number){
    if(!dialog || isMobile.value)return
    const edgeX=(window.innerWidth-dialog.offsetWidth)/2
    const edgeY=(window.innerHeight-dialog.offsetHeight)/2
    const left=Math.max(-edgeX,Math.min(edgeX,x-edgeX))
    const top=Math.max(-edgeY,Math.min(edgeY,y-edgeY))
    dialog.style.translate=left+'px '+top+'px'
    moved.value=Math.abs(left)+Math.abs(top)>1
  }
  function startDrag(event:PointerEvent){
    if(!dialog || !event.isPrimary || event.button!==0 || isMobile.value)return
    const rect=dialog.getBoundingClientRect()
    drag={id:event.pointerId,dx:event.clientX-rect.left,dy:event.clientY-rect.top}
    handle.value?.setPointerCapture(event.pointerId)
  }
  function move(event:PointerEvent){
    if(drag?.id===event.pointerId)position(event.clientX-drag.dx,event.clientY-drag.dy)
  }
  function moveKey(event:KeyboardEvent){
    const rect=dialog?.getBoundingClientRect()
    if(!rect || !['ArrowUp','ArrowDown','ArrowLeft','ArrowRight'].includes(event.key))return
    event.preventDefault()
    position(rect.left+24*(Number(event.key==='ArrowRight')-Number(event.key==='ArrowLeft')),
      rect.top+24*(Number(event.key==='ArrowDown')-Number(event.key==='ArrowUp')))
  }
  function endDrag(){drag=undefined}
  onMounted(()=>{
    dialog=handle.value?.closest('dialog') ?? null
    window.addEventListener('resize',center)
  })
  watch(visible,center)
  onBeforeUnmount(()=>{
    window.removeEventListener('resize',center)
    center()
  })
  return {moved,isMobile,center,startDrag,move,endDrag,moveKey}
}
