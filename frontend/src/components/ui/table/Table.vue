<script setup>
import { cn } from "cn";

const props = defineProps({
  class: {
    type: [Boolean, null, String, Object, Array],
    required: false,
    skipCheck: true,
  },
});
</script>

<template>
  <!-- Sin `overflow-x-auto`: el scroll horizontal vive en el div de la vista.
       Con el scroll aqui, el `thead sticky` se rompe (medido en Chromium). -->
  <div data-slot="table-container" class="relative w-full">
    <table
      data-slot="table"
      :class="cn('w-full caption-bottom text-sm', props.class)"
    >
      <slot />
    </table>
  </div>
</template>
