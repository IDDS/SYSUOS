<script setup lang="ts">
defineProps<{ busy:boolean; online:boolean; provider?:string|null; mobile?:boolean; compact?:boolean }>()
</script>
<template>
  <aside class="dh-panel" :class="{mobile,compact}" aria-label="课程助教小核">
    <div class="brand">
      <svg width="34" height="34" viewBox="0 0 36 36" fill="none" aria-hidden="true">
        <rect width="36" height="36" rx="10" fill="#456DFF"/>
        <path d="M8 11l7 7-7 7m10-1h10" stroke="white" stroke-width="3"/>
      </svg>操作系统
    </div>
    <div class="dh-avatar-area" :class="{busy}">
      <svg class="signal" viewBox="0 0 260 180" aria-hidden="true">
        <g class="orbit" stroke="#6abffa" fill="none">
          <circle cx="130" cy="90" r="117" opacity=".26"/>
          <circle cx="130" cy="90" r="123" stroke-dasharray="1 7" opacity=".6" stroke-width="2"/>
          <circle cx="130" cy="90" r="117" stroke-dasharray="39 145" stroke="#87fff4" stroke-width="2"/>
        </g>
        <path d="M0 60H22L39 43H70M260 120H236L213 143H189M260 48H230L200 18H169M0 136H30L49 155H80"/>
        <circle cx="22" cy="60" r="3"/><circle cx="236" cy="120" r="3"/>
        <circle cx="230" cy="48" r="3"/><circle cx="30" cy="136" r="3"/>
      </svg>
      <slot name="avatar" />
    </div>
    <div class="dh-info-bar">
      <div class="dh-name-row">
        <span class="dh-name">小核</span>
        <span class="dh-title">电子助教</span>
      </div>
      <p class="status"><i/>{{ busy ? '正在整理回答…' : online ? provider || '课程问答已连接' : '本地讲解 · 课程知识点' }}</p>
      <p class="intro">我会先查本课资料。回答里的引用可以点开，帮你找到老师讲过的那一页。</p>
    </div>
    <slot v-if="!mobile" name="growth" />
  </aside>
