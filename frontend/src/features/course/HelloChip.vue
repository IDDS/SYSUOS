<script setup lang="ts">
defineEmits<{play:[]}>()
</script>

<template>
  <button type="button" class="chip" aria-label="播放 Hello World 系统调用微课" @click="$emit('play')">
    <svg viewBox="0 0 470 206" aria-hidden="true" class="board">
      <defs>
        <linearGradient id="os-lid" x1="0" y1="1" x2=".86" y2=".2">
          <stop stop-color="#0a379e"/><stop offset=".58" stop-color="#296fff"/><stop offset="1" stop-color="#59d6ff"/>
        </linearGradient>
        <linearGradient id="os-rim"><stop stop-color="#3273f5"/><stop offset=".51" stop-color="#092670"/><stop offset=".51" stop-color="#1e4fcd"/><stop offset="1" stop-color="#153eb0"/></linearGradient>
        <linearGradient id="os-glass" x2=".3" y2="1"><stop stop-color="#fff"/><stop offset="1" stop-color="#8ac7ff"/></linearGradient>
        <linearGradient id="os-circuit"><stop stop-color="#93afff" stop-opacity="0"/><stop offset=".38" stop-color="#6799fe"/><stop offset="1" stop-color="#33bcc4"/></linearGradient>
        <path id="os-tile" d="M-102 -4 -9 -52 Q0 -57 9 -52L102 -4Q110 0 102 4L9 52Q0 57 -9 52L-102 4Q-110 0 -102 -4Z"/>
        <path id="os-edge" d="M-106 0V12Q-106 15 -101 17L-9 65Q0 70 9 65L101 17Q106 15 106 12V0L0 54Z"/>
        <path id="os-wires" d="M0 60H94l58 30h41M27 78h60l67 35h50M12 99h47l84 43h84M36 154h63l46-23h56M63 183h67l59-31h46M108 202h38l83-43"/>
        <g id="os-pins"><path v-for="i in 12" :key="i" :d="'M'+(-93+i*7)+' '+(8+i*3.62)+' l-7 4v7'"/></g>
      </defs>
      <g fill="none" stroke="url(#os-circuit)" stroke-width="1.3">
        <use href="#os-wires"/><use href="#os-wires" transform="translate(481 -4) scale(-1 1)"/>
        <g class="pulse" stroke-width="2.5"><use href="#os-wires"/><use href="#os-wires" transform="translate(481 -4) scale(-1 1)"/></g>
      </g>
      <g fill="#f1f9ff" stroke="#4a93f8" stroke-width="2">
        <circle cx="94" cy="60" r="3"/><circle cx="63" cy="183" r="3"/><circle cx="422" cy="95" r="3"/>
        <circle cx="382" cy="150" r="3"/><circle cx="99" cy="154" r="3"/>
      </g>
      <g transform="translate(241 123)">
        <use href="#os-tile" fill="#639cff" opacity=".16" transform="translate(0 12) scale(1.21)"/>
        <use href="#os-edge" fill="url(#os-rim)"/>
        <use href="#os-tile" fill="#2672ed" stroke="#87edff" stroke-width="2"/>
        <g stroke="#a6e3ff" fill="none" stroke-width="3.5"><use href="#os-pins"/><use href="#os-pins" transform="scale(-1 1)"/></g>
        <g transform="translate(0 -18)">
          <use href="#os-edge" fill="#57c8fe"/>
          <use href="#os-tile" fill="url(#os-glass)" stroke="white" stroke-width="2"/>
          <use href="#os-tile" fill="#1a56ce" transform="scale(.84)"/>
        </g>
        <g class="die">
          <g transform="translate(0 -42) scale(.77)">
            <use href="#os-edge" fill="url(#os-rim)"/>
            <use href="#os-tile" fill="url(#os-lid)" stroke="#efffff" stroke-width="2"/>
            <use href="#os-tile" fill="none" stroke="#95fff7" stroke-width="1.5" transform="scale(.83)"/>
            <path d="m-33 -4 24 4 -9 13m18-2 25-13" stroke="#fff" stroke-width="6" stroke-linecap="round" fill="none"/>
          </g>
        </g>
      </g>
      <g fill="#1479df"><circle cx="126" cy="37" r="3"/><circle cx="350" cy="177" r="3"/></g>
      <path d="M156 22v14m-7-7h14m138 143v10m-5-5h10" stroke="#1aaad6" stroke-width="2" stroke-linecap="round"/>
    </svg>
    <span class="terminal">
      <span class="command">$ ./hello</span>
      <span>Hello World!<i/></span>
    </span>
    <span class="play">
      <svg viewBox="0 0 18 18" aria-hidden="true"><path d="M4 2.5 15 9 4 15.5Z"/></svg>
      追踪系统调用
    </span>
  </button>
