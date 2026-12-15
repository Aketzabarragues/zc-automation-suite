<script setup>
/**
 * Vista general de registros de actividad.
 *
 * Pagina completa dentro del `main` del area: hereda su scroll vertical
 * unico, asi que la lista crece con el contenido y no hay alturas fijas.
 * El contador y el boton de limpiar viven en la cabecera de la tarjeta; el
 * filtro por nivel es una fila de herramientas sobre la lista; el detalle
 * de cada linea se despliega bajo el mensaje con un boton.
 */
import { computed, onMounted, ref, watch } from "vue";
import { ScrollTextIcon, Trash2Icon } from "lucide-vue-next";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardAction,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  Empty,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from "@/components/ui/empty";
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group";
import { useLogsStore } from "../stores/logs.js";

const logs = useLogsStore();

/** Etiqueta textual del nivel: el nivel no depende solo del color (WCAG 1.4.1). */
const ETIQUETAS_NIVEL = {
  success: "OK",
  warning: "AVISO",
  error: "ERROR",
  info: "INFO",
};

/** Los niveles que ofrece el filtro, con su etiqueta. */
const NIVELES = [
  { valor: "todos", etiqueta: "Todos" },
  { valor: "info", etiqueta: "Info" },
  { valor: "success", etiqueta: "OK" },
  { valor: "warning", etiqueta: "Aviso" },
  { valor: "error", etiqueta: "Error" },
];

/** El nivel activo del filtro; "todos" no filtra. */
const filtro = ref("todos");

/** Ids de las lineas con el detalle desplegado. */
const desplegados = ref(new Set());

// El store expulsa las lineas mas antiguas al llegar al maximo; el Set no
// puede quedarse con ids que ya no existen.
watch(
  () => logs.mensajes,
  (mensajes) => {
    const vivos = new Set(mensajes.map((mensaje) => mensaje.id));
    const podado = new Set([...desplegados.value].filter((id) => vivos.has(id)));
    if (podado.size !== desplegados.value.size) {
      desplegados.value = podado;
    }
  },
  { deep: true },
);

/** Las lineas visibles segun el filtro, la mas reciente arriba. */
const visibles = computed(() =>
  filtro.value === "todos"
    ? logs.invertidos
    : logs.invertidos.filter((mensaje) => mensaje.nivel === filtro.value),
);

/** El contador de la cabecera: visibles sobre total. */
const textoContador = computed(
  () => `${visibles.value.length} de ${logs.mensajes.length}`,
);

// Al abrir la vista, los avisos pendientes del topbar quedan leidos.
onMounted(() => {
  logs.marcarLeidos();
});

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

/** Vacia los registros. */
function limpiar() {
  logs.limpiar();
  desplegados.value = new Set();
}

/**
 * El toggle single no admite deseleccionar: un valor vacio conserva el
 * filtro actual en vez de dejarlo sin nivel.
 */
function cambiarFiltro(valor) {
  if (valor) filtro.value = valor;
}

/**
 * Clase de texto segun el nivel del registro. `text-success` y `text-warning`
 * son tokens semanticos (`style.css`) que varian por modo para mantener el
 * contraste AA sobre el card.
 */
function claseNivel(nivel) {
  if (nivel === "success") return "text-success";
  if (nivel === "warning") return "text-warning";
  if (nivel === "error") return "text-destructive";
  return "text-foreground";
}
</script>

<template>
  <div class="mx-auto flex w-full max-w-6xl flex-col gap-5" data-testid="vista-logs">
    <Card>
      <CardHeader>
        <CardTitle class="flex items-center gap-2">
          <ScrollTextIcon class="size-4" />
          Registros de actividad
        </CardTitle>
        <CardDescription>Actividad del backend y avisos de la sesión.</CardDescription>
        <CardAction class="flex flex-wrap items-center gap-2">
          <Badge variant="outline" data-testid="logs-contador">
            {{ textoContador }}
          </Badge>

          <Button
            type="button"
            variant="outline"
            data-testid="logs-limpiar"
            @click="limpiar"
          >
            <Trash2Icon data-icon="inline-start" />
            Limpiar
          </Button>
        </CardAction>
      </CardHeader>

      <CardContent>
        <div class="mb-3 flex flex-wrap items-center gap-2">
          <ToggleGroup
            type="single"
            variant="outline"
            size="sm"
            :model-value="filtro"
            data-testid="logs-filtro"
            @update:model-value="cambiarFiltro"
          >
            <ToggleGroupItem
              v-for="nivel in NIVELES"
              :key="nivel.valor"
              :value="nivel.valor"
              :data-testid="'logs-filtro-' + nivel.valor"
            >
              {{ nivel.etiqueta }}
            </ToggleGroupItem>
          </ToggleGroup>
        </div>

        <!-- aria-live: los lectores de pantalla anuncian las lineas nuevas. -->
        <div class="font-mono text-xs leading-snug" aria-live="polite">
          <div
            v-for="mensaje in visibles"
            :key="mensaje.id"
            class="py-1"
            :class="claseNivel(mensaje.nivel)"
          >
            <span class="text-muted-foreground">[{{ mensaje.hora }}]</span>
            <span class="ml-2">
              {{ ETIQUETAS_NIVEL[mensaje.nivel] || "INFO" }}
            </span>
            <span class="ml-2">{{ mensaje.mensaje }}</span>
            <Button
              v-if="mensaje.detalle"
              type="button"
              variant="link"
              size="xs"
              class="ml-2 h-auto px-0 underline decoration-dotted"
              data-testid="logs-detalle"
              :aria-expanded="estaDesplegado(mensaje.id)"
              @click="alternar(mensaje.id)"
            >
              {{ estaDesplegado(mensaje.id) ? "ocultar detalle" : "ver detalle" }}
            </Button>
            <pre
              v-if="mensaje.detalle && estaDesplegado(mensaje.id)"
              class="mt-1 ml-4 whitespace-pre-wrap break-words rounded bg-muted p-2 text-foreground"
              data-testid="logs-detalle-texto"
            >{{ mensaje.detalle }}</pre>
          </div>
        </div>

        <Empty
          v-if="visibles.length === 0"
          class="border bg-muted/30 p-10"
          data-testid="logs-vacio"
        >
          <EmptyHeader>
            <EmptyMedia variant="icon">
              <ScrollTextIcon />
            </EmptyMedia>
            <EmptyTitle>
              {{
                logs.mensajes.length === 0
                  ? "Sin registros"
                  : "Ningún registro coincide"
              }}
            </EmptyTitle>
            <EmptyDescription>
              {{
                logs.mensajes.length === 0
                  ? "Todavía no ha pasado nada que registrar."
                  : "Prueba con otro nivel o pulsa «Todos»."
              }}
            </EmptyDescription>
          </EmptyHeader>
        </Empty>
      </CardContent>
    </Card>
  </div>
</template>