</template>
<style scoped>
.dh-panel {
  width: 320px;
  height: 100%;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  background:
    radial-gradient(circle at 52% 0%, rgba(125, 211, 252, 0.18), transparent 32%),
    radial-gradient(circle at 16% 70%, rgba(20, 184, 166, 0.16), transparent 34%),
    linear-gradient(180deg, #07111f 0%, #0f1d33 52%, #101827 100%);
  border-left: 1px solid rgba(148, 163, 184, 0.14);
  box-shadow: -18px 0 48px rgba(15, 23, 42, 0.16);
  position: relative;
  overflow: hidden;
}

.dh-panel::before {
  content: '';
  position: absolute;
  inset: 0;
  pointer-events: none;
  background:
    linear-gradient(90deg, rgba(255, 255, 255, 0.055) 1px, transparent 1px),
    linear-gradient(180deg, rgba(255, 255, 255, 0.04) 1px, transparent 1px);
  background-size: 28px 28px;
  mask-image: linear-gradient(180deg, rgba(0, 0, 0, 0.68), transparent 64%);
}

.dh-name-row {
  display: flex;
  align-items: baseline;
  gap: 8px;
  margin-bottom: 8px;
}

.dh-name {
  font-size: 22px;
  font-weight: 700;
  color: #fff;
}

.dh-title {
  font-size: 12px;
  color: rgba(180, 210, 255, 0.7);
  background: rgba(100, 160, 255, 0.15);
  border: 1px solid rgba(100, 160, 255, 0.25);
  border-radius: 10px;
  padding: 1px 8px;
}

.dh-panel{width:clamp(248px,20vw,318px);border:0;box-shadow:none;justify-content:center;align-items:center;color:white;background-color:#0c1737}
.brand{position:absolute;top:28px;left:9%;display:flex;align-items:center;gap:12px;font-size:19px;font-weight:650}
.dh-avatar-area{width:94%;position:relative;display:grid;place-items:center;margin:36px 0 0;isolation:isolate}
.dh-avatar-area::before{content:"";position:absolute;width:115%;aspect-ratio:1;background:radial-gradient(ellipse,#3485ff88 5%,#304ef147 38%,transparent 68%);z-index:-1}
.dh-avatar-area::after{content:"";position:absolute;bottom:0;width:78%;height:11%;border:1px solid #48cde88c;border-radius:50%;background:radial-gradient(ellipse,#42f0ee66,#1d8ff42b 55%,transparent 73%);box-shadow:0 0 22px #3bb3ff33,inset 0 0 19px #3bb3ff33;z-index:-1}
.dh-avatar-area :deep(img){width:100%;max-height:clamp(142px,26vh,288px);object-fit:contain;display:block;margin-bottom:6%;filter:drop-shadow(0 12px 10px #06122e88)}
.dh-avatar-area.busy::after{box-shadow:0 0 38px #3bfff677,inset 0 0 14px #3bfff699}
.dh-info-bar{width:84%;z-index:1;margin-top:clamp(14px,3.2vh,36px)}
.dh-name-row{align-items:center;gap:12px}
.dh-name{font-size:24px}
.dh-title{padding:3px 10px;font-size:13px;border-radius:6px;color:#d1e5ff}
.status{color:#aaeede;font-size:14px;display:flex;gap:9px;align-items:center}
.status i{height:8px;width:8px;background:#46ebc2;box-shadow:0 0 12px #30dfa9;border-radius:50%}
.intro{color:#c1cee6;line-height:1.75;margin-top:12px;font-size:13px}
.dh-panel:not(.mobile){padding:72px 0 24px;overflow-y:auto;justify-content:safe center}
.dh-panel:not(.mobile) .dh-avatar-area{margin:0;flex:none}
@media(max-height:790px){.intro{display:none}.brand{top:14px}.dh-info-bar{margin-top:16px}}
.dh-panel.mobile{width:100%;height:176px;display:block;flex:none}
.mobile .brand{display:none}
.mobile .dh-avatar-area{position:absolute;width:43%;right:0;bottom:4px;margin:0}
.mobile .dh-avatar-area :deep(img){max-height:154px}
.mobile .dh-info-bar{margin:0;position:absolute;left:6%;top:50%;transform:translateY(-50%);width:51%}
.mobile .dh-name{font-size:24px}
.mobile .intro{font-size:12px;margin-top:9px;line-height:1.55}
.mobile .dh-title,.mobile .status{font-size:12px}
.mobile.compact{display:none}
.signal{position:absolute;width:100%;z-index:-1;pointer-events:none;overflow:visible}
.signal .orbit circle{fill:none}
.mobile .orbit{display:none}
.signal path{stroke:#78e8fd66;stroke-width:1;fill:none}
.signal circle{fill:#99f5f6}
@media(prefers-reduced-motion:no-preference){
  .orbit{transform-origin:130px 90px;transition:transform 1s ease}
  .dh-avatar-area:hover .orbit{transform:rotate(45deg)}
  .busy .orbit{animation:read-docs 9s linear infinite}
  .dh-avatar-area :deep(img){animation:hover-unit 5.8s ease-in-out infinite}
  .dh-avatar-area::after{animation:powered 5.8s ease-in-out infinite}
  .busy .signal path{stroke-dasharray:6 5;animation:process 1.1s linear infinite;stroke:#7df9f4}
  .busy::after{animation-duration:1.3s}
  .dh-panel:has(.busy) .status i{animation:powered 1.2s infinite}
}
@keyframes read-docs{to{transform:rotate(360deg)}}
@keyframes hover-unit{50%{transform:translateY(-5px)}}
@keyframes powered{50%{opacity:.55;transform:scale(.93)}}
@keyframes process{to{stroke-dashoffset:-44}}
</style>