</template>

<style scoped>
.chip{position:relative;display:block;width:100%;max-width:480px;padding:0;aspect-ratio:470/206;background:transparent;color:#123989;border-radius:15px;justify-self:end;isolation:isolate}
.chip::before{content:"";position:absolute;inset:20% 6% -4%;background:radial-gradient(ellipse,#70d4ff70,transparent 68%);z-index:-1}
.board{position:absolute;inset:0;width:100%;height:100%;stroke:none;fill:none;overflow:visible}
.terminal,.play{position:absolute;display:flex;box-shadow:0 8px 20px #0b4f9f24}
.terminal{top:4%;right:2%;padding:9px 15px;flex-direction:column;text-align:left;gap:5px;color:#86ffe3;background:linear-gradient(120deg,#102857,#163d79);border:1px solid #497ed4;border-radius:11px;font:600 14px/1.25 ui-monospace,Menlo,monospace;transform:rotate(3deg)}
.command{color:#d6e6ff;font-size:12px;font-weight:400}
i{display:inline-block;width:6px;height:1em;margin-left:4px;vertical-align:bottom;background:currentColor}
.play{bottom:13%;left:6%;border:1px solid #c1dcfa;background:#fffffffa;font-size:14px;font-weight:650;align-items:center;gap:7px;padding:8px 14px;border-radius:11px}
.play svg{fill:#2461ef;stroke:none;width:16px;height:16px}
.chip:hover .play,.chip:focus-visible .play{background:#184fc9;color:white}
.chip:hover .play svg,.chip:focus-visible .play svg{fill:white}
.pulse{display:none}
@media(prefers-reduced-motion:no-preference){
 .pulse{display:block;stroke-dasharray:18 240;animation:flow 1.9s linear 2}
 .chip:is(:hover,:focus-visible) .pulse{animation:flow 1.3s linear infinite}
 .die,.terminal,.play{transition:transform .34s cubic-bezier(.18,.78,.22,1)}
 .chip:is(:hover,:focus-visible) .die{transform:translateY(-10px)}
 .chip:is(:hover,:focus-visible) .terminal{transform:rotate(0) translateY(-4px)}
 .chip:is(:hover,:focus-visible) .play{transform:translateY(-3px)}
 i{animation:blink 1s steps(2,end) 4}
}
@keyframes flow{to{stroke-dashoffset:-258}}
@keyframes blink{50%{opacity:0}}
@container workspace (max-width:890px){
 .terminal{font-size:12px;padding:6px 9px}.play{left:0;font-size:13px;padding:6px 9px}
}
@container workspace (max-width:680px){
 .chip{aspect-ratio:auto;height:46px;width:max-content;max-width:100%;display:flex;align-items:center;gap:2px;justify-self:start;background:#e0edff;margin-top:10px;padding:0 12px 0 5px}
 .board{position:static;width:66px;height:43px;transform:scale(1.3)}
 .terminal{display:none}.play{position:static;box-shadow:none;background:none;border:0;padding:5px}
 .play::before{content:"Hello World";font-family:ui-monospace,monospace}
 .play svg{order:-1}
 .chip:hover,.chip:focus-visible{background:#184fc9}
}
</style>
