<script setup>
/**
 * Faceplate de progreso.
 *
 * Tarjeta flotante con el avance del trabajo en curso, sin autocierre: la
 * monta y la cierra `faceplate.js` como toast global (`toast.custom` de
 * vue-sonner) mientras hay algo que reportar.
 *
 * El contenido llega por la prop `progreso`, para que el toast se
 * actualice en sitio con `componentProps`; si no se la pasan, se lee del
 * store de trabajos (el espejo reactivo del evento `progress` del
 * backend). El boton de cerrar despide el toast y limpia el store.
 */
import { computed } from "vue";
import { toast } from "vue-sonner";
import { cn } from "cn";
import { CircleCheckIcon, CircleIcon, CircleXIcon, XIcon } from "@lucide/vue";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { Spinner } from "@/components/ui/spinner";
import { useTrabajosStore } from "../stores/trabajos.js";
import { ID_TOAST_FACEPLATE } from "./faceplate.js";

const props = defineProps({
  /** Avance a pintar. `null`: se lee del store de trabajos. */
  progreso: { type: Object, required: false, default: null },
});

const trabajos = useTrabajosStore();

const progreso = computed(() => props.progreso ?? trabajos.progreso);

/**
 * Icono y color de cada estado de paso. El `running` no tiene icono: se
 * pinta un `<Spinner />` en su lugar.
 */
const ICONOS = {
  pending: { icono: CircleIcon, clase: "text-muted-foreground" },
  done: { icono: CircleCheckIcon, clase: "text-green-500" },
  error: { icono: CircleXIcon, clase: "text-destructive" },
};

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

/**
 * Icono del titulo en success y error. En `running` no hay icono: se
 * pinta un `<Spinner />` en su lugar.
 */
const iconoTitulo = computed(() => {
  if (modo.value === "error") return CircleXIcon;
  if (modo.value === "success") return CircleCheckIcon;
  return null;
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
  return ICONOS[estado] || ICONOS.pending;
}

/**
 * Cierra el faceplate: despide el toast y limpia el progreso del store.
 * Montado suelto (sin toast), el dismiss es un no-op.
 */
function cerrar() {
  toast.dismiss(ID_TOAST_FACEPLATE);
  trabajos.limpiarProgreso();
}
</script>

<template>
  <Card
    v-if="hayContenido"
    class="w-112 shadow-lg"
    data-testid="faceplate-progreso"
    :data-mode="modo"
  >
    <CardHeader>
      <div class="flex items-center justify-between gap-2">
        <div class="flex min-w-0 flex-1 items-center gap-2">
          <Badge :variant="modo === 'error' ? 'destructive' : 'secondary'">
            <Spinner v-if="modo === 'running'" data-testid="faceplate-icono" />
            <component v-else-if="iconoTitulo" :is="iconoTitulo" data-testid="faceplate-icono" />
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
          <XIcon data-icon="inline-start" />
          <span class="sr-only">Cerrar</span>
        </Button>
      </div>
    </CardHeader>

    <CardContent class="flex flex-col gap-2">
      <Progress :model-value="progreso.percent" />

      <!-- shortcut: la lista crece sin tope de alto; un FB llega a ~12 pasos
           como maximo. Si el numero de pasos crece, acotar la altura y
           volver a dar scroll a la lista. -->
      <!-- subgrid: el ol define las 3 columnas (icono+numero / etiqueta / detalle)
           para que el detalle quede alineado en todas las filas. La etiqueta tiene
           tope fijo (11rem) porque es lo que el operario escanea y no debe
           truncarse nunca; el detalle toma el resto, se trunca y lleva el texto
           completo en el title. -->
      <ol class="grid grid-cols-[auto_11rem_1fr] gap-x-2 gap-y-0.5 text-xs" data-testid="faceplate-pasos">
        <li
          v-for="(paso, indice) in progreso.stages"
          :key="paso.id"
          class="col-span-full grid grid-cols-subgrid items-center rounded px-1"
          :class="cn({ 'bg-muted/50': paso.status === 'running' })"
        >
          <span class="col-start-1 flex min-w-0 items-center gap-1">
            <span
              class="flex w-3 shrink-0 items-center justify-center"
              :class="iconoDe(paso.status).clase"
              :data-testid="'faceplate-paso-icono-' + paso.id"
            >
              <Spinner v-if="paso.status === 'running'" class="size-3" />
              <component v-else :is="iconoDe(paso.status).icono" class="size-3" />
            </span>
            <span class="w-4 text-right tabular-nums text-muted-foreground">{{ indice + 1 }}.</span>
          </span>
          <span class="col-start-2 min-w-0 truncate" :class="cn({ 'text-muted-foreground': paso.status === 'pending' })">
            {{ paso.label }}
          </span>
          <span
            v-if="paso.detail"
            class="col-start-3 min-w-0 truncate text-right text-muted-foreground italic"
            :title="paso.detail"
          >— {{ paso.detail }}</span>
        </li>
      </ol>
    </CardContent>
  </Card>
</template>