<script setup>
/**
 * ComentariosProceso: el diff de los comentarios de los DBs de un proceso y
 * su aplicacion en TIA Portal.
 *
 * Se monta inline dentro de la vista de Procesos, debajo de las tarjetas de
 * accion. Recibe la fila del proceso (o su uid) y emite `cerrar` para que el
 * padre colapse el panel.
 *
 * El boton de "Aplicar" vive aqui (no en la vista padre): es el unico
 * indicador de feedback de una operacion larga contra TIA, asi que el
 * dialogo de confirmacion y el estado de las transacciones tambien.
 */
import { computed, ref } from "vue";
import {
  CircleCheckIcon,
  MessageSquareIcon,
  SearchIcon,
  SquareCheckBigIcon,
  TriangleAlertIcon,
} from "@lucide/vue";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Empty,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from "@/components/ui/empty";
import { Input } from "@/components/ui/input";
import { Spinner } from "@/components/ui/spinner";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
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
import { ARRAYS, PROC_STATUS, useProcesosStore } from "../stores/procesos.js";
import DialogoConfirmacion from "../../../nucleo/componentes/DialogoConfirmacion.vue";
import { useExcelStore } from "../stores/excel.js";
import { claseDeTransaccion } from "../transacciones.js";
import { usePlcStore } from "../../../nucleo/stores/plc.js";
import { useTiaStore } from "../../../nucleo/stores/tia.js";

const props = defineProps({
  /** La fila del Excel del proceso, o `null`. */
  proceso: { type: Object, default: null },
  /** El uid del proceso, si se pasa en vez de la fila. */
  uid: { type: Number, default: null },
});

const emit = defineEmits(["cerrar"]);

const procesos = useProcesosStore();
const excel = useExcelStore();
const plc = usePlcStore();
const tia = useTiaStore();

/** El uid del proceso: del prop `proceso` o del prop `uid`. */
const procUid = computed(() =>
  props.proceso ? props.proceso.uid : props.uid,
);

/**
 * La prevision vigente del proceso.
 *
 * El store ya la filtra por PLC y por conexion con TIA: si el operario
 * cambia de PLC o se pierde TIA, la prevision deja de valer.
 */
const prevision = computed(() => {
  const p = procesos.vigente;
  if (!p) return null;
  if (procUid.value == null) return null;
  if (p.proc_uid !== procUid.value) return null;
  return p;
});

/**
 * La prevision del proceso, sin el filtro de PLC ni de TIA.
 *
 * La tabla y las pestanas usan la prevision vigente (si no, no se ven).
 * El boton de aplicar y los avisos usan esta: el operario tiene que ver
 * por que no puede aplicar aunque el PLC se haya deseleccionado.
 */
const previsionProceso = computed(() => {
  const p = procesos.prevision;
  if (!p) return null;
  if (procUid.value == null) return null;
  if (p.proc_uid !== procUid.value) return null;
  return p;
});

/** `true` si hay prevision con las precondiciones cumplidas. */
const hayPrevision = computed(() => Boolean(prevision.value && prevision.value.precondiciones_ok));

/** `true` si la prevision del proceso tiene las precondiciones cumplidas. */
const hayPrevisionProceso = computed(() =>
  Boolean(previsionProceso.value && previsionProceso.value.precondiciones_ok),
);

/** La pestana activa: uno de `PReal`, `PInt` o `ALM`. */
const pestanaActiva = ref("PReal");

/** El nombre del proceso, para la cabecera. */
const nombreProceso = computed(() => (props.proceso ? props.proceso.nombre : ""));

/** El codigo del proceso, para la cabecera. */
const codigoProceso = computed(() => (props.proceso ? props.proceso.codigo : ""));

/** `true` si la prevision del proceso incumple las precondiciones. */
const precondIncumplidas = computed(() =>
  Boolean(previsionProceso.value && !previsionProceso.value.precondiciones_ok),
);

/** Los bloques que faltan en el PLC, unidos con ` · ` (vacio si no hay). */
const precondBloques = computed(() =>
  (previsionProceso.value?.missing_blocks || []).join(" · "),
);

