<script setup>
/**
 * Entidades: la prevision de las entidades del PLC frente al Excel.
 *
 * La prevision la calcula el backend (exporta del PLC y compara con el
 * Excel). Aplicarla en TIA es un trabajo: la vista encola el sync, espera a
 * que termine y se queda con la prevision posterior.
 *
 * Solo hay un tipo de entidad, asi que no hay pestañas: una sola tabla con
 * el tag y el comentario, tanto de TIA como del Excel.
 */
import { computed, onMounted, ref } from "vue";
import { LayersIcon, SearchIcon, SquareCheckBigIcon } from "@lucide/vue";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardAction,
  CardContent,
  CardDescription,
  CardFooter,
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
import { Spinner } from "@/components/ui/spinner";
import { ENT_STATUS, useEntidadesStore } from "../stores/entidades.js";
import DialogoConfirmacion from "../../../nucleo/componentes/DialogoConfirmacion.vue";
import TablaDatos from "../../../nucleo/componentes/TablaDatos.vue";
import { useExcelStore } from "../stores/excel.js";
import { claseDeTransaccion } from "../transacciones.js";
import { usePlcStore } from "../../../nucleo/stores/plc.js";
import { useTiaStore } from "../../../nucleo/stores/tia.js";

const entidades = useEntidadesStore();
const excel = useExcelStore();
const plc = usePlcStore();
const tia = useTiaStore();

/** `true` si se puede generar la prevision. */
const puedeGenerar = computed(
  () =>
    tia.conectado &&
    excel.cargado &&
    Boolean(plc.seleccionado) &&
    !entidades.generando &&
    !entidades.aplicando,
);

/** `true` si se puede aplicar la prevision en TIA Portal. */
const puedeAplicar = computed(
  () =>
    entidades.hayPrevision &&
    tia.conectado &&
    excel.cargado &&
    Boolean(plc.seleccionado) &&
    !entidades.aplicando,
);

/** El estado de una fila, con su texto y su color. */
function estadoDe(fila) {
  return ENT_STATUS[fila.status] || { label: fila.status, clase: "text-muted-foreground" };
}

/** Opciones del filtro de estado; "" es Todos. */
const ESTADOS_FILTRO = [
  { valor: "", label: "Todos" },
  { valor: "agregar", label: "Agregar" },
  { valor: "renombrar", label: "Renombrar" },
  { valor: "eliminar", label: "Eliminar" },
  { valor: "sin_cambios", label: "Sin cambios" },
];

/** Campos de la fila que busca el filtro de texto: los de las columnas visibles. */
const CAMPOS_FILTRO = [
  "plc_tag",
  "status",
  "numero_tia",
  "numero_excel",
  "comment_tia",
  "comment_excel",
];

/**
 * Las columnas de la tabla del diff, como las pide TablaDatos.
 *
 * Dos columnas leen el mismo campo `plc_tag`: las claves son distintas
 * ("tag_actual" y "tag_deseado") y cada una lleva su `valor`.
 */
const COLUMNAS = [
  {
    clave: "numero",
    titulo: "#",
    mono: true,
    valor: (fila) => fila.numero_excel ?? fila.numero_tia,
    clase: () => "text-muted-foreground",
  },
  {
    clave: "tag_actual",
    titulo: "Tag Actual (TIA)",
    mono: true,
    valor: (fila) => (fila.status === "agregar" ? null : fila.plc_tag),
    clase: (fila) =>
      fila.status === "eliminar"
        ? "text-destructive-texto line-through"
        : "text-foreground",
  },
  {
    clave: "comment_tia",
    titulo: "Comentario Actual (TIA)",
    valor: (fila) => fila.comment_tia,
    clase: (fila) =>
      fila.status === "eliminar"
        ? "text-destructive-texto line-through"
        : "text-foreground",
  },
  {
    clave: "tag_deseado",
    titulo: "Tag Deseado (Excel)",
    mono: true,
    valor: (fila) => (fila.status === "eliminar" ? null : fila.plc_tag),
    clase: (fila) =>
      fila.status === "agregar"
        ? "text-primary-texto"
        : fila.status === "renombrar"
          ? "text-warning"
          : "text-muted-foreground",
  },
  {
    clave: "comment_deseado",
    titulo: "Comentario Deseado (Excel)",
    valor: (fila) => fila.comment_excel,
    clase: (fila) =>
      fila.status === "agregar"
        ? "text-primary-texto"
        : fila.status === "renombrar"
          ? "text-warning"
          : "text-muted-foreground",
  },
  {
    clave: "status",
    titulo: "Estado",
    valor: (fila) => estadoDe(fila).label,
    clase: (fila) => "whitespace-nowrap " + estadoDe(fila).clase,
  },
];

