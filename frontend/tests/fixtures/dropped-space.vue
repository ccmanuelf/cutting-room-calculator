<!-- The guardian's fixture (typed-space-is-kept.test.ts): the first three lines below type a space that Vue's compiler
     drops, so the guardian must flag them; the last two write it in an expression and must pass. Never imported by the
     app. -->
<template>
  <div>
    <p>{{ value }}<template v-if="unit"> <small>{{ unit }}</small></template></p>
    <p>{{ label }}<span> <b>{{ mark }}</b></span></p>
    <p><span><b>{{ mark }}</b> </span>{{ label }}</p>
    <p>{{ value }}<small v-if="unit">{{ ` ${unit}` }}</small></p>
    <p>{{ label }}<template v-if="mark">{{ ' ' }}<small>{{ mark }}</small></template></p>
  </div>
</template>

<script setup lang="ts">
defineProps<{ value: string, unit: string, label: string, mark: string }>()
</script>