/**
 * Las filas del bloque "Bloques TIA objetivo", con la marca de presencia en
 * el PLC. `existe` es `null` cuando el backend no lo dice.
 */
const nombresTiaConEstado = computed(() => {
  const p = previsionProceso.value;
  if (!p || !p.db_param_name) return [];
  const dp = p.db_present;
  return [
    {
      label: "DB parámetros",
      nombre: p.db_param_name,
      existe: dp && typeof dp.param === "boolean" ? dp.param : null,
    },
    {
      label: "DB alarmas",
      nombre: p.db_alm_name,
      existe: dp && typeof dp.alm === "boolean" ? dp.alm : null,
    },
    {
      label: "Tabla de variables",
      nombre: p.table_name,
      existe: typeof p.table_present === "boolean" ? p.table_present : null,
    },
  ];
});

/** Las filas del array de la pestana activa. */
const filas = computed(() => procesos.filasDe(pestanaActiva.value));

/** Opciones del filtro de estado; "" es Todos. */
const ESTADOS_FILTRO = [
  { valor: "", label: "Todos" },
  { valor: "agregar", label: "Agregar" },
  { valor: "renombrar", label: "Renombrar" },
  { valor: "eliminar", label: "Eliminar" },
  { valor: "sin_cambios", label: "Sin cambios" },
];

/** Texto del filtro por slot o valor. */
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
    if (estadoFiltro.value && fila.action !== estadoFiltro.value) return false;
    if (!texto) return true;
    return Object.values(fila).some((valor) =>
      String(valor ?? "").toLowerCase().includes(texto),
    );
  });
});

/**
 * El numero de cambios de una pestana (renombrar + agregar + eliminar), del
 * `summary` que calcula el backend. `sin_cambios` no cuenta.
 */
function cambiosDe(array) {
  return procesos.cambiosDe(array);
}

/**
 * Los N_MAX a actualizar: los que cambian de valor.
 *
 * En TIA V18 los arrays de comentarios salen vacios (no hay SimaticSD), asi
 * que el unico cambio posible es el N_MAX.
 */
const nmaxAAplicar = computed(() => {
  const p = previsionProceso.value;
  if (!p || !p.nmax || !p.nmax.summary) return 0;
  return p.nmax.summary.actualizar || 0;
});

/** El total de slots analizados. */
const totalOps = computed(() => {
  const p = previsionProceso.value;
  if (!p || !p.summary) return 0;
  return p.summary.total || 0;
});

/** El resumen de la prevision del proceso. */
const resumen = computed(() => {
  const p = previsionProceso.value;
  if (!p || !p.summary) {
    return { total: 0, agregados: 0, renombrados: 0, eliminados: 0, sin_cambios: 0 };
  }
  return p.summary;
});

/** Las tarjetas de N_MAX de la prevision del proceso. */
const tarjetasNMax = computed(() => {
  const p = previsionProceso.value;
  if (!p || !p.nmax) return [];
  return p.nmax.todos || [];
});

/** `true` si hay PLC seleccionado. */
const hayPlc = computed(() => Boolean(plc.seleccionado));

/**
 * `true` si se puede aplicar la prevision en TIA Portal.
 *
 * Con `summary.total > 0` es el criterio de main. El caso de V18 se cubre
 * con los N_MAX a actualizar: ahi los arrays salen vacios.
 */
const puedeAplicar = computed(
  () =>
    hayPrevisionProceso.value &&
    tia.conectado &&
    excel.cargado &&
    hayPlc.value &&
    !procesos.aplicando &&
    (totalOps.value > 0 || nmaxAAplicar.value > 0),
);

/** `true` si se puede generar la prevision. */
const puedeGenerar = computed(
  () =>
    tia.conectado &&
    excel.cargado &&
    hayPlc.value &&
    procUid.value != null &&
    !procesos.generando &&
    !procesos.aplicando,
);

/** El estado de una fila, con su texto y su color. */
function estadoDe(fila) {
  return PROC_STATUS[fila.action] || { label: fila.action, clase: "text-muted-foreground" };
}

