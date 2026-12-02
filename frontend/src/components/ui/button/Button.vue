<script setup>
import { ref } from "vue";
import { cn } from "@/lib/utils";
import { Primitive } from "reka-ui";
import { buttonVariants } from ".";

const props = defineProps({
  variant: { type: null, required: false },
  size: { type: null, required: false },
  class: {
    type: [Boolean, null, String, Object, Array],
    required: false,
    skipCheck: true,
  },
  asChild: { type: Boolean, required: false },
  as: { type: [String, Object, Function], required: false, default: "button" },
});

/** El elemento `<button>` renderizado por el `Primitive`. */
const el = ref(null);

/**
 * Un `ref` sobre el componente expone la instancia, no el elemento: se
 * exponen `el` y `focus`/`blur` para que se use como un ref de elemento
 * nativo (los botones devuelven el foco al cerrar un panel).
 */
defineExpose({ el, focus: () => el.value?.$el?.focus(), blur: () => el.value?.$el?.blur() });
</script>

<template>
  <Primitive
    ref="el"
    data-slot="button"
    :data-variant="variant"
    :data-size="size"
    :as="as"
    :as-child="asChild"
    :class="cn(buttonVariants({ variant, size }), props.class)"
  >
    <slot />
  </Primitive>
</template>
