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
import { Input } from "@/components/ui/input";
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
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group";
import { SearchIcon, SquareCheckBigIcon, ZapIcon } from "@lucide/vue";
import { DISP_STATUS, useDispositivosStore } from "../stores/dispositivos.js";
import DialogoConfirmacion from "../../../nucleo/componentes/DialogoConfirmacion.vue";
import { useExcelStore } from "../stores/excel.js";
import { claseDeTransaccion } from "../transacciones.js";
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

/** Opciones del filtro de estado; "" es Todos. */
const ESTADOS_FILTRO = [
  { valor: "", label: "Todos" },
  { valor: "agregar", label: "Agregar" },
  { valor: "renombrar", label: "Renombrar" },
  { valor: "eliminar", label: "Eliminar" },
  { valor: "sin_cambios", label: "Sin cambios" },
];

/** Texto del filtro por numero o nombre. */
const filtro = ref("");

/** Estado elegido en el filtro ("" = todos). */
const estadoFiltro = ref("");

/** Cambia el estado del filtro: reka emite undefined al pulsar la opcion activa. */
function cambiarEstado(valor) {
  estadoFiltro.value = valor ?? "";
}

/** Las filas visibles tras el filtro de texto y de estado. */
const filasFiltradas = computed(() => {
  const texto = filtro.value.trim().toLowerCase();
  return filas.value.filter((fila) => {
    if (estadoFiltro.value && fila.status !== estadoFiltro.value) return false;
    if (!texto) return true;
    return Object.values(fila).some((valor) =>
      String(valor ?? "").toLowerCase().includes(texto),
    );
  });
});

/** El estado de una fila, con su texto y su color. */
function estadoDe(fila) {
  return DISP_STATUS[fila.status] || { label: fila.status, clase: "text-muted-foreground" };
}

/** El texto del boton de generar. */
const textoGenerar = computed(() => {
  if (dispositivos.generando) return "Generando prevision…";
  return "Generar Previsión";
});

