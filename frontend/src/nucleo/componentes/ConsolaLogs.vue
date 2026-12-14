<script setup>
/**
 * Consola de trazabilidad.
 *
 * Pie de pagina con scroll vertical sobre las lineas de log. Las mas
 * recientes van arriba. Cuando la linea trae detalle, se despliega bajo el
 * mensaje con un boton. El alto del pie lo da el shell (`App.vue`): el
 * `ScrollArea` hereda la altura de su padre.
 */
import { ref } from "vue";
import { Button } from "@/components/ui/button";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Separator } from "@/components/ui/separator";
import { useLogsStore } from "../stores/logs.js";

const logs = useLogsStore();

/** Ids de las lineas con el detalle desplegado. */
const desplegados = ref(new Set());

/** Abre o cierra el detalle de una linea. */
function alternar(id) {
  const nuevo = new Set(desplegados.value);
  if (nuevo.has(id)) {
    nuevo.delete(id);
  } else {
    nuevo.add(id);
  }
  desplegados.value = nuevo;
}

/** `true` si el detalle de esa linea esta abierto. */
function estaDesplegado(id) {
  return desplegados.value.has(id);
}

/** Vacia la consola. */
function limpiar() {
  logs.limpiar();
  desplegados.value = new Set();
}

/**
 * Clase de texto segun el nivel del log. `text-green-500` y `text-amber-500`
 * son tokens del proyecto (`style.css`): shadcn no tiene color de exito ni
 * de aviso, y es la excepcion ya aceptada en esta rama.
 */
function claseNivel(nivel) {
  if (nivel === "success") return "text-green-500";
  if (nivel === "warning") return "text-amber-500";
  if (nivel === "error") return "text-destructive";
  return "text-foreground";
}
</script>

<template>
  <footer class="flex h-full shrink-0 flex-col border-t border-border bg-card">
    <!-- La linea entre la cabecera y el cuerpo es el <Separator /> de abajo:
         el header no lleva borde propio para no duplicarla. -->
    <header class="flex items-center justify-between gap-3 px-4 py-1.5">
      <h3 class="text-xs font-medium uppercase tracking-wider text-muted-foreground">
        Consola de Trazabilidad
      </h3>
      <div class="flex items-center gap-3">
        <span class="text-xs text-muted-foreground">({{ logs.mensajes.length }} msgs)</span>
        <Button
          type="button"
          variant="ghost"
          size="xs"
          data-testid="consola-limpiar"
          @click="limpiar"
        >
          Limpiar
        </Button>
      </div>
    </header>

    <Separator />

    <ScrollArea class="min-h-0 flex-1">
      <div class="px-4 py-2 font-mono text-xs leading-snug">
        <p v-if="logs.mensajes.length === 0" class="italic text-muted-foreground">
          Esperando eventos...
        </p>

        <div
          v-for="mensaje in logs.invertidos"
          :key="mensaje.id"
          class="py-0.5"
          :class="claseNivel(mensaje.nivel)"
        >
          <span class="text-muted-foreground">[{{ mensaje.hora }}]</span>
          <span class="ml-2">{{ mensaje.mensaje }}</span>
          <Button
            v-if="mensaje.detalle"
            type="button"
            variant="link"
            size="xs"
            class="ml-2 h-auto px-0 underline decoration-dotted"
            data-testid="consola-detalle"
            @click="alternar(mensaje.id)"
          >
            {{ estaDesplegado(mensaje.id) ? "ocultar detalle" : "ver detalle" }}
          </Button>
          <pre
            v-if="mensaje.detalle && estaDesplegado(mensaje.id)"
            class="mt-1 ml-4 whitespace-pre-wrap break-words rounded bg-muted p-2 text-foreground"
            data-testid="consola-traceback"
          >{{ mensaje.detalle }}</pre>
        </div>
      </div>
    </ScrollArea>
  </footer>
</template>
