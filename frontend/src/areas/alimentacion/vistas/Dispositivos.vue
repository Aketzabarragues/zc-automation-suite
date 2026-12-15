<script setup>
/**
 * Dispositivos: la prevision de los dispositivos del PLC frente al Excel.
 *
 * La prevision la calcula el backend (exporta del PLC y compara con el
 * Excel). Aplicarla en TIA es un trabajo: la vista encola el sync, espera a
 * que termine y se queda con la prevision posterior.
 */
import { computed, onMounted, ref, watch } from "vue";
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
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import {
  Table,
  TableBody,
  TableCell,
  TableEmpty,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { DISP_STATUS, useDispositivosStore } from "../stores/dispositivos.js";
import DialogoConfirmacion from "../../../nucleo/componentes/DialogoConfirmacion.vue";
import { useExcelStore } from "../stores/excel.js";
import { usePlcStore } from "../../../nucleo/stores/plc.js";
import { useTiaStore } from "../../../nucleo/stores/tia.js";

const dispositivos = useDispositivosStore();
const excel = useExcelStore();
const plc = usePlcStore();
const tia = useTiaStore();

/** El tipo de dispositivo cuyo diff se muestra. */
const tipoActivo = ref("");

/** `true` si se puede generar la prevision. */
const puedeGenerar = computed(
  () =>
    tia.conectado &&
    excel.cargado &&
    Boolean(plc.seleccionado) &&
    !dispositivos.generando &&
    !dispositivos.aplicando,
);

/** `true` si se puede aplicar la prevision en TIA Portal. */
const puedeAplicar = computed(
  () =>
    dispositivos.hayPrevision &&
    tia.conectado &&
    excel.cargado &&
    Boolean(plc.seleccionado) &&
    !dispositivos.aplicando,
);

/** Las filas del diff del tipo activo, ordenadas por numero. */
const filas = computed(() => {
  const todas = (dispositivos.vigente && dispositivos.vigente.todos) || [];
  return todas
    .filter((fila) => fila.type === tipoActivo.value)
    .sort((a, b) => {
      const an = typeof a.numero === "number" ? a.numero : 0;
      const bn = typeof b.numero === "number" ? b.numero : 0;
      return an - bn;
    });
});

/** El estado de una fila, con su texto y su color. */
function estadoDe(fila) {
  return DISP_STATUS[fila.status] || { label: fila.status, clase: "text-muted-foreground" };
}

/** El texto del boton de generar. */
const textoGenerar = computed(() => {
  if (dispositivos.generando) return "Generando prevision…";
  return "🔍 Generar Previsión";
});

/** El texto del boton de aplicar. */
const textoAplicar = computed(
  () => `✅ Aplicar Cambios en TIA Portal (${dispositivos.numeroDeCambios} cambios)`,
);

/** `true` mientras el dialogo de confirmacion esta abierto. */
const dialogoAbierto = ref(false);

/**
 * El texto de la confirmacion, con los numeros de la prevision actual.
 */
const textoConfirmacion = computed(
  () =>
    `¿Aplicar ${dispositivos.numeroDeCambios} cambios en TIA Portal?\n\n` +
    `Dispositivos:\n` +
    `  Agregar: ${dispositivos.resumen.agregados}\n` +
    `  Renombrar: ${dispositivos.resumen.renombrados}\n` +
    `  Eliminar: ${dispositivos.resumen.eliminados}\n\n` +
    `N_MAX (dimensiones):\n` +
    `  Actualizar: ${dispositivos.resumenNMax.actualizar}\n\n` +
    `Los "sin cambios" no se tocan.\n` +
    `Esta operacion modifica el PLC.`,
);

/** Genera la prevision. */
async function generar() {
  await dispositivos.generar(plc.seleccionado);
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
  await dispositivos.aplicar(plc.seleccionado);
}

/** La clase del estado de una transaccion. */
function claseDeTransaccion(estado) {
  if (estado === "confirmada") return "text-green-600";
  if (estado === "revertida") return "text-red-600";
  return "text-muted-foreground";
}

// Al llegar el catalogo, se ensena la primera pestaña.
watch(
  () => dispositivos.pestanas,
  (pestanas) => {
    if (!pestanas.length) {
      tipoActivo.value = "";
      return;
    }
    if (!pestanas.some((pestana) => pestana.hw_type === tipoActivo.value)) {
      tipoActivo.value = pestanas[0].hw_type;
    }
  },
  { immediate: true },
);

onMounted(() => {
  excel.hidratar();
  dispositivos.hidratar();
  dispositivos.cargarCatalogo();
});
</script>

<template>
  <section class="flex-1 min-h-0 flex flex-col gap-4" data-testid="dispositivos">
    <!-- ── la tarjeta de arriba: resumen y boton ────────────────────── -->
    <Card class="flex justify-between items-center gap-3 p-4">
      <!-- El resumen es la descripcion de la tarjeta: el CardHeader lo
           lleva sin su padding propio (el relleno lo da la Card raiz). -->
      <CardHeader class="min-w-0 flex-1 p-0">
        <CardDescription
          v-if="dispositivos.hayPrevision"
          class="text-xs"
          data-testid="dispositivos-resumen"
        >
          {{ dispositivos.resumen.total }} dispositivos analizados —
          <span class="text-primary">{{ dispositivos.resumen.agregados }} a agregar</span> ·
          <span class="text-amber-700">{{ dispositivos.resumen.renombrados }} a renombrar</span> ·
          <span class="text-red-700">{{ dispositivos.resumen.eliminados }} a eliminar</span> ·
          <span class="text-muted-foreground">{{ dispositivos.resumen.sin_cambios }} sin cambios</span>
        </CardDescription>
        <span v-else></span>
      </CardHeader>
      <Button
        type="button"
        variant="outline"
        size="sm"
        data-testid="dispositivos-generar"
        :disabled="!puedeGenerar"
        @click="generar"
      >
        <Spinner v-if="dispositivos.generando" data-icon="inline-start" />
        {{ textoGenerar }}
      </Button>
    </Card>

    <!-- ── el error ─────────────────────────────────────────────────── -->
    <div
      v-if="dispositivos.error"
      class="bg-card border border-border rounded p-3 text-xs text-destructive"
      data-testid="dispositivos-error"
    >
      ✗ {{ dispositivos.error }}
    </div>

    <!-- ── la tarjeta del contenido ─────────────────────────────────── -->
    <Card class="flex-1 min-h-0 flex flex-col overflow-hidden p-4" data-testid="dispositivos-contenido">
      <!-- El relleno lo da la Card raiz: el CardContent solo ordena el
           contenido con el mismo ritmo que tenia antes (gap-4). -->
      <CardContent class="flex min-h-0 flex-1 flex-col gap-4 p-0">
      <!-- las tarjetas de N_MAX -->
      <div
        v-if="dispositivos.hayPrevision && dispositivos.tarjetasNMax.length > 0"
        class="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-2 mb-3"
        data-testid="dispositivos-nmax"
      >
        <div
          v-for="tarjeta in dispositivos.tarjetasNMax"
          :key="tarjeta.name"
          class="bg-card border border-border rounded p-3"
        >
          <div class="text-xs uppercase tracking-widest text-muted-foreground">
            {{ dispositivos.etiquetaNMax[tarjeta.name] || tarjeta.name }}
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

      <!-- las pestañas por tipo y la tabla del diff -->
      <Tabs
        v-if="dispositivos.hayPrevision"
        v-model="tipoActivo"
        class="min-h-0 flex flex-col"
      >
        <div class="overflow-x-auto" data-testid="dispositivos-pestanas">
          <TabsList class="w-max min-w-full">
            <TabsTrigger
              v-for="pestana in dispositivos.pestanas"
              :key="pestana.hw_type"
              :value="pestana.hw_type"
              :data-testid="'dispositivos-tipo-' + pestana.hw_type"
            >
              {{ pestana.label }}
              <span class="text-muted-foreground opacity-70">
                ({{ dispositivos.contadorPorTipo[pestana.hw_type] || 0 }})
              </span>
            </TabsTrigger>
          </TabsList>
        </div>

        <TabsContent
          v-for="pestana in dispositivos.pestanas"
          :key="pestana.hw_type"
          :value="pestana.hw_type"
          class="min-h-0 flex flex-1 flex-col"
        >
          <div class="flex-1 min-h-0 overflow-auto rounded border border-border mt-2">
            <Table data-testid="dispositivos-tabla">
              <TableHeader class="sticky top-0 bg-muted text-xs uppercase">
                <TableRow>
                  <TableHead class="w-14 text-muted-foreground">#</TableHead>
                  <TableHead class="text-muted-foreground">Actual (TIA)</TableHead>
                  <TableHead class="text-muted-foreground">Deseado (Excel)</TableHead>
                  <TableHead class="text-muted-foreground">Estado</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                <TableRow v-for="fila in filas" :key="fila.type + '-' + fila.uid">
                  <TableCell class="font-mono text-muted-foreground">{{ fila.numero }}</TableCell>
                  <TableCell
                    class="font-mono"
                    :class="fila.status === 'eliminar' ? 'text-red-700 line-through' : 'text-foreground'"
                  >
                    {{ fila.actual || "—" }}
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
                    {{ fila.nuevo || "—" }}
                  </TableCell>
                  <TableCell class="whitespace-nowrap" :class="estadoDe(fila).clase">
                    {{ estadoDe(fila).label }}
                  </TableCell>
                </TableRow>
                <TableEmpty v-if="filas.length === 0" :colspan="4">
                  ⚠️ Sin dispositivos para "{{ tipoActivo }}".
                </TableEmpty>
              </TableBody>
            </Table>
          </div>
        </TabsContent>
      </Tabs>

      <Empty v-else class="p-10" data-testid="dispositivos-vacio">
        <EmptyHeader>
          <EmptyMedia>
            <span class="text-5xl opacity-40" aria-hidden="true">⚡</span>
          </EmptyMedia>
          <EmptyTitle>Sin prevision generada.</EmptyTitle>
          <EmptyDescription>
            Pulsa <strong class="text-primary">"🔍 Generar Previsión"</strong> para ver el diff
            completo.
          </EmptyDescription>
        </EmptyHeader>
      </Empty>

      <!-- el boton de aplicar -->
      <Button
        type="button"
        class="mt-3 w-full"
        :disabled="!puedeAplicar"
        data-testid="dispositivos-aplicar"
        @click="abrirDialogo"
      >
        {{ textoAplicar }}
      </Button>

      <!-- el estado de las transacciones del ultimo sync -->
      <div
        v-if="dispositivos.transacciones.length > 0"
        class="mt-3 bg-card border border-border rounded p-3"
        data-testid="dispositivos-transacciones"
      >
        <div class="text-xs uppercase tracking-widest text-muted-foreground mb-1">Transacciones</div>
        <ul class="text-xs">
          <li
            v-for="transaccion in dispositivos.transacciones"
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
      prefijo="dispositivos"
      @confirmar="confirmar"
      @cancelar="cerrarDialogo"
    />
  </section>
</template>
