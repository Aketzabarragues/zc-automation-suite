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
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useCrearProcesoStore } from "../stores/crear_proceso.js";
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
  crear.generando ? "Generando previsión…" : "🔍 Generar Previsión",
);

/** El texto del boton de aplicar. */
const textoAplicar = computed(() =>
  crear.aplicando ? "⏳ Aplicando…" : "✅ Aplicar Cambios en TIA Portal",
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
    `Se importan las tablas y los bloques en una sola transaccion y se compila.\n` +
    `Esta operacion modifica el PLC.`
  );
});

/** El color del estado de un bloque previsto: OK en verde, lo demas en rojo. */
function estadoDeBloque(estado) {
  return estado === "OK" ? "text-ok-texto" : "text-peligro-texto";
}

/** La clase del estado de una transaccion (igual que en Procesos). */
function claseDeTransaccion(estado) {
  if (estado === "confirmada") return "text-ok-texto";
  if (estado === "revertida") return "text-peligro-texto";
  return "text-ink-muted";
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
  crear.errorRuta = null;
  await nextTick();
  inputRuta.value?.focus();
}

/** Cierra el panel sin guardar nada. */
function cerrarPanelRuta() {
  panelRuta.value = false;
  crear.errorRuta = null;
  botonConfigurarRuta.value?.focus();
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
    botonConfigurarRuta.value?.focus();
  }
}

onMounted(() => {
  crear.hidratar();
  crear.cargarPlantillas();
});
</script>

