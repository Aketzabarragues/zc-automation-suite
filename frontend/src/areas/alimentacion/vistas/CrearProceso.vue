<script setup>
/**
 * CrearProceso: crear un proceso completo a partir de una plantilla TIA.
 *
 * La plantilla se elige de la carpeta de plantillas (listado plano, sin
 * trabajo). Con la plantilla elegida se genera la prevision (un trabajo:
 * 202 + job_id, el resultado por el stream) y, si esta deja crear, se
 * crea el proceso en TIA Portal tras la confirmacion. La vista no toca
 * TIA ni el backend mas que a traves del store de crear_proceso.
 */
import { computed, nextTick, onMounted, ref } from "vue";
import {
  BoxIcon,
  CircleCheckBigIcon,
  CircleXIcon,
  FolderIcon,
  FolderOpenIcon,
  GitBranchIcon,
  InfoIcon,
  RefreshCwIcon,
  SaveIcon,
  SearchIcon,
  SettingsIcon,
  SquareCheckBigIcon,
  Table2Icon,
  TriangleAlertIcon,
  UndoIcon,
  WandSparklesIcon,
} from "@lucide/vue";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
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
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectGroup, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Spinner } from "@/components/ui/spinner";
import {
  Table,
  TableBody,
  TableCell,
  TableEmpty,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { useCrearProcesoStore } from "../stores/crear_proceso.js";
import { claseDeTransaccion } from "../transacciones.js";
import DialogoConfirmacion from "../../../nucleo/componentes/DialogoConfirmacion.vue";
import { usePlcStore } from "../../../nucleo/stores/plc.js";
import { useTiaStore } from "../../../nucleo/stores/tia.js";

const props = defineProps({
  /** La fila del Excel del proceso a crear (uid, codigo, ...), o `null`. */
  proceso: { type: Object, default: null },
});

const emit = defineEmits(["cerrar"]);

const crear = useCrearProcesoStore();
const plc = usePlcStore();
const tia = useTiaStore();

/** El nombre corto del proceso: `uid_codigo`, como en main. */
const procesoLabel = computed(
  () => (props.proceso ? `${props.proceso.uid}_${props.proceso.codigo}` : ""),
);

/** `true` si hay una prevision para el PLC y el proceso actuales. */
const previsionActual = computed(() =>
  props.proceso ? crear.previsionVale(plc.seleccionado, props.proceso.uid) : false,
);

/** Los N_MAX del proceso que no cubren los minimos de la plantilla elegida. */
const minimosProblemas = computed(() =>
  crear.minimosProblemas(props.proceso),
);

/** `true` si todos los N_MAX del proceso cubren los minimos de la plantilla. */
const minimosCumplidos = computed(() => minimosProblemas.value.length === 0);

/**
 * La columna "PROCESO NUEVO" de la tabla comparativa, para marcarla en rojo
 * si no cumple.
 */
const problemaDe = (clave) => minimosProblemas.value.some((p) => p.clave === clave);

/** Las filas de la tabla DATO / PLANTILLA / PROCESO NUEVO. */
const filasNMax = computed(() => {
  const planta = crear.plantilla;
  const min = (planta && planta.minimos) || {};
  const p = props.proceso;
  return [
    { dato: "PREAL", plantilla: min.N_MAX_PREAL ?? "-", nuevo: p ? p.preal : "-", clave: "N_MAX_PREAL" },
    { dato: "PINT", plantilla: min.N_MAX_PINT ?? "-", nuevo: p ? p.pint : "-", clave: "N_MAX_PINT" },
    { dato: "ALM", plantilla: min.N_MAX_ALM ?? "-", nuevo: p ? p.alarmas : "-", clave: "N_MAX_ALM" },
    { dato: "ALM_HMI", plantilla: min.N_MAX_ALM_HMI ?? "-", nuevo: p ? p.alm_hmi : "-", clave: "N_MAX_ALM_HMI" },
    { dato: "UID", plantilla: planta ? planta.base : "-", nuevo: p ? p.uid : "-", clave: null },
    { dato: "CODIGO", plantilla: planta ? planta.codigo : "-", nuevo: p ? p.codigo : "-", clave: null },
  ];
});

/** Las filas de dependencias: las OK de la prevision mas las que faltan. */
const filasDependencias = computed(() => [
  ...((crear.prevision && crear.prevision.dependencias_ok) || []).map((d) => ({ dep: d, falta: false })),
  ...(crear.dependenciasFaltantes || []).map((d) => ({ dep: d, falta: true })),
]);

/** `true` si se puede generar la prevision. */
const puedeGenerar = computed(
  () =>
    Boolean(crear.plantillaSeleccionada) &&
    Boolean(plc.seleccionado) &&
    tia.conectado &&
    minimosCumplidos.value &&
    !crear.generando &&
    !crear.aplicando,
);

/** `true` si se puede crear el proceso en TIA Portal. */
const puedeCrear = computed(
  () =>
    Boolean(props.proceso) &&
    crear.puedeCrearPara(plc.seleccionado, props.proceso.uid) &&
    tia.conectado &&
    !crear.aplicando,
);

/** El texto del boton de generar. */
const textoGenerar = computed(() =>
  crear.generando ? "Generando previsión…" : "Generar Previsión",
);

/** El texto del boton de aplicar (el Spinner de carga va aparte). */
const textoAplicar = computed(() =>
  crear.aplicando ? "Aplicando…" : "Aplicar Cambios en TIA Portal",
);

/**
 * `true` si la version de TIA conocida es anterior a V21. Version vacia o no
 * interpretable: `false` (no se inventa la advertencia sin dato).
 */
const notaVersionVisible = computed(() => {
  const numero = Number((tia.version_tia ?? "").match(/\d+/)?.[0]);
  return Number.isInteger(numero) && numero < 21;
});

/** `true` mientras el dialogo de confirmacion esta abierto. */
const dialogoAbierto = ref(false);

/**
 * El texto de la confirmacion: el proceso, la plantilla, los bloques y las
 * dependencias de la prevision actual.
 */
const textoConfirmacion = computed(() => {
  const p = props.proceso;
  const planta = crear.plantilla;
  const nBloques = crear.bloquesPrevistos.length;
  const nDeps = (crear.prevision && crear.prevision.dependencias_ok &&
    crear.prevision.dependencias_ok.length) || 0;
  return (
    `¿Crear el proceso ${p ? `${p.uid}_${p.codigo}` : ""} en TIA Portal?\n\n` +
    `Plantilla: ${planta ? planta.carpeta : ""}\n` +
    `Bloques a importar: ${nBloques}\n` +
    `Dependencias validadas: ${nDeps}\n` +
    `Se importan las tablas y los bloques en una sola transacción y se compila.\n` +
    `Esta operación modifica el PLC.`
  );
});

/** El color del estado de un bloque previsto: OK en verde, lo demas en rojo. */
function estadoDeBloque(estado) {
  return estado === "OK" ? "text-success" : "text-destructive-texto";
}

/** Genera la prevision de crear el proceso. */
async function generar() {
  if (!props.proceso) return;
  await crear.generarPrevision(plc.seleccionado, props.proceso.uid);
}

/** Abre el dialogo de confirmacion. */
function abrirDialogo() {
  dialogoAbierto.value = true;
}

/** Cierra el dialogo sin crear nada. */
function cerrarDialogo() {
  dialogoAbierto.value = false;
}

/** Confirma: crea el proceso en TIA Portal. */
async function confirmar() {
  dialogoAbierto.value = false;
  if (!props.proceso) return;
  await crear.aplicar(plc.seleccionado, props.proceso.uid);
}

/** `true` mientras el panel inline de la ruta de plantillas esta abierto. */
const panelRuta = ref(false);

/** El borrador de la ruta de plantillas, tal cual esta escrito en el input. */
const rutaEdicion = ref("");

/** El input del panel: para enfocarlo al abrirlo. */
const inputRuta = ref(null);

/** El boton que abre el panel: para devolverle el foco al cerrar. */
const botonConfigurarRuta = ref(null);

/** Abre el panel de la ruta con la ruta actual como borrador. */
async function abrirPanelRuta() {
  rutaEdicion.value = crear.plantillasPath || "";
  panelRuta.value = true;
  crear.limpiarErrorRuta();
  await nextTick();
  inputRuta.value?.$el?.focus();
}

/** Cierra el panel sin guardar nada. */
function cerrarPanelRuta() {
  panelRuta.value = false;
  crear.limpiarErrorRuta();
  botonConfigurarRuta.value?.$el?.focus();
}

/**
 * Guarda la ruta del panel. Si el guardado falla, el panel sigue abierto y
 * se ve el error en `crear.errorRuta`.
 */
async function guardarRuta() {
  const ok = await crear.guardarRutaPlantillas(rutaEdicion.value);
  if (ok) {
    panelRuta.value = false;
    rutaEdicion.value = "";
    botonConfigurarRuta.value?.$el?.focus();
  }
}

onMounted(() => {
  crear.hidratar();
  crear.cargarPlantillas();
});
</script>

<template>
  <div class="mx-auto flex w-full max-w-6xl flex-col gap-5" data-testid="crear">
    <!-- ── la cabecera ────────────────────────────────────────────── -->
    <Card>
      <CardHeader>
        <CardTitle class="flex items-center gap-2" data-testid="crear-titulo">
          <WandSparklesIcon class="size-4" aria-hidden="true" />
          Crear proceso completo desde plantilla
        </CardTitle>
        <CardDescription>
          Proceso seleccionado:
          <span class="font-mono font-bold text-primary-texto">{{ procesoLabel }}</span>
        </CardDescription>
        <CardAction>
          <Button
            type="button"
            variant="outline"
            size="sm"
            data-testid="crear-cerrar"
            @click="emit('cerrar')"
          >
            Cerrar
          </Button>
        </CardAction>
      </CardHeader>
    </Card>

    <!-- ── la ruta de plantillas ──────────────────────────────────── -->
    <Card>
      <CardHeader>
        <CardTitle class="flex items-center gap-2">
          <FolderOpenIcon class="size-4" aria-hidden="true" />
          Ruta de plantillas
        </CardTitle>
        <CardDescription>Carpeta donde se listan las plantillas TIA.</CardDescription>
      </CardHeader>
      <CardContent class="flex flex-col gap-2">
        <div class="flex flex-wrap items-center gap-2">
          <Button
            type="button"
            variant="outline"
            size="sm"
            ref="botonConfigurarRuta"
            data-testid="crear-configurar-ruta"
            data-test="procesos-crear-configure-path"
            :aria-expanded="panelRuta"
            aria-controls="crear-ruta-panel"
            @click="abrirPanelRuta"
          >
            <SettingsIcon data-icon="inline-start" aria-hidden="true" />
            Configurar ruta de plantillas
          </Button>
          <span v-if="crear.plantillasPath" class="text-xs text-muted-foreground" data-testid="crear-ruta-actual">
            ({{ crear.plantillasPath }})
          </span>
          <span v-else class="text-xs text-warning" data-testid="crear-ruta-sin-configurar">
            (ruta no configurada)
          </span>
        </div>

        <!-- el panel inline de la ruta -->
        <div
          v-if="panelRuta"
          id="crear-ruta-panel"
          class="bg-muted border border-border rounded p-3"
          data-testid="crear-ruta-panel"
          data-test="procesos-crear-path-modal"
        >
          <label class="block text-xs font-semibold text-muted-foreground mb-1" for="crear-ruta-input">
            Ruta base de plantillas
          </label>
          <Input
            id="crear-ruta-input"
            ref="inputRuta"
            v-model="rutaEdicion"
            type="text"
            placeholder="C:/Users/Aketza/plantillas_tia"
            class="font-mono"
            data-testid="crear-ruta-input"
            @keydown.enter.prevent="guardarRuta"
            @keydown.esc="cerrarPanelRuta"
          />
          <div class="flex flex-wrap gap-2 mt-2">
            <Button
              type="button"
              size="sm"
              :disabled="!rutaEdicion.trim() || crear.guardandoRuta"
              data-testid="crear-ruta-guardar"
              data-test="procesos-crear-path-save"
              @click="guardarRuta"
            >
              <SaveIcon data-icon="inline-start" aria-hidden="true" />
              Guardar
            </Button>
            <Button
              type="button"
              variant="outline"
              size="sm"
              data-testid="crear-ruta-cancelar"
              @click="cerrarPanelRuta"
            >
              <UndoIcon data-icon="inline-start" aria-hidden="true" />
              Cancelar
            </Button>
            <Button
              type="button"
              variant="outline"
              size="sm"
              class="ml-auto"
              :disabled="crear.cargandoPlantillas || crear.guardandoRuta"
              data-testid="crear-recargar-plantillas"
              @click="crear.cargarPlantillas()"
            >
              <RefreshCwIcon data-icon="inline-start" aria-hidden="true" />
              {{ crear.cargandoPlantillas ? "Recargando…" : "Recargar plantillas" }}
            </Button>
          </div>
          <p v-if="crear.errorRuta" class="mt-2 text-xs text-destructive-texto flex items-center gap-1.5" data-testid="crear-ruta-error">
            <CircleXIcon class="size-3.5" aria-hidden="true" />
            {{ crear.errorRuta }}
          </p>
        </div>
      </CardContent>
    </Card>

    <!-- el aviso del listado (carpeta inexistente o caida) -->
    <Alert
      v-if="crear.aviso && crear.plantillasPath"
      class="bg-warning/10 border-warning text-warning"
      data-testid="crear-aviso"
    >
      <TriangleAlertIcon aria-hidden="true" />
      <AlertTitle>Listado de plantillas</AlertTitle>
      <AlertDescription>{{ crear.aviso }}</AlertDescription>
    </Alert>

    <!-- ── la plantilla y el boton de generar ─────────────────────── -->
    <Card>
      <CardHeader>
        <CardTitle class="flex items-center gap-2">
          <FolderIcon class="size-4" aria-hidden="true" />
          Plantilla
        </CardTitle>
        <CardDescription>La plantilla TIA de la que se copian bloques y tablas.</CardDescription>
      </CardHeader>
      <CardContent class="flex flex-col gap-2">
        <div data-testid="crear-plantilla">
          <Select
            :model-value="crear.plantillaSeleccionada"
            :disabled="!crear.plantillas.length || crear.cargandoPlantillas"
            @update:model-value="crear.seleccionarPlantilla"
          >
            <SelectTrigger data-testid="crear-plantilla-select" class="w-full justify-start font-mono font-bold">
              <SelectValue
                data-testid="crear-plantilla-placeholder"
                :placeholder="
                  crear.cargandoPlantillas
                    ? 'Cargando…'
                    : crear.plantillas.length
                      ? 'Selecciona…'
                      : 'Sin plantillas'
                "
              />
            </SelectTrigger>
            <SelectContent>
              <SelectGroup>
                <SelectItem
                  v-for="p in crear.plantillas"
                  :key="p.carpeta"
                  :value="p.carpeta"
                  data-testid="crear-plantilla-opcion"
                >
                  {{ p.carpeta }} — {{ p.codigo }} {{ p.nombre }}
                </SelectItem>
              </SelectGroup>
            </SelectContent>
          </Select>
          <p
            v-if="crear.plantilla && crear.plantilla.descripcion"
            class="mt-1 text-xs text-muted-foreground italic"
            data-testid="crear-plantilla-descripcion"
          >
            {{ crear.plantilla.descripcion }}
          </p>
        </div>
      </CardContent>
      <CardFooter class="justify-between">
        <span class="text-xs text-muted-foreground">
          Con la plantilla elegida se genera la prevision (un trabajo contra TIA).
        </span>
        <Button
          type="button"
          variant="outline"
          size="sm"
          :disabled="!puedeGenerar"
          data-testid="crear-generar"
          @click="generar"
        >
          <Spinner v-if="crear.generando" data-icon="inline-start" />
          <SearchIcon v-else data-icon="inline-start" aria-hidden="true" />
          {{ textoGenerar }}
        </Button>
      </CardFooter>
    </Card>

    <!-- ── la tabla comparativa DATO / PLANTILLA / PROCESO NUEVO ───── -->
    <Card>
      <CardHeader>
        <CardTitle class="flex items-center gap-2">
          <Table2Icon class="size-4" aria-hidden="true" />
          Comparativa N_MAX
        </CardTitle>
        <CardDescription>Minimos de la plantilla frente al proceso nuevo.</CardDescription>
      </CardHeader>
      <CardContent>
        <div class="min-h-56 overflow-auto rounded-lg border border-border" data-testid="crear-tabla-nmax">
          <Table>
            <TableHeader class="sticky top-0 bg-muted">
              <TableRow>
                <TableHead class="text-muted-foreground">DATO</TableHead>
                <TableHead class="text-muted-foreground">PLANTILLA</TableHead>
                <TableHead class="text-muted-foreground">PROCESO NUEVO</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              <TableRow
                v-for="fila in filasNMax"
                :key="fila.dato"
                :class="fila.clave && problemaDe(fila.clave) ? 'bg-destructive/10' : ''"
              >
                <TableCell class="align-top font-semibold">{{ fila.dato }}</TableCell>
                <TableCell class="align-top font-mono">{{ fila.plantilla }}</TableCell>
                <TableCell
                  class="align-top font-mono"
                  :class="fila.clave && problemaDe(fila.clave) ? 'text-destructive-texto font-bold' : ''"
                >
                  {{ fila.nuevo }}
                </TableCell>
              </TableRow>
            </TableBody>
          </Table>
        </div>
        <div class="flex items-center py-2 text-sm text-muted-foreground">
          {{ filasNMax.length }} fila{{ filasNMax.length === 1 ? "" : "s" }}
        </div>
      </CardContent>
    </Card>

    <!-- el aviso de minimos incumplidos -->
    <Alert v-if="!minimosCumplidos" variant="destructive" data-testid="crear-minimos-aviso">
      <TriangleAlertIcon aria-hidden="true" />
      <AlertTitle>Los N_MAX del operario no cubren los minimos de la plantilla</AlertTitle>
      <AlertDescription>
        <p v-for="p in minimosProblemas" :key="p.clave">
          {{ p.clave.replace("N_MAX_", "") }}: el proceso tiene {{ p.usuario }} y la plantilla exige {{ p.plantilla }}.
        </p>
        <p>Sube el N_MAX o elige otra plantilla.</p>
      </AlertDescription>
    </Alert>

    <!-- ── el error del store ──────────────────────────────────────── -->
    <Alert v-if="crear.error" variant="destructive" data-testid="crear-error">
      <CircleXIcon aria-hidden="true" />
      <AlertTitle>No se puede continuar</AlertTitle>
      <AlertDescription>{{ crear.error }}</AlertDescription>
    </Alert>

    <!-- ── la prevision, solo si vale para el PLC/proceso/plantilla ──── -->
    <div v-if="previsionActual" class="flex flex-col gap-3" data-testid="crear-preview">
      <!-- el aviso de bloques ausentes y warnings -->
      <Alert
        v-if="
          (crear.prevision && crear.prevision.missing_blocks && crear.prevision.missing_blocks.length) ||
          (crear.prevision && crear.prevision.warnings && crear.prevision.warnings.length)
        "
        class="bg-warning/10 border-warning text-warning"
        data-testid="crear-preview-aviso"
      >
        <TriangleAlertIcon aria-hidden="true" />
        <AlertTitle>Avisos de la prevision</AlertTitle>
        <AlertDescription>
          <p v-for="linea in [
            ...(crear.prevision ? crear.prevision.missing_blocks || [] : []),
            ...(crear.prevision ? crear.prevision.warnings || [] : []),
          ]" :key="linea">
            {{ linea }}
          </p>
        </AlertDescription>
      </Alert>

      <!-- el banner de colisiones -->
      <Alert v-if="crear.colisiones.length" variant="destructive" data-testid="crear-colisiones">
        <CircleXIcon aria-hidden="true" />
        <AlertTitle>
          {{ crear.colisiones.length }} colision(es) detectada(s) con bloques ya existentes en el PLC.
        </AlertTitle>
        <AlertDescription>
          <ul class="list-disc list-inside font-mono mb-1">
            <li v-for="c in crear.colisiones" :key="c">
              {{ c }}
              <span v-if="crear.prevision && crear.prevision.colisiones_con && crear.prevision.colisiones_con[c]">
                ({{ crear.prevision.colisiones_con[c] }})
              </span>
            </li>
          </ul>
          <p>Cambia el proceso o plantilla para evitar pisar bloques existentes.</p>
        </AlertDescription>
      </Alert>

      <!-- la tabla de bloques previstos -->
      <Card data-testid="crear-bloques">
        <CardHeader>
          <CardTitle class="flex items-center gap-2">
            <BoxIcon class="size-4" aria-hidden="true" />
            Bloques a generar ({{ crear.bloquesPrevistos.length }})
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div class="min-h-56 overflow-auto rounded-lg border border-border">
            <Table>
              <TableHeader class="sticky top-0 bg-muted">
                <TableRow>
                  <TableHead class="text-muted-foreground">BLOQUE ORIGINAL</TableHead>
                  <TableHead class="text-muted-foreground">BLOQUE NUEVO</TableHead>
                  <TableHead class="text-muted-foreground">ESTADO</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                <TableRow
                  v-for="fila in crear.bloquesPrevistos"
                  :key="fila.nombre_original + '|' + fila.nombre_nuevo"
                >
                  <TableCell class="align-top font-mono whitespace-nowrap">
                    {{ fila.nombre_original }}
                  </TableCell>
                  <TableCell class="align-top font-mono whitespace-nowrap">
                    {{ fila.nombre_nuevo }}
                  </TableCell>
                  <TableCell
                    class="align-top font-mono font-bold whitespace-nowrap"
                    :class="estadoDeBloque(fila.estado)"
                  >
                    {{ fila.estado }}
                  </TableCell>
                </TableRow>
                <TableEmpty v-if="crear.bloquesPrevistos.length === 0" :colspan="3">
                  (no hay bloques previstos)
                </TableEmpty>
              </TableBody>
            </Table>
          </div>
          <div class="flex items-center py-2 text-sm text-muted-foreground">
            {{ crear.bloquesPrevistos.length }}
            fila{{ crear.bloquesPrevistos.length === 1 ? "" : "s" }}
          </div>
        </CardContent>
      </Card>

      <!-- la tabla de dependencias -->
      <Card data-testid="crear-dependencias">
        <CardHeader>
          <CardTitle class="flex items-center gap-2">
            <GitBranchIcon class="size-4" aria-hidden="true" />
            Dependencias ({{
              ((crear.prevision && crear.prevision.dependencias_ok &&
                crear.prevision.dependencias_ok.length) || 0) +
                crear.dependenciasFaltantes.length
            }})
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div class="min-h-56 overflow-auto rounded-lg border border-border">
            <Table>
              <TableHeader class="sticky top-0 bg-muted">
                <TableRow>
                  <TableHead class="text-muted-foreground">DEPENDENCIA PLC</TableHead>
                  <TableHead class="text-muted-foreground">ESTADO</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                <TableRow v-for="dep in filasDependencias" :key="dep.dep">
                  <TableCell class="align-top font-mono whitespace-nowrap">{{ dep.dep }}</TableCell>
                  <TableCell
                    class="align-top font-mono font-bold whitespace-nowrap"
                    :class="dep.falta ? 'text-destructive-texto' : 'text-success'"
                  >
                    {{ dep.falta ? "FALTA" : "OK" }}
                  </TableCell>
                </TableRow>
                <TableEmpty
                  v-if="!crear.prevision || ((crear.prevision.dependencias_ok || []).length + (crear.dependenciasFaltantes || []).length === 0)"
                  :colspan="2"
                >
                  (la plantilla no declara dependencias externas)
                </TableEmpty>
              </TableBody>
            </Table>
          </div>
          <div class="flex items-center py-2 text-sm text-muted-foreground">
            {{ filasDependencias.length }}
            fila{{ filasDependencias.length === 1 ? "" : "s" }}
          </div>
        </CardContent>
      </Card>
    </div>

    <!-- la prevision no vale para el PLC/proceso/plantilla actuales -->
    <Alert v-if="crear.hayPrevision && !previsionActual" data-testid="crear-preview-invalida">
      <InfoIcon aria-hidden="true" />
      <AlertTitle>Prevision no vigente</AlertTitle>
      <AlertDescription>La previsión es de otro proceso, PLC o plantilla: genera una nueva.</AlertDescription>
    </Alert>

    <!-- ── el boton de crear en TIA Portal ─────────────────────────── -->
    <Card>
      <CardContent class="flex flex-wrap items-center justify-between gap-3">
        <span class="text-xs text-muted-foreground">
          Se importan las tablas y los bloques en una sola transaccion y se compila. Esta operacion modifica el PLC.
        </span>
        <Button
          type="button"
          :disabled="!puedeCrear"
          data-testid="crear-aplicar"
          @click="abrirDialogo"
        >
          <Spinner v-if="crear.aplicando" data-icon="inline-start" />
          <SquareCheckBigIcon v-else data-icon="inline-start" aria-hidden="true" />
          {{ textoAplicar }}
        </Button>
      </CardContent>
    </Card>

    <!-- ── el resultado del aplicar ────────────────────────────────── -->
    <Card v-if="crear.resultadoAplicar" data-testid="crear-resultado">
      <CardContent class="text-success text-xs">
        <p class="text-sm font-semibold flex items-center gap-2">
          <CircleCheckBigIcon class="size-4" aria-hidden="true" />
          Proceso {{ crear.resultadoAplicar.process_label }} creado correctamente.
        </p>
        <p class="mt-1">
          {{ (crear.resultadoAplicar.archivos_generados || []).length }} archivos generados
        </p>

        <!-- el estado de cada transaccion -->
        <div
          v-if="crear.transacciones.length > 0"
          class="mt-3 rounded-lg border border-border p-3"
          data-testid="crear-transacciones"
        >
          <div class="text-xs uppercase tracking-widest text-muted-foreground mb-1">Transacciones</div>
          <ul class="text-xs">
            <li
              v-for="transaccion in crear.transacciones"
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

        <!-- el resultado de la compilacion, solo si fallo -->
        <p
          v-if="crear.resultadoAplicar.compilacion && !crear.resultadoAplicar.compilacion.ok"
          class="mt-2 text-warning flex items-center gap-1.5"
          data-testid="crear-compilacion"
        >
          <TriangleAlertIcon class="size-3.5" aria-hidden="true" />
          Compilación: {{ crear.resultadoAplicar.compilacion.error || "con errores" }}
        </p>

        <!-- el escaneo no se pudo refrescar -->
        <p
          v-if="crear.resultadoAplicar.escaneo_actualizado === false"
          class="mt-2 text-warning flex items-center gap-1.5"
          data-testid="crear-escaneo-aviso"
        >
          <TriangleAlertIcon class="size-3.5" aria-hidden="true" />
          No se pudo refrescar el escaneo: vuelve a escanear el PLC.
        </p>
      </CardContent>
    </Card>

    <!-- ── la nota de version, solo en TIA anterior a V21 ──────────── -->
    <p v-if="notaVersionVisible" class="text-xs text-muted-foreground flex items-center gap-1.5" data-testid="crear-nota-version">
      <InfoIcon class="size-3.5" aria-hidden="true" />
      Crear un proceso necesita TIA Portal V21 o superior.
    </p>

    <!-- ── el dialogo de confirmacion ──────────────────────────────── -->
    <DialogoConfirmacion
      :abierto="dialogoAbierto"
      :texto="textoConfirmacion"
      prefijo="crear-proceso"
      @confirmar="confirmar"
      @cancelar="cerrarDialogo"
    />
  </div>
</template>