/** El mensaje del vacio: depende de si hay un filtro de texto o de estado. */
function mensajeVacio(estado) {
  return estado.filtro || estado.estadoFiltro
    ? "Sin resultados con el filtro actual."
    : "Sin operaciones.";
}

/** El texto del boton de generar. */
const textoGenerar = computed(() => {
  if (entidades.generando) return "Generando prevision…";
  return "Generar Previsión";
});

/** El texto del boton de aplicar. */
const textoAplicar = computed(
  () => `Aplicar Cambios en TIA Portal (${entidades.numeroDeCambios} cambios)`,
);

/** `true` mientras el dialogo de confirmacion esta abierto. */
const dialogoAbierto = ref(false);

/**
 * El texto de la confirmacion, con los numeros de la prevision actual.
 */
const textoConfirmacion = computed(
  () =>
    `¿Aplicar ${entidades.numeroDeCambios} cambios en TIA Portal?\n\n` +
    `Entidades:\n` +
    `\tAgregar: ${entidades.resumen.agregados}\n` +
    `\tRenombrar: ${entidades.resumen.renombrados}\n` +
    `\tEliminar: ${entidades.resumen.eliminados}\n\n` +
    `N_MAX (dimensiones):\n` +
    `\tActualizar: ${entidades.resumenNMax.actualizar}\n\n` +
    `Los "sin cambios" no se tocan.\n` +
    `Esta operación modifica el PLC.`,
);

/** Genera la prevision. */
async function generar() {
  await entidades.generar(plc.seleccionado);
}

/** Abre el dialogo de confirmacion. */
function abrirDialogo() {
  dialogoAbierto.value = true;
}

/** Cierra el dialogo sin aplicar nada. */
function cerrarDialogo() {
  dialogoAbierto.value = false;
}

/** Confirma: aplica los cambios en TIA Portal. */
async function confirmar() {
  dialogoAbierto.value = false;
  await entidades.aplicar(plc.seleccionado);
}

onMounted(() => {
  excel.hidratar();
  entidades.hidratar();
  entidades.cargarCatalogo();
});
</script>