<template>
  <section class="flex-none flex flex-col gap-4" data-testid="crear">
    <!-- ── la cabecera ────────────────────────────────────────────── -->
    <header class="flex justify-between items-start">
      <div>
        <h2 class="text-lg font-bold text-ink">Crear proceso completo desde plantilla</h2>
        <p class="text-xs text-ink-muted mt-0.5">
          Proceso seleccionado:
          <span class="font-mono font-bold text-accent">{{ procesoLabel }}</span>
        </p>
      </div>
      <Button
        type="button"
        variant="outline"
        size="xs"
        class="h-[26px] px-3 rounded text-xs text-ink bg-surface border border-line shadow-none hover:bg-surface-sunken"
        data-testid="crear-cerrar"
        @click="emit('cerrar')"
      >
        Cerrar
      </Button>
    </header>

    <!-- ── la ruta de plantillas: boton + ruta actual ──────────────── -->
    <div class="flex items-center gap-2 flex-wrap">
      <Button
        type="button"
        ref="botonConfigurarRuta"
        variant="outline"
        size="xs"
        class="h-[26px] px-3 rounded text-xs text-ink bg-surface border border-line shadow-none hover:bg-surface-sunken"
        data-testid="crear-configurar-ruta"
        data-test="procesos-crear-configure-path"
        :aria-expanded="panelRuta"
        aria-controls="crear-ruta-panel"
        @click="abrirPanelRuta"
      >
        Configurar ruta de plantillas
      </Button>
      <span v-if="crear.plantillasPath" class="text-xs text-ink-muted" data-testid="crear-ruta-actual">
        ({{ crear.plantillasPath }})
      </span>
      <span v-else class="text-xs text-aviso-texto" data-testid="crear-ruta-sin-configurar">
        (ruta no configurada)
      </span>
    </div>

    <!-- ── el panel inline de la ruta ──────────────────────────────── -->
    <div
      v-if="panelRuta"
      id="crear-ruta-panel"
      class="bg-surface-sunken border border-line rounded p-3"
      data-testid="crear-ruta-panel"
      data-test="procesos-crear-path-modal"
    >
      <Label for="crear-ruta-input" class="block text-xs font-semibold text-ink-muted mb-1 leading-normal">
        Ruta base de plantillas
      </Label>
      <Input
        id="crear-ruta-input"
        ref="inputRuta"
        v-model="rutaEdicion"
        type="text"
        placeholder="C:/Users/Aketza/plantillas_tia"
        class="h-auto bg-surface-raised border border-line rounded px-2 py-1 text-xs font-mono focus:border-accent focus:outline-none focus-visible:ring-0"
        data-testid="crear-ruta-input"
        @keydown.enter.prevent="guardarRuta"
        @keydown.esc="cerrarPanelRuta"
      />
      <div class="flex gap-2 mt-2">
        <Button
          type="button"
          variant="default"
          size="xs"
          class="h-[26px] px-3 rounded text-xs hover:bg-accent-hover"
          :disabled="!rutaEdicion.trim() || crear.guardandoRuta"
          data-testid="crear-ruta-guardar"
          data-test="procesos-crear-path-save"
          @click="guardarRuta"
        >
          Guardar
        </Button>
        <Button
          type="button"
          variant="outline"
          size="xs"
          class="h-[26px] px-3 rounded text-xs text-ink bg-surface border border-line shadow-none hover:bg-surface-sunken"
          data-testid="crear-ruta-cancelar"
          @click="cerrarPanelRuta"
        >
          Cancelar
        </Button>
        <Button
          type="button"
          variant="outline"
          size="xs"
          class="ml-auto h-[26px] px-3 rounded text-xs text-ink bg-surface border border-line shadow-none hover:bg-surface-sunken"
          :disabled="crear.cargandoPlantillas || crear.guardandoRuta"
          data-testid="crear-recargar-plantillas"
          @click="crear.cargarPlantillas()"
        >
          {{ crear.cargandoPlantillas ? "Recargando…" : "Recargar plantillas" }}
        </Button>
      </div>
      <p v-if="crear.errorRuta" class="mt-2 text-xs text-peligro-texto" data-testid="crear-ruta-error">
        {{ crear.errorRuta }}
      </p>
    </div>

    <!-- el aviso del listado (carpeta inexistente o caida) -->
    <div
      v-if="crear.aviso && crear.plantillasPath"
      class="bg-surface-raised border border-aviso-borde rounded p-3 text-xs text-aviso-texto"
      data-testid="crear-aviso"
    >
      ⚠️ {{ crear.aviso }}
    </div>

    <!-- ── el selector de plantilla ────────────────────────────────── -->
    <div data-testid="crear-plantilla">
      <Label class="block text-xs font-semibold text-ink-muted uppercase mb-2 leading-normal">Plantilla</Label>
      <select
        class="w-full bg-surface-raised border border-line text-accent font-bold text-sm rounded px-3 py-1.5 font-mono disabled:opacity-50 cursor-pointer"
        :disabled="!crear.plantillas.length || crear.cargandoPlantillas"
        :value="crear.plantillaSeleccionada"
        data-testid="crear-plantilla-select"
        @change="crear.seleccionarPlantilla($event.target.value)"
      >
        <option value="" disabled data-testid="crear-plantilla-placeholder">
          {{
            crear.cargandoPlantillas
              ? "Cargando…"
              : crear.plantillas.length
                ? "Selecciona…"
                : "Sin plantillas"
          }}
        </option>
        <option
          v-for="p in crear.plantillas"
          :key="p.carpeta"
          :value="p.carpeta"
          data-testid="crear-plantilla-opcion"
        >
          {{ p.carpeta }} — {{ p.codigo }} {{ p.nombre }}
        </option>
      </select>
      <p
        v-if="crear.plantilla && crear.plantilla.descripcion"
        class="mt-1 text-xs text-ink-muted italic"
        data-testid="crear-plantilla-descripcion"
      >
        {{ crear.plantilla.descripcion }}
      </p>
    </div>

    <!-- ── la tabla comparativa DATO / PLANTILLA / PROCESO NUEVO ───── -->
    <div
      class="flex-1 min-h-[14rem] overflow-auto bg-surface-raised border border-line rounded"
      data-testid="crear-tabla-nmax"
    >
      <table class="w-full text-xs">
        <thead class="sticky top-0 bg-surface-sunken text-[10px] uppercase">
          <tr>
            <th class="px-3 py-2 text-left text-ink-muted">DATO</th>
            <th class="px-3 py-2 text-left text-ink-muted">PLANTILLA</th>
            <th class="px-3 py-2 text-left text-ink-muted">PROCESO NUEVO</th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="fila in filasNMax"
            :key="fila.dato"
            class="border-b border-line"
            :class="fila.clave && problemaDe(fila.clave) ? 'bg-peligro-fondo' : ''"
          >
            <td class="px-3 py-1.5 align-top text-ink font-semibold">{{ fila.dato }}</td>
            <td class="px-3 py-1.5 align-top text-ink font-mono">{{ fila.plantilla }}</td>
            <td
              class="px-3 py-1.5 align-top text-ink font-mono"
              :class="fila.clave && problemaDe(fila.clave) ? 'text-peligro-texto font-bold' : ''"
            >
              {{ fila.nuevo }}
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- el aviso de minimos incumplidos -->
    <div
      v-if="!minimosCumplidos"
      class="bg-surface-raised border border-peligro-borde rounded p-3 text-xs text-peligro-texto"
      data-testid="crear-minimos-aviso"
    >
      ⚠️ Los N_MAX del operario no cubren los minimos de la plantilla
    </div>

    <!-- ── el boton de generar la prevision ────────────────────────── -->
    <Button
      type="button"
      variant="ghost"
      size="sm"
      class="h-[30px] text-xs font-semibold text-accent bg-surface-sunken border border-line rounded-md transition-colors duration-200 gap-1.5 hover:bg-accent-subtle hover:text-accent disabled:pointer-events-auto disabled:cursor-not-allowed"
      :disabled="!puedeGenerar"
      data-testid="crear-generar"
      @click="generar"
    >
      {{ textoGenerar }}
    </Button>

    <!-- ── el error del store ──────────────────────────────────────── -->
    <div
      v-if="crear.error"
      class="bg-surface-raised border border-peligro-borde rounded p-3 text-xs text-peligro-texto"
      data-testid="crear-error"
    >
      ✗ {{ crear.error }}
    </div>

    <!-- ── la prevision, solo si vale para el PLC/proceso/plantilla ──── -->
    <div v-if="previsionActual" class="flex flex-col gap-3" data-testid="crear-preview">
      <!-- el aviso de bloques ausentes y warnings -->
      <div
        v-if="
          (crear.prevision && crear.prevision.missing_blocks && crear.prevision.missing_blocks.length) ||
          (crear.prevision && crear.prevision.warnings && crear.prevision.warnings.length)
        "
        class="bg-surface-raised border border-aviso-borde rounded p-3 text-xs text-aviso-texto"
        data-testid="crear-preview-aviso"
      >
        <p v-for="linea in [
          ...(crear.prevision ? crear.prevision.missing_blocks || [] : []),
          ...(crear.prevision ? crear.prevision.warnings || [] : []),
        ]" :key="linea">
          ⚠️ {{ linea }}
        </p>
      </div>

      <!-- el banner de colisiones -->
      <div
        v-if="crear.colisiones.length"
        class="bg-surface-raised border border-peligro-borde rounded p-3 text-xs text-peligro-texto"
        data-testid="crear-colisiones"
      >
        <p class="font-semibold mb-1">
          ⚠️ {{ crear.colisiones.length }} colision(es) detectada(s) con bloques ya existentes en el PLC.
        </p>
        <ul class="list-disc list-inside font-mono mb-1">
          <li v-for="c in crear.colisiones" :key="c">
            {{ c }}
            <span v-if="crear.prevision && crear.prevision.colisiones_con && crear.prevision.colisiones_con[c]">
              ({{ crear.prevision.colisiones_con[c] }})
            </span>
          </li>
        </ul>
        <p class="text-peligro-texto">
          Cambia el proceso o plantilla para evitar pisar bloques existentes.
        </p>
      </div>

      <!-- la tabla de bloques previstos -->
      <div data-testid="crear-bloques">
        <h3 class="text-sm font-semibold text-ink mb-2">
          Bloques a generar ({{ crear.bloquesPrevistos.length }})
        </h3>
        <div class="flex-1 min-h-[14rem] overflow-auto bg-surface-raised border border-line rounded">
          <table class="w-full text-xs">
            <thead class="sticky top-0 bg-surface-sunken text-[10px] uppercase">
              <tr>
                <th class="px-3 py-2 text-left text-ink-muted">BLOQUE ORIGINAL</th>
                <th class="px-3 py-2 text-left text-ink-muted">BLOQUE NUEVO</th>
                <th class="px-3 py-2 text-left text-ink-muted">ESTADO</th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="fila in crear.bloquesPrevistos"
                :key="fila.nombre_original + '|' + fila.nombre_nuevo"
                class="border-b border-line"
              >
                <td class="px-3 py-1.5 align-top font-mono text-ink whitespace-nowrap">
                  {{ fila.nombre_original }}
                </td>
                <td class="px-3 py-1.5 align-top font-mono text-ink whitespace-nowrap">
                  {{ fila.nombre_nuevo }}
                </td>
                <td
                  class="px-3 py-1.5 align-top font-mono font-bold whitespace-nowrap"
                  :class="estadoDeBloque(fila.estado)"
                >
                  {{ fila.estado }}
                </td>
              </tr>
              <tr v-if="crear.bloquesPrevistos.length === 0">
                <td colspan="3" class="px-3 py-6 text-center text-ink-muted italic">
                  (no hay bloques previstos)
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- la tabla de dependencias -->
      <div data-testid="crear-dependencias">
        <h3 class="text-sm font-semibold text-ink mb-2">
          Dependencias ({{
            ((crear.prevision && crear.prevision.dependencias_ok &&
              crear.prevision.dependencias_ok.length) || 0) +
              crear.dependenciasFaltantes.length
          }})
        </h3>
        <div class="flex-1 min-h-[14rem] overflow-auto bg-surface-raised border border-line rounded">
          <table class="w-full text-xs">
            <thead class="sticky top-0 bg-surface-sunken text-[10px] uppercase">
              <tr>
                <th class="px-3 py-2 text-left text-ink-muted">DEPENDENCIA PLC</th>
                <th class="px-3 py-2 text-left text-ink-muted">ESTADO</th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="dep in [
                  ...(crear.prevision ? crear.prevision.dependencias_ok || [] : []).map((d) => ({ dep: d, falta: false })),
                  ...(crear.dependenciasFaltantes || []).map((d) => ({ dep: d, falta: true })),
                ]"
                :key="dep.dep"
                class="border-b border-line"
              >
                <td class="px-3 py-1.5 align-top font-mono text-ink whitespace-nowrap">{{ dep.dep }}</td>
                <td
                  class="px-3 py-1.5 align-top font-mono font-bold whitespace-nowrap"
                  :class="dep.falta ? 'text-peligro-texto' : 'text-ok-texto'"
                >
                  {{ dep.falta ? "FALTA" : "OK" }}
                </td>
              </tr>
              <tr v-if="!crear.prevision || ((crear.prevision.dependencias_ok || []).length + (crear.dependenciasFaltantes || []).length === 0)">
                <td colspan="2" class="px-3 py-4 text-center text-ink-muted italic">
                  (la plantilla no declara dependencias externas)
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- la prevision no vale para el PLC/proceso/plantilla actuales -->
    <div
      v-if="crear.hayPrevision && !previsionActual"
      class="bg-surface-raised border border-line rounded p-3 text-xs text-ink-muted"
      data-testid="crear-preview-invalida"
    >
      La previsión es de otro proceso, PLC o plantilla: genera una nueva.
    </div>

    <!-- ── el boton de crear en TIA Portal ─────────────────────────── -->
    <Button
      type="button"
      variant="default"
      size="lg"
      class="w-full h-[46px] px-6 text-sm font-semibold rounded-md border border-line hover:bg-accent-hover transition-colors duration-200 disabled:pointer-events-auto disabled:cursor-not-allowed"
      :disabled="!puedeCrear"
      data-testid="crear-aplicar"
      @click="abrirDialogo"
    >
      {{ textoAplicar }}
    </Button>

    <!-- ── el resultado del aplicar ────────────────────────────────── -->
    <div
      v-if="crear.resultadoAplicar"
      class="bg-surface-raised border border-ok-borde rounded p-3 text-xs text-ok-texto"
      data-testid="crear-resultado"
    >
      <p class="text-sm font-semibold flex items-center gap-2">
        <span>✅</span>
        <span>Proceso {{ crear.resultadoAplicar.process_label }} creado correctamente.</span>
      </p>
      <p class="mt-1">
        {{ (crear.resultadoAplicar.archivos_generados || []).length }} archivos generados
      </p>

      <!-- el estado de cada transaccion -->
      <div
        v-if="crear.transacciones.length > 0"
        class="mt-3 bg-surface-raised border border-line rounded p-3"
        data-testid="crear-transacciones"
      >
        <div class="text-[10px] uppercase text-ink-muted mb-1">Transacciones</div>
        <ul class="text-xs">
          <li
            v-for="transaccion in crear.transacciones"
            :key="transaccion.nombre"
            class="flex flex-wrap items-baseline gap-x-2"
          >
            <span class="text-ink">{{ transaccion.nombre }}: </span>
            <span :class="claseDeTransaccion(transaccion.estado)">{{ transaccion.estado }}</span>
            <span v-if="transaccion.detalle" class="text-[10px] text-ink-muted">
              {{ transaccion.detalle }}
            </span>
          </li>
        </ul>
      </div>

      <!-- el resultado de la compilacion, solo si fallo -->
      <p
        v-if="crear.resultadoAplicar.compilacion && !crear.resultadoAplicar.compilacion.ok"
        class="mt-2 text-aviso-texto"
        data-testid="crear-compilacion"
      >
        ⚠️ Compilación: {{ crear.resultadoAplicar.compilacion.error || "con errores" }}
      </p>

      <!-- el escaneo no se pudo refrescar -->
      <p
        v-if="crear.resultadoAplicar.escaneo_actualizado === false"
        class="mt-2 text-aviso-texto"
        data-testid="crear-escaneo-aviso"
      >
        ⚠️ No se pudo refrescar el escaneo: vuelve a escanear el PLC.
      </p>
    </div>

    <!-- ── la nota de version, solo en TIA anterior a V21 ──────────── -->
    <p v-if="notaVersionVisible" class="text-[10px] text-ink-muted" data-testid="crear-nota-version">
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
  </section>
</template>