/** El texto del boton de aplicar. */
const textoAplicar = computed(
  () => `Aplicar Cambios en TIA Portal (${dispositivos.numeroDeCambios} cambios)`,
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
    `\tAgregar: ${dispositivos.resumen.agregados}\n` +
    `\tRenombrar: ${dispositivos.resumen.renombrados}\n` +
    `\tEliminar: ${dispositivos.resumen.eliminados}\n\n` +
    `N_MAX (dimensiones):\n` +
    `\tActualizar: ${dispositivos.resumenNMax.actualizar}\n\n` +
    `Los "sin cambios" no se tocan.\n` +
    `Esta operación modifica el PLC.`,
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
  <div class="mx-auto flex w-full max-w-6xl flex-col gap-5" data-testid="dispositivos">
    <!-- ── la tarjeta de arriba: resumen y boton ────────────────────── -->
    <Card>
      <CardHeader>
        <CardTitle>Dispositivos</CardTitle>
        <CardDescription
          v-if="dispositivos.hayPrevision"
          class="text-xs"
          data-testid="dispositivos-resumen"
        >
          {{ dispositivos.resumen.total }} dispositivos analizados —
          <span class="text-primary-texto">{{ dispositivos.resumen.agregados }} a agregar</span> ·
          <span class="text-warning">{{ dispositivos.resumen.renombrados }} a renombrar</span> ·
          <span class="text-destructive-texto">{{ dispositivos.resumen.eliminados }} a eliminar</span> ·
          <span class="text-muted-foreground">{{ dispositivos.resumen.sin_cambios }} sin cambios</span>
        </CardDescription>
        <CardAction>
          <Button
            type="button"
            variant="outline"
            size="sm"
            data-testid="dispositivos-generar"
            :disabled="!puedeGenerar"
            @click="generar"
          >
            <Spinner v-if="dispositivos.generando" data-icon="inline-start" />
            <SearchIcon v-else data-icon="inline-start" />
            {{ textoGenerar }}
          </Button>
        </CardAction>
      </CardHeader>
    </Card>

    <!-- ── la tarjeta del contenido ─────────────────────────────────── -->
    <Card data-testid="dispositivos-contenido">
      <!-- El relleno lo dan el primitivo (Card py-4, CardContent px-4);
           el CardContent solo ordena el contenido con el mismo ritmo que
           tenia antes (gap-4). -->
      <CardContent class="flex flex-col gap-4">
      <!-- las tarjetas de N_MAX -->
      <div
        v-if="dispositivos.hayPrevision && dispositivos.tarjetasNMax.length > 0"
        class="grid grid-cols-3 gap-2"
        data-testid="dispositivos-nmax"
      >
        <div
          v-for="tarjeta in dispositivos.tarjetasNMax"
          :key="tarjeta.name"
          class="rounded-lg border border-border p-3"
        >
          <div class="text-xs font-medium uppercase tracking-wider text-muted-foreground">
            {{ dispositivos.etiquetaNMax[tarjeta.name] || tarjeta.name }}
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

      <!-- las pestañas por tipo y la tabla del diff -->
      <Tabs v-if="dispositivos.hayPrevision" v-model="tipoActivo">
        <div class="overflow-x-auto pb-1" data-testid="dispositivos-pestanas">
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
        >
          <!-- el filtro de la tabla: los refs son compartidos entre pestanas -->
          <div class="flex flex-wrap items-center gap-3 py-4">
            <Input
              v-model="filtro"
              type="text"
              placeholder="Filtrar por número o nombre…"
              class="w-64"
              data-testid="dispositivos-filtro"
            />
            <ToggleGroup
              type="single"
              variant="outline"
              size="default"
              :model-value="estadoFiltro"
              data-testid="dispositivos-estados"
              @update:model-value="cambiarEstado"
            >
              <ToggleGroupItem v-for="opcion in ESTADOS_FILTRO" :key="opcion.valor" :value="opcion.valor">
                {{ opcion.label }}
              </ToggleGroupItem>
            </ToggleGroup>
          </div>

          <div class="min-h-56 overflow-auto rounded-lg border border-border">
            <Table data-testid="dispositivos-tabla">
              <TableHeader class="sticky top-0 bg-muted">
                <TableRow>
                  <TableHead class="w-14 text-muted-foreground">#</TableHead>
                  <TableHead class="text-muted-foreground">Actual (TIA)</TableHead>
                  <TableHead class="text-muted-foreground">Deseado (Excel)</TableHead>
                  <TableHead class="text-muted-foreground">Estado</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                <TableRow v-for="fila in filasFiltradas" :key="fila.type + '-' + fila.uid">
                  <TableCell class="font-mono text-muted-foreground">{{ fila.numero }}</TableCell>
                  <TableCell
                    class="font-mono"
                    :class="fila.status === 'eliminar' ? 'text-destructive-texto line-through' : 'text-foreground'"
                  >
                    {{ fila.actual || "—" }}
                  </TableCell>
                  <TableCell
                    class="font-mono"
                    :class="
                      fila.status === 'agregar'
                        ? 'text-primary-texto'
                        : fila.status === 'renombrar'
                          ? 'text-warning'
                          : 'text-muted-foreground'
                    "
                  >
                    {{ fila.nuevo || "—" }}
                  </TableCell>
                  <TableCell class="whitespace-nowrap" :class="estadoDe(fila).clase">
                    {{ estadoDe(fila).label }}
                  </TableCell>
                </TableRow>
                <TableEmpty v-if="filasFiltradas.length === 0" :colspan="4">
                  {{ filtro || estadoFiltro
                    ? "Sin resultados con el filtro actual."
                    : `Sin dispositivos para "${tipoActivo}".` }}
                </TableEmpty>
              </TableBody>
            </Table>
          </div>
          <div class="flex items-center py-2 text-sm text-muted-foreground">
            {{ filasFiltradas.length }} de {{ filas.length }}
            fila{{ filasFiltradas.length === 1 ? "" : "s" }}
          </div>
        </TabsContent>
      </Tabs>

      <div v-else class="min-h-56 overflow-auto rounded-lg border border-border">
        <Empty data-testid="dispositivos-vacio">
          <EmptyHeader>
            <EmptyMedia variant="icon">
              <ZapIcon />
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
        v-if="dispositivos.transacciones.length > 0"
        class="rounded-lg border border-border p-3"
        data-testid="dispositivos-transacciones"
      >
        <div class="text-xs uppercase tracking-widest text-muted-foreground mb-1">Transacciones</div>
        <ul class="text-xs">
          <li
            v-for="transaccion in dispositivos.transacciones"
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
          data-testid="dispositivos-aplicar"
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
      prefijo="dispositivos"
      @confirmar="confirmar"
      @cancelar="cerrarDialogo"
    />
  </div>
</template>
