<script setup lang="ts">
const emit = defineEmits<{ suggest: [question: string, schedule: boolean] }>()
const prefix = '轮转调度时间片 2 ms，P1、P2、P3 同时就绪并依次入队，运行时间分别为 5、3、1 ms。'
const questions = [
  '为什么 P1 只运行了 2 ms 就被换下？', '在第 4 ms 时就绪队列是什么顺序？',
  'P3 用不完时间片，剩下的 1 ms 怎么处理？', 'P1 第二次运行结束后还要等待多久？',
  'P2 的周转时间和等待时间分别是多少？', '如何算出这三个进程的平均等待时间？'
]
const times = [0, 2, 4, 5, 7, 8, 9]
const examples = ['进程和线程共享哪些资源？', '如何区分死锁与饥饿？', '缺页一定要读磁盘吗？']
</script>

<template>
  <section aria-label="轮转调度示例">
    <div class="caption"><b>轮转调度</b><span>时间片 2 ms</span></div>
    <p>三个进程同时就绪，按 P1、P2、P3 入队，分别需要 5、3、1 ms。点选一段运行时间，试着提问。</p>
    <div id="timeline">
      <button v-for="(n,i) in [1,2,3,1,2,1]" :key="times[i]" :class="'p'+n" :title="questions[i]"
        :aria-label="'P'+n+'，'+times[i]+' 至 '+times[i+1]+' 毫秒，'+questions[i]"
        @click="emit('suggest', prefix+questions[i], true)">P{{ n }}</button>
    </div>
    <div class="ticks" aria-hidden="true">
      <span v-for="t in times" :key="t">{{ t }}</span>
    </div>
  </section>
  <nav aria-label="示例问题">
    <button v-for="q in examples" :key="q" @click="emit('suggest', q, false)">{{ q }}</button>
  </nav>
</template>
