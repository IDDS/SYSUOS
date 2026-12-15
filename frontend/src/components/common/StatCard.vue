<script setup lang="ts">
defineProps<{
  label: string
  value: string | number
  trend?: string
  color?: string
}>()
</script>

<template>
  <div class="stat-card card">
    <div class="stat-topline">
      <div class="stat-label">{{ label }}</div>
      <div class="stat-dot" :style="{ background: color || 'var(--color-primary)' }" />
    </div>
    <div class="stat-value" :style="{ color: color || 'var(--color-text-primary)' }">{{ value }}</div>
    <div v-if="trend" class="stat-trend">{{ trend }}</div>
  </div>
</template>

<style scoped>
.stat-card {
  flex: 1;
  min-width: 200px;
  text-align: left;
  padding: 18px 20px;
  position: relative;
  overflow: hidden;
  border-color: rgba(174, 189, 208, 0.54);
}

.stat-card::before {
  content: "";
  position: absolute;
  right: -24px;
  top: -32px;
  width: 112px;
  height: 112px;
  border-radius: 999px;
  background: linear-gradient(135deg, rgba(40, 98, 171, 0.08), rgba(15, 118, 110, 0.06));
  pointer-events: none;
}

.stat-card::after {
  content: "";
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 3px;
  background: var(--color-primary);
  pointer-events: none;
}

.stat-topline {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.stat-label {
  font-size: 0.8125rem;
  font-weight: 700;
  color: var(--color-text-secondary);
}

.stat-dot {
  width: 10px;
  height: 10px;
  border-radius: 999px;
  opacity: 0.9;
  box-shadow: 0 0 0 5px rgba(37, 99, 235, 0.08);
}

.stat-value {
  position: relative;
  margin-top: var(--space-2);
  font-size: 1.85rem;
  font-weight: 800;
  line-height: 1.1;
  letter-spacing: 0;
}

.stat-trend {
  margin-top: var(--space-2);
  font-size: 0.8125rem;
  font-weight: 600;
  color: var(--color-success);
}
</style>