<template>
  <div class="mx-auto flex w-full max-w-6xl flex-col gap-5" data-testid="entidades">
    <!-- ── la tarjeta de arriba: resumen y boton ────────────────────── -->
    <Card>
      <CardHeader>
        <CardTitle>Entidades</CardTitle>
        <CardDescription
          v-if="entidades.hayPrevision"
          class="text-xs"
          data-testid="entidades-resumen"
        >
          {{ entidades.resumen.total }} entidades analizadas —
          <span class="text-primary-texto">{{ entidades.resumen.agregados }} a agregar</span> ·
          <span class="text-warning">{{ entidades.resumen.renombrados }} a renombrar</span> ·
          <span class="text-destructive-texto">{{ entidades.resumen.eliminados }} a eliminar</span> ·
          <span class="text-muted-foreground">{{ entidades.resumen.sin_cambios }} sin cambios</span>
        </CardDescription>
        <CardAction>
          <Button
            type="button"
            variant="outline"
            size="sm"
            data-testid="entidades-generar"
            :disabled="!puedeGenerar"
            @click="generar"
          >
            <Spinner v-if="entidades.generando" data-icon="inline-start" />
            <SearchIcon v-else data-icon="inline-start" />
            {{ textoGenerar }}
          </Button>
        </CardAction>
      </CardHeader>
    </Card>

    <!-- ── la tarjeta del contenido ─────────────────────────────────── -->
    <Card data-testid="entidades-contenido">
      <!-- El relleno lo dan el primitivo (Card py-4, CardContent px-4);
           el CardContent solo ordena el contenido con el mismo ritmo que
           tenia antes (gap-4). -->
      <CardContent class="flex flex-col gap-4">
        <!-- la tarjeta de N_MAX -->
        <div
          v-if="entidades.hayPrevision && entidades.tarjetasNMax.length > 0"
          class="grid grid-cols-2 gap-2"
          data-testid="entidades-nmax"
        >
          <div
            v-for="tarjeta in entidades.tarjetasNMax"
            :key="tarjeta.name"
            class="rounded-lg border border-border p-3"
          >
            <div class="text-xs font-medium uppercase tracking-wider text-muted-foreground">
              {{ entidades.etiquetaNMax[tarjeta.name] || tarjeta.name }}
            </div>
            <div class="text-xl font-bold">
              <template v-if="tarjeta.status === 'actualizar'">
                <span class="inline-flex gap-1.5">
                  <span
                    v-if="tarjeta.actual !== null && tarjeta.actual !== undefined"
                    class="text-primary-texto"
                  >
                    {{ tarjeta.actual }}
                  </span>
                  <span class="text-muted-foreground">→</span>
                  <span class="text-warning">{{ tarjeta.nuevo }}</span>
                </span>
              </template>
              <template v-else>
                <span class="text-primary-texto">{{ tarjeta.nuevo }}</span>
              </template>
            </div>
          </div>
        </div>

        <!-- la tabla del diff -->
        <TablaDatos
          v-if="entidades.hayPrevision"
          :columnas="COLUMNAS"
          :filas="entidades.filas"
          placeholder-filtro="Filtrar por tag o comentario…"
          testid-prefijo="entidades"
          testid-tabla="entidades-tabla"
          :estados="{ clave: 'status', opciones: ESTADOS_FILTRO }"
          :campos-filtro="CAMPOS_FILTRO"
          :clave-fila="(fila) => fila.plc_tag + '-' + fila.status"
          :mensaje-vacio="mensajeVacio"
        />

        <div v-else class="min-h-56 overflow-auto rounded-lg border border-border">
          <Empty data-testid="entidades-vacio">
            <EmptyHeader>
              <EmptyMedia variant="icon">
                <LayersIcon />
              </EmptyMedia>
              <EmptyTitle>Sin prevision generada.</EmptyTitle>
              <EmptyDescription>
                Pulsa <strong class="text-foreground">"Generar Previsión"</strong> para ver el diff
                completo.
              </EmptyDescription>
            </EmptyHeader>
          </Empty>
        </div>

        <!-- el estado de las transacciones del ultimo sync -->
        <div
          v-if="entidades.transacciones.length > 0"
          class="rounded-lg border border-border p-3"
          data-testid="entidades-transacciones"
        >
          <div class="text-xs uppercase tracking-widest text-muted-foreground mb-1">Transacciones</div>
          <ul class="text-xs">
            <li
              v-for="transaccion in entidades.transacciones"
              :key="transaccion.nombre"
              class="flex flex-wrap gap-x-2"
            >
              <span class="text-foreground">{{ transaccion.nombre }}: </span>
              <span :class="claseDeTransaccion(transaccion.estado)">{{ transaccion.estado }}</span>
              <span v-if="transaccion.detalle" class="text-xs text-muted-foreground">
                {{ transaccion.detalle }}
              </span>
            </li>
          </ul>
        </div>
      </CardContent>
      <CardFooter class="justify-between">
        <span class="text-xs text-muted-foreground">
          Los "sin cambios" no se tocan. Esta operación modifica el PLC.
        </span>
        <Button
          type="button"
          data-testid="entidades-aplicar"
          :disabled="!puedeAplicar"
          @click="abrirDialogo"
        >
          <SquareCheckBigIcon data-icon="inline-start" />
          {{ textoAplicar }}
        </Button>
      </CardFooter>
    </Card>

    <!-- ── el dialogo de confirmacion ────────────────────────────────── -->
    <DialogoConfirmacion
      :abierto="dialogoAbierto"
      :texto="textoConfirmacion"
      prefijo="entidades"
      @confirmar="confirmar"
      @cancelar="cerrarDialogo"
    />
  </div>
</template>