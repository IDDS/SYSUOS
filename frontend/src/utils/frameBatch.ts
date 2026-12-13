/** Preserve chunk order while publishing at most once per animation frame.
 * Terminal transitions must flush; a viewer change/reset must discard pending text.
 */
export function createFrameBatch(publish: (text: string) => void, scheduler = {
  request: (callback: FrameRequestCallback) => requestAnimationFrame(callback),
  cancel: (id: number) => cancelAnimationFrame(id),
}) {
  let pending = ''
  let frame: number | null = null
  function flush() {
    if (frame !== null) scheduler.cancel(frame)
    frame = null
    const text = pending
    pending = ''
    if (text) publish(text)
  }
  function discard() {
    if (frame !== null) scheduler.cancel(frame)
    frame = null
    pending = ''
  }
  function push(text: string) {
    pending += text
    if (frame === null) frame = scheduler.request(flush)
  }
  return { push, flush, discard }
}