/**
 * El texto del boton de generar.
 *
 * La lupa estatica es un `<SearchIcon />`; mientras genera, el boton lleva
 * un `<Spinner />` en su lugar (el texto no la duplica).
 */
const textoGenerar = computed(() => {
  if (procesos.generando) return "Generando…";
  return "Generar Previsión";
});

/** El texto del boton de aplicar (el icono y el Spinner de carga van aparte). */
const textoAplicar = computed(() => {
  if (procesos.aplicando) return "Aplicando…";
  return "Aplicar al PLC";
});

/** El motivo por el que el boton de aplicar esta deshabilitado. */
const motivoAplicar = computed(() => {
  if (!hayPlc.value) return "Selecciona un PLC primero";
  if (totalOps.value === 0 && nmaxAAplicar.value === 0) return "No hay cambios que aplicar";
  return "";
});

/** `true` mientras el dialogo de confirmacion esta abierto. */
const dialogoAbierto = ref(false);

/**
 * El texto de la confirmacion, con los numeros de la prevision actual.
 */
const textoConfirmacion = computed(() => {
  const resumen = procesos.resumen;
  const nmax = procesos.resumenNMax;
  return (
    `¿Aplicar ${procesos.numeroDeCambios} cambios en TIA Portal?\n\n` +
    `Comentarios de DB:\n` +
    `\tAgregar: ${resumen.agregados}\n` +
    `\tRenombrar: ${resumen.renombrados}\n` +
    `\tEliminar: ${resumen.eliminados}\n\n` +
    `N_MAX (dimensiones):\n` +
    `\tActualizar: ${nmax.actualizar}\n\n` +
    `Los "sin cambios" no se tocan.\n` +
    `Esta operación modifica el PLC.`
  );
});

/** Genera la prevision. */
async function generar() {
  await procesos.generar(plc.seleccionado, procUid.value);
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
  await procesos.aplicar(plc.seleccionado, procUid.value);
}
</script>

