<script setup lang="ts">
import avatar from './assistant.webp'
</script>

<template>
  <section class="welcome">
    <div class="brand">
      <svg width="36" height="36" viewBox="0 0 36 36" fill="none" aria-hidden="true">
        <rect width="36" height="36" rx="10" fill="#456DFF"/>
        <path d="M8 11l7 7-7 7m10-1h10" stroke="white" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
      </svg>
      操作系统
    </div>
    <div class="scene" aria-hidden="true">
      <svg class="board" viewBox="0 0 600 400" fill="none">
        <defs>
          <linearGradient id="chip" x1="0" y1="0" x2="1" y2="1">
            <stop stop-color="#2958a7"/><stop offset=".58" stop-color="#163868"/><stop offset="1" stop-color="#177478"/>
          </linearGradient>
          <path id="plate" d="M284 171 Q300 164 316 171L442 226 Q458 234 442 242L316 298 Q300 305 284 298 L158 242 Q142 234 158 226Z"/>
          <g id="traces">
            <path d="M160 221 85 188H20M182 211l-91-40v-38l-55-25M204 201l-88-39v-43M163 254l-86 38H10M188 265 94 307v30l-57 26M215 277l-87 39v58M240 288l-73 33v32"/>
            <g fill="#8ef1ee" stroke="none">
              <circle cx="20" cy="188" r="3"/><circle cx="36" cy="108" r="3"/><circle cx="116" cy="119" r="3"/>
              <circle cx="128" cy="374" r="3"/><circle cx="167" cy="353" r="3"/><circle cx="37" cy="363" r="3"/>
            </g>
          </g>
        </defs>
        <g stroke="#60c5fc" stroke-opacity=".45" stroke-width="1.4">
          <use href="#traces"/><use href="#traces" transform="translate(600) scale(-1 1)"/>
          <path d="M263 296 203 323v65M337 296l60 27v65M300 309v85"/>
        </g>
        <g class="signal" stroke="#63ebe9" stroke-width="2">
          <use href="#traces"/><use href="#traces" transform="translate(600) scale(-1 1)"/>
        </g>
        <use href="#plate" transform="translate(0 34)" stroke="#4182dc" fill="#0b1c40"/>
        <use href="#plate" transform="translate(0 18)" stroke="#4db2ed" fill="#173c76"/>
        <use href="#plate" stroke="#65ddeb" stroke-width="2" fill="url(#chip)"/>
        <ellipse cx="300" cy="231" rx="98" ry="36" stroke="#7ef1ed" fill="#266f9f"/>
        <ellipse cx="300" cy="231" rx="84" ry="29" stroke="#a4ffef" stroke-dasharray="4 6"/>
      </svg>
      <img :src="avatar" alt=""/>
    </div>
    <div class="intro">
      <h1>操作系统课程助教</h1>
      <p>我是小核。和我一起读课件、看源码，<br/>动手推演每一次进程切换。</p>
    </div>
  </section>
</template>

<style scoped>
.welcome{isolation:isolate;position:relative;display:flex;flex-direction:column;align-items:center;justify-content:center;overflow:hidden;padding:100px 0 58px;color:#fff;background:radial-gradient(ellipse at 50% 40%,#1c478a,transparent 60%),linear-gradient(158deg,#101f3b,#0a1a38 78%,#102d47)}
.welcome::before{content:"";position:absolute;inset:0;background:radial-gradient(#a7e1ff2a 1px,transparent 1.5px) 50% 50%/22px 22px;mask-image:linear-gradient(transparent,#000 33%,#000 58%,transparent 86%);z-index:-1}
.brand{position:absolute;inset:clamp(24px,5vh,56px) auto auto 8%;display:flex;align-items:center;gap:12px;font-size:20px;font-weight:650}
.scene{width:min(100%,720px,76vh);position:relative;aspect-ratio:1.5}
.board{position:absolute;inset:0;width:100%;height:100%;mask-image:linear-gradient(0deg,transparent 1%,#000 21%)}
.scene img{position:absolute;left:28%;width:44%;bottom:40%;filter:drop-shadow(0 18px 24px #08173588)}
.intro{text-align:center;margin-top:-4%;z-index:1}
h1{letter-spacing:.03em;font-size:clamp(28px,2.55vw,42px)}
.intro p{color:#c5daf6;margin:12px 0 0;line-height:1.9;font-size:clamp(15px,1.2vw,18px)}
.signal{display:none}
@media(prefers-reduced-motion:no-preference){
  .scene img{animation:float 5s ease-in-out infinite}
  .signal{display:block;stroke-dasharray:14 230;animation:pulse 4s linear infinite}
}
@keyframes float{50%{transform:translateY(-7px)}}
@keyframes pulse{to{stroke-dashoffset:244}}
@media(max-width:780px){
  .welcome{display:block;padding:0;height:clamp(146px,23dvh,200px)}
  .brand{font-size:15px;gap:7px;top:calc(50% - 38px);left:6%}
  .brand svg{width:26px;height:26px}
  .scene{position:absolute;width:min(57vw,290px);right:-6%;top:55%;transform:translateY(-50%)}
  .intro{position:absolute;top:51%;left:6%;margin:0;text-align:left}
  h1{font-size:clamp(18px,5vw,26px)}
  .intro p{display:none}
}
</style>
