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
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader } from "@/components/ui/card";
import {
  Empty,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from "@/components/ui/empty";
import { Spinner } from "@/components/ui/spinner";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { ENT_STATUS, useEntidadesStore } from "../stores/entidades.js";
import DialogoConfirmacion from "../../../nucleo/componentes/DialogoConfirmacion.vue";
import { useExcelStore } from "../stores/excel.js";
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

/** El texto del boton de generar. */
const textoGenerar = computed(() => {
  if (entidades.generando) return "Generando prevision…";
  return "🔍 Generar Previsión";
});

/** El texto del boton de aplicar. */
const textoAplicar = computed(
  () => `✅ Aplicar Cambios en TIA Portal (${entidades.numeroDeCambios} cambios)`,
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
    `  Agregar: ${entidades.resumen.agregados}\n` +
    `  Renombrar: ${entidades.resumen.renombrados}\n` +
    `  Eliminar: ${entidades.resumen.eliminados}\n\n` +
    `N_MAX (dimensiones):\n` +
    `  Actualizar: ${entidades.resumenNMax.actualizar}\n\n` +
    `Los "sin cambios" no se tocan.\n` +
    `Esta operacion modifica el PLC.`,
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

/** La clase del estado de una transaccion. */
function claseDeTransaccion(estado) {
  if (estado === "confirmada") return "text-green-600";
  if (estado === "revertida") return "text-red-600";
  return "text-muted-foreground";
}

onMounted(() => {
  excel.hidratar();
  entidades.hidratar();
  entidades.cargarCatalogo();
});
</script>

<template>
  <section class="flex-1 min-h-0 flex flex-col gap-4" data-testid="entidades">
    <!-- ── la tarjeta de arriba: resumen y boton ────────────────────── -->
    <Card class="flex justify-between items-center gap-3 p-4">
      <!-- El resumen es la descripcion de la tarjeta: el CardHeader lo
           lleva sin su padding propio (el relleno lo da la Card raiz). -->
      <CardHeader class="min-w-0 flex-1 p-0">
        <CardDescription
          v-if="entidades.hayPrevision"
          class="text-xs"
          data-testid="entidades-resumen"
        >
          {{ entidades.resumen.total }} entidades analizadas —
          <span class="text-primary">{{ entidades.resumen.agregados }} a agregar</span> ·
          <span class="text-amber-700">{{ entidades.resumen.renombrados }} a renombrar</span> ·
          <span class="text-red-700">{{ entidades.resumen.eliminados }} a eliminar</span> ·
          <span class="text-muted-foreground">{{ entidades.resumen.sin_cambios }} sin cambios</span>
        </CardDescription>
        <span v-else></span>
      </CardHeader>
      <Button
        type="button"
        variant="outline"
        size="sm"
        data-testid="entidades-generar"
        :disabled="!puedeGenerar"
        @click="generar"
      >
        <Spinner v-if="entidades.generando" data-icon="inline-start" />
        {{ textoGenerar }}
      </Button>
    </Card>

    <!-- ── el error ─────────────────────────────────────────────────── -->
    <div
      v-if="entidades.error"
      class="bg-card border border-border rounded p-3 text-xs text-destructive"
      data-testid="entidades-error"
    >
      ✗ {{ entidades.error }}
    </div>

    <!-- ── la tarjeta del contenido ─────────────────────────────────── -->
    <Card class="flex-1 min-h-0 flex flex-col overflow-hidden p-4" data-testid="entidades-contenido">
      <!-- El relleno lo da la Card raiz: el CardContent solo ordena el
           contenido con el mismo ritmo que tenia antes (gap-4). -->
      <CardContent class="flex min-h-0 flex-1 flex-col gap-4 p-0">
      <!-- la tarjeta de N_MAX -->
      <div
        v-if="entidades.hayPrevision && entidades.tarjetasNMax.length > 0"
        class="grid grid-cols-1 md:grid-cols-2 gap-2 mb-3"
        data-testid="entidades-nmax"
      >
        <div
          v-for="tarjeta in entidades.tarjetasNMax"
          :key="tarjeta.name"
          class="bg-card border border-border rounded p-3"
        >
          <div class="text-xs uppercase tracking-widest text-muted-foreground">
            {{ entidades.etiquetaNMax[tarjeta.name] || tarjeta.name }}
          </div>
          <div class="text-xl font-bold">
            <template v-if="tarjeta.status === 'actualizar'">
              <span class="inline-flex items-baseline gap-1.5">
                <span
                  v-if="tarjeta.actual !== null && tarjeta.actual !== undefined"
                  class="text-primary"
                >
                  {{ tarjeta.actual }}
                </span>
                <span class="text-muted-foreground">→</span>
                <span class="text-amber-700">{{ tarjeta.nuevo }}</span>
              </span>
            </template>
            <template v-else>
              <span class="text-primary">{{ tarjeta.nuevo }}</span>
            </template>
          </div>
        </div>
      </div>

      <!-- la tabla del diff -->
      <div class="flex-1 min-h-0 overflow-auto rounded border border-border mt-2">
        <Table v-if="entidades.hayPrevision" data-testid="entidades-tabla">
          <TableHeader class="sticky top-0 bg-muted text-xs uppercase">
            <TableRow>
              <TableHead class="w-14 text-muted-foreground">#</TableHead>
              <TableHead class="text-muted-foreground">Tag Actual (TIA)</TableHead>
              <TableHead class="text-muted-foreground">Comentario Actual (TIA)</TableHead>
              <TableHead class="text-muted-foreground">Tag Deseado (Excel)</TableHead>
              <TableHead class="text-muted-foreground">Comentario Deseado (Excel)</TableHead>
              <TableHead class="text-muted-foreground">Estado</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            <TableRow v-for="fila in entidades.filas" :key="fila.plc_tag + '-' + fila.status">
              <TableCell class="font-mono text-muted-foreground">
                {{ fila.numero_excel ?? fila.numero_tia ?? "—" }}
              </TableCell>
              <TableCell
                class="font-mono"
                :class="fila.status === 'eliminar' ? 'text-red-700 line-through' : 'text-foreground'"
              >
                {{ fila.status === "agregar" ? "—" : fila.plc_tag }}
              </TableCell>
              <TableCell
                :class="fila.status === 'eliminar' ? 'text-red-700 line-through' : 'text-foreground'"
              >
                {{ fila.comment_tia ?? "—" }}
              </TableCell>
              <TableCell
                class="font-mono"
                :class="
                  fila.status === 'agregar'
                    ? 'text-primary'
                    : fila.status === 'renombrar'
                      ? 'text-amber-800'
                      : 'text-muted-foreground'
                "
              >
                {{ fila.status === "eliminar" ? "—" : fila.plc_tag }}
              </TableCell>
              <TableCell
                :class="
                  fila.status === 'agregar'
                    ? 'text-primary'
                    : fila.status === 'renombrar'
                      ? 'text-amber-800'
                      : 'text-muted-foreground'
                "
              >
                {{ fila.comment_excel ?? "—" }}
              </TableCell>
              <TableCell class="whitespace-nowrap" :class="estadoDe(fila).clase">
                {{ estadoDe(fila).label }}
              </TableCell>
            </TableRow>
          </TableBody>
        </Table>

        <Empty v-else class="p-10" data-testid="entidades-vacio">
          <EmptyHeader>
            <EmptyMedia>
              <span class="text-5xl opacity-40" aria-hidden="true">🗂️</span>
            </EmptyMedia>
            <EmptyTitle>Sin prevision generada.</EmptyTitle>
            <EmptyDescription>
              Pulsa <strong class="text-primary">"🔍 Generar Previsión"</strong> para ver el diff
              completo.
            </EmptyDescription>
          </EmptyHeader>
        </Empty>
      </div>

      <!-- el boton de aplicar -->
      <Button
        type="button"
        class="mt-3 w-full"
        :disabled="!puedeAplicar"
        data-testid="entidades-aplicar"
        @click="abrirDialogo"
      >
        {{ textoAplicar }}
      </Button>

      <!-- el estado de las transacciones del ultimo sync -->
      <div
        v-if="entidades.transacciones.length > 0"
        class="mt-3 bg-card border border-border rounded p-3"
        data-testid="entidades-transacciones"
      >
        <div class="text-xs uppercase tracking-widest text-muted-foreground mb-1">Transacciones</div>
        <ul class="text-xs">
          <li
            v-for="transaccion in entidades.transacciones"
            :key="transaccion.nombre"
            class="flex flex-wrap items-baseline gap-x-2"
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
    </Card>

    <!-- ── el dialogo de confirmacion ────────────────────────────────── -->
    <DialogoConfirmacion
      :abierto="dialogoAbierto"
      :texto="textoConfirmacion"
      prefijo="entidades"
      @confirmar="confirmar"
      @cancelar="cerrarDialogo"
    />
  </section>
</template>