<template>
  <div class="flex flex-col gap-3" data-testid="procesos-comentarios">
    <!-- ── la cabecera ────────────────────────────────────────────── -->
    <header class="flex flex-wrap items-start justify-between gap-2">
      <div>
        <h2 class="text-lg font-bold text-foreground flex items-center gap-2">
          <MessageSquareIcon class="size-4" aria-hidden="true" />
          Actualizar comentarios de DB
        </h2>
        <p v-if="proceso" class="text-xs text-muted-foreground mt-0.5">
          Proceso
          <span class="font-semibold text-foreground">{{ nombreProceso }}</span>
          (<span class="font-mono">{{ codigoProceso }}</span>,
          uid <span class="font-mono">{{ procUid }}</span>)
        </p>
        <p v-else class="text-xs text-warning mt-0.5">
          Selecciona un proceso en la vista "Procesos" primero.
        </p>

        <!-- el resumen de la prevision -->
        <p
          v-if="hayPrevisionProceso"
          class="text-xs text-muted-foreground mt-0.5"
          data-testid="procesos-resumen"
        >
          <span class="text-muted-foreground">{{ totalOps }} slots analizados —</span>
          <span class="text-warning">{{ resumen.renombrados }} a renombrar</span>
          ·
          <span class="text-primary-texto">{{ resumen.agregados }} a agregar</span>
          ·
          <span class="text-destructive-texto">{{ resumen.eliminados }} a eliminar</span>
          ·
          <span class="text-muted-foreground">{{ resumen.sin_cambios }} sin cambios</span>
        </p>
      </div>

      <div class="flex gap-2">
        <Button
          type="button"
          variant="outline"
          size="sm"
          data-testid="proc-sync-close"
          @click="emit('cerrar')"
        >
          Cerrar
        </Button>
        <Button
          type="button"
          variant="outline"
          size="sm"
          data-testid="proc-sync-generate-preview"
          :disabled="!puedeGenerar"
          @click="generar"
        >
          <Spinner v-if="procesos.generando" data-icon="inline-start" />
          <SearchIcon v-else data-icon="inline-start" />
          {{ textoGenerar }}
        </Button>
      </div>
    </header>

    <!-- ── el banner de precondiciones ────────────────────────────── -->
    <Alert
      v-if="precondIncumplidas"
      class="bg-warning/10 border-warning text-warning"
      data-testid="procesos-precond"
    >
      <TriangleAlertIcon aria-hidden="true" />
      <AlertTitle>Precondiciones no cumplidas</AlertTitle>
      <AlertDescription v-if="precondBloques">
        Faltan en el PLC: {{ precondBloques }}
      </AlertDescription>
    </Alert>

    <!-- ── los bloques TIA objetivo ───────────────────────────────── -->
    <div
      v-if="previsionProceso && previsionProceso.db_param_name"
      class="rounded-lg border border-border p-3 text-xs"
      data-testid="procesos-bloques-tia"
    >
      <div class="text-muted-foreground mb-1 font-semibold">Bloques TIA objetivo</div>
      <div
        v-for="row in nombresTiaConEstado"
        :key="row.label"
        class="font-mono"
        :class="row.existe === false ? 'text-destructive-texto' : 'text-foreground'"
      >
        {{ row.label }}:
        <span class="font-semibold">{{ row.nombre }}</span>
        <span v-if="row.existe === false" class="ml-1 text-xs text-destructive-texto">
          (no existe en PLC)
        </span>
      </div>
    </div>

    <!-- ── las tarjetas de N_MAX ──────────────────────────────────── -->
    <div
      v-if="tarjetasNMax.length > 0"
      class="grid grid-cols-3 gap-2"
      data-testid="proc-sync-nmax-cards"
    >
      <div
        v-for="tarjeta in tarjetasNMax"
        :key="tarjeta.name"
        :data-testid="'proc-sync-nmax-' + tarjeta.kind"
        class="rounded-lg border border-border p-3"
      >
        <div class="text-xs font-medium uppercase tracking-wider text-muted-foreground">
          {{ procesos.etiquetaNMax(tarjeta) }}
        </div>
        <div class="text-xl font-bold">
          <template v-if="tarjeta.status === 'actualizar'">
            <span class="inline-flex items-baseline gap-1.5">
              <span
                v-if="tarjeta.actual !== null && tarjeta.actual !== undefined"
                class="text-primary-texto"
              >
                {{ tarjeta.actual }}
              </span>
              <span v-else class="text-muted-foreground">?</span>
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

    <!-- ── las pestanas de los arrays ─────────────────────────────── -->
    <Tabs v-if="hayPrevision" v-model="pestanaActiva">
      <div class="overflow-x-auto pb-1" data-testid="procesos-pestanas">
        <TabsList class="w-max min-w-full">
          <TabsTrigger v-for="array in ARRAYS" :key="array" :value="array">
            {{ array === "PReal" ? "Parámetros reales" : array === "PInt" ? "Parámetros Enteros" : "Alarmas" }}
            <Badge v-if="cambiosDe(array) > 0" class="ml-1">
              {{ cambiosDe(array) }}
            </Badge>
          </TabsTrigger>
        </TabsList>
      </div>

      <!-- el filtro de la tabla -->
      <div class="flex flex-wrap items-center gap-3 py-4">
        <Input
          v-model="filtro"
          type="text"
          placeholder="Filtrar por slot o valor…"
          class="w-64"
          data-testid="procesos-filtro"
        />
        <ToggleGroup
          type="single"
          variant="outline"
          size="default"
          :model-value="estadoFiltro"
          data-testid="procesos-estados"
          @update:model-value="cambiarEstado"
        >
          <ToggleGroupItem v-for="opcion in ESTADOS_FILTRO" :key="opcion.valor" :value="opcion.valor">
            {{ opcion.label }}
          </ToggleGroupItem>
        </ToggleGroup>
      </div>

      <!-- ── la tabla del diff ──────────────────────────────────────── -->
      <div class="min-h-56 overflow-auto rounded-lg border border-border">
        <Table data-testid="procesos-tabla">
          <TableHeader class="sticky top-0 bg-muted">
            <TableRow>
              <TableHead class="w-14 text-muted-foreground">#</TableHead>
              <TableHead class="text-muted-foreground">Actual (TIA)</TableHead>
              <TableHead class="text-muted-foreground">Deseado (Excel)</TableHead>
              <TableHead class="w-28 text-muted-foreground">Estado</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            <TableRow
              v-for="fila in filasFiltradas"
              :key="pestanaActiva + '-' + fila.slot"
              :data-testid="'proc-sync-row-' + pestanaActiva + '-' + fila.slot"
            >
              <TableCell class="font-mono whitespace-nowrap">{{ fila.slot }}</TableCell>
              <TableCell>
                <span v-if="fila.current === null || fila.current === undefined" class="italic">—</span>
                <span v-else>{{ fila.current }}</span>
              </TableCell>
              <TableCell class="font-mono">{{ fila.desired }}</TableCell>
              <TableCell class="whitespace-nowrap" :class="estadoDe(fila).clase">
                {{ estadoDe(fila).label }}
              </TableCell>
            </TableRow>
            <TableEmpty v-if="filasFiltradas.length === 0" :colspan="4">
              {{ filtro || estadoFiltro ? "Sin resultados con el filtro actual." : "No hay slots en este array." }}
            </TableEmpty>
          </TableBody>
        </Table>
      </div>
      <div class="flex items-center py-2 text-sm text-muted-foreground">
        {{ filasFiltradas.length }} de {{ filas.length }}
        fila{{ filasFiltradas.length === 1 ? "" : "s" }}
      </div>
    </Tabs>

    <!-- ── el vacio: sin prevision todavia ────────────────────────── -->
    <Empty
      v-else
      class="border border-border bg-card p-10"
      data-testid="procesos-vacio"
    >
      <EmptyHeader>
        <EmptyMedia variant="icon">
          <MessageSquareIcon />
        </EmptyMedia>
        <EmptyTitle>Sin prevision generada.</EmptyTitle>
        <EmptyDescription>
          Pulsa <strong class="text-primary-texto">"Generar Previsión"</strong> para ver el diff completo.
        </EmptyDescription>
      </EmptyHeader>
    </Empty>

    <!-- ── el pie: nota y boton de aplicar ───────────────────────────── -->
    <div v-if="hayPrevisionProceso">
      <div
        v-if="procesos.aplicadoEn"
        class="flex items-center gap-1.5 mb-2 text-xs text-success"
        data-testid="procesos-aplicado"
      >
        <CircleCheckIcon class="size-3.5" aria-hidden="true" />
        Aplicado: {{ procesos.aplicadoEn }}
      </div>
      <div class="flex flex-wrap items-center justify-between gap-2">
        <span class="text-xs text-muted-foreground">
          Los "sin cambios" no se tocan. Esta operación modifica el PLC.
        </span>
        <Button
          type="button"
          data-testid="procesos-aplicar"
          :title="motivoAplicar"
          :disabled="!puedeAplicar"
          @click="abrirDialogo"
        >
          <Spinner v-if="procesos.aplicando" data-icon="inline-start" />
          <SquareCheckBigIcon v-else data-icon="inline-start" />
          {{ textoAplicar }}
        </Button>
      </div>
    </div>

    <!-- ── el estado de las transacciones del ultimo sync ─────────── -->
    <div
      v-if="procesos.transacciones.length > 0"
      class="rounded-lg border border-border p-3"
      data-testid="procesos-transacciones"
    >
      <div class="text-xs uppercase tracking-widest text-muted-foreground mb-1">Transacciones</div>
      <ul class="text-xs">
        <li
          v-for="transaccion in procesos.transacciones"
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

    <!-- ── el dialogo de confirmacion ─────────────────────────────── -->
    <DialogoConfirmacion
      :abierto="dialogoAbierto"
      :texto="textoConfirmacion"
      prefijo="procesos"
      @confirmar="confirmar"
      @cancelar="cerrarDialogo"
    />
  </div>
</template>