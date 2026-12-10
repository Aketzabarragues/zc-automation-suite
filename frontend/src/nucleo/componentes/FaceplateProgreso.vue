<script setup>
/**
 * Faceplate de progreso.
 *
 * Panel fijo de progreso, sin overlay ni autocierre. Se muestra solo cuando
 * hay algo que reportar (pasos declarados o un error) y se queda visible
 * hasta que el operario lo cierra.
 *
 * La fuente de verdad es el store de trabajos, que es el espejo reactivo del
 * evento `progress` del backend. Este componente no hace peticiones.
 */
import { computed } from "vue";
import { XIcon } from "lucide-vue-next";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import { useTrabajosStore } from "../stores/trabajos.js";

const trabajos = useTrabajosStore();

/** Icono y color de cada estado de paso. */
const ICONOS = {
  pending: { icono: "○", clase: "text-muted-foreground" },
  running: { icono: "↻", clase: "text-foreground" },
  done: { icono: "✓", clase: "text-green-500" },
  error: { icono: "✗", clase: "text-destructive" },
};

const progreso = computed(() => trabajos.progreso);

/** `true` si hay algo que enseñar. */
const hayContenido = computed(() => {
  const p = progreso.value;
  if (p.active) return true;
  if (p.error) return true;
  return Array.isArray(p.stages) && p.stages.length > 0;
});

/** Modo visual del panel. */
const modo = computed(() => {
  const p = progreso.value;
  if (p.active) return "running";
  if (p.error) return "error";
  if (Array.isArray(p.stages) && p.stages.length > 0) return "success";
  return "idle";
});

/** Icono del titulo. El de `running` gira: da feedback de operacion en curso. */
const iconoTitulo = computed(() => {
  if (modo.value === "error") return "✗";
  if (modo.value === "success") return "✓";
  if (modo.value === "running") return "↻";
  return "";
});

/** Texto del titulo. */
const textoTitulo = computed(() => {
  if (modo.value === "error") return "Error";
  if (modo.value === "success") return "Completado";
  if (modo.value === "running") return "En curso";
  return "";
});

/** Subtitulo: la operacion o el error. */
const subtitulo = computed(() => {
  const p = progreso.value;
  if (modo.value === "error") return p.error || "Operación fallida";
  if (modo.value === "success") return `${p.current}/${p.total} completados`;
  if (modo.value === "running") {
    return p.label ? `${p.label} — ${p.current}/${p.total}` : `Paso ${p.current}/${p.total}`;
  }
  return "";
});

/** Icono de un paso, segun su estado. */
function iconoDe(estado) {
  return ICONOS[estado] || { icono: "?", clase: "text-muted-foreground" };
}

/** Cierra el faceplate. El backend no guarda el progreso: se limpia aqui. */
function cerrar() {
  trabajos.limpiarProgreso();
}
</script>

<template>
  <section
    v-if="hayContenido"
    class="flex flex-col gap-2 border-t border-sidebar-border bg-sidebar px-4 py-2 text-sidebar-foreground group-data-[collapsible=icon]:hidden"
    data-testid="faceplate-progreso"
    :data-mode="modo"
  >
    <header class="flex items-center justify-between gap-2">
      <div class="flex min-w-0 flex-1 items-center gap-2">
        <Badge :variant="modo === 'error' ? 'destructive' : 'secondary'" class="shrink-0">
          <span :class="modo === 'running' ? 'inline-block animate-spin' : ''" data-testid="faceplate-icono">
            {{ iconoTitulo }}
          </span>
          {{ textoTitulo }}
        </Badge>
        <span class="truncate text-xs text-muted-foreground">{{ subtitulo }}</span>
      </div>

      <Button
        variant="ghost"
        size="icon-xs"
        title="Cerrar (limpiar el progreso)"
        data-testid="faceplate-cerrar"
        @click="cerrar()"
      >
        <XIcon />
        <span class="sr-only">Cerrar</span>
      </Button>
    </header>

    <Progress :model-value="progreso.percent" />

    <ol class="flex max-h-40 flex-col gap-0.5 overflow-y-auto text-xs" data-testid="faceplate-pasos">
      <li
        v-for="(paso, indice) in progreso.stages"
        :key="paso.id"
        class="flex items-baseline justify-between gap-2 rounded px-1"
        :class="paso.status === 'running' ? 'bg-sidebar-accent' : ''"
      >
        <span class="flex min-w-0 flex-1 items-baseline gap-1">
          <span
            class="w-3 text-center"
            :class="[iconoDe(paso.status).clase, paso.status === 'running' ? 'inline-block animate-spin' : '']"
            :data-testid="'faceplate-paso-icono-' + paso.id"
          >
            {{ iconoDe(paso.status).icono }}
          </span>
          <span class="w-4 text-right tabular-nums text-muted-foreground">{{ indice + 1 }}.</span>
          <span class="truncate" :class="paso.status === 'pending' ? 'text-muted-foreground' : 'text-foreground'">
            {{ paso.label }}
          </span>
          <span v-if="paso.detail" class="truncate text-muted-foreground italic">— {{ paso.detail }}</span>
        </span>
      </li>
    </ol>
  </section>
</template>
