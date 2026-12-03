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
  return DISP_STATUS[fila.status] || { label: fila.status, clase: "text-ink-muted" };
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
  if (estado === "confirmada") return "text-ok-texto";
  if (estado === "revertida") return "text-peligro-texto";
  return "text-ink-muted";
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
    <section class="bg-surface-raised border border-line rounded p-4 flex justify-between items-center">
      <p v-if="dispositivos.hayPrevision" class="text-xs text-ink-muted" data-testid="dispositivos-resumen">
        {{ dispositivos.resumen.total }} dispositivos analizados —
        <span class="text-accent">{{ dispositivos.resumen.agregados }} a agregar</span> ·
        <span class="text-aviso-texto">{{ dispositivos.resumen.renombrados }} a renombrar</span> ·
        <span class="text-peligro-texto">{{ dispositivos.resumen.eliminados }} a eliminar</span> ·
        <span class="text-ink-muted">{{ dispositivos.resumen.sin_cambios }} sin cambios</span>
      </p>
      <span v-else></span>
      <Button
        type="button"
        data-testid="dispositivos-generar"
        variant="ghost"
        size="sm"
        class="h-[30px] text-xs font-semibold text-accent bg-surface-sunken border border-line rounded-md transition-colors duration-200 gap-1.5 hover:bg-accent-subtle hover:text-accent disabled:pointer-events-auto disabled:cursor-not-allowed"
        :disabled="!puedeGenerar"
        @click="generar"
      >
        {{ textoGenerar }}
      </Button>
    </section>

    <!-- ── el error ─────────────────────────────────────────────────── -->
    <div
      v-if="dispositivos.error"
      class="bg-surface-raised border border-peligro-borde rounded p-3 text-xs text-peligro-texto"
      data-testid="dispositivos-error"
    >
      ✗ {{ dispositivos.error }}
    </div>

    <!-- ── la tarjeta del contenido ─────────────────────────────────── -->
    <section
      class="flex-1 min-h-0 bg-surface-raised border border-line rounded p-4 flex flex-col overflow-hidden"
      data-testid="dispositivos-contenido"
    >
      <!-- las tarjetas de N_MAX -->
      <div
        v-if="dispositivos.hayPrevision && dispositivos.tarjetasNMax.length > 0"
        class="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-2 mb-3"
        data-testid="dispositivos-nmax"
      >
        <div
          v-for="tarjeta in dispositivos.tarjetasNMax"
          :key="tarjeta.name"
          class="bg-surface-raised border border-line rounded p-3"
        >
          <div class="text-[10px] uppercase text-ink-muted">
            {{ dispositivos.etiquetaNMax[tarjeta.name] || tarjeta.name }}
          </div>
          <div class="text-xl font-bold">
            <template v-if="tarjeta.status === 'actualizar'">
              <span class="inline-flex items-baseline gap-1.5">
                <span
                  v-if="tarjeta.actual !== null && tarjeta.actual !== undefined"
                  class="text-accent"
                >
                  {{ tarjeta.actual }}
                </span>
                <span class="text-ink-muted">→</span>
                <span class="text-aviso-texto">{{ tarjeta.nuevo }}</span>
              </span>
            </template>
            <template v-else>
              <span class="text-accent">{{ tarjeta.nuevo }}</span>
            </template>
          </div>
        </div>
      </div>

      <!-- las pestañas por tipo -->
      <div
        v-if="dispositivos.hayPrevision"
        class="flex border-b border-line bg-surface-sunken overflow-x-auto mb-3"
        data-testid="dispositivos-pestanas"
      >
        <button
          v-for="pestana in dispositivos.pestanas"
          :key="pestana.hw_type"
          type="button"
          :data-testid="'dispositivos-tipo-' + pestana.hw_type"
          class="px-4 py-2 text-xs font-medium border-r border-line whitespace-nowrap"
          :class="
            pestana.hw_type === tipoActivo
              ? 'bg-surface-raised text-ink'
              : 'bg-surface-sunken text-ink-muted hover:bg-surface-sunken'
          "
          @click="tipoActivo = pestana.hw_type"
        >
          {{ pestana.label }}
          <span class="ml-1 text-[10px] opacity-70">
            ({{ dispositivos.contadorPorTipo[pestana.hw_type] || 0 }})
          </span>
        </button>
      </div>

      <!-- la tabla del diff -->
      <div
        class="flex-1 min-h-[14rem] overflow-auto bg-surface-raised border border-line rounded mt-2"
      >
        <table v-if="dispositivos.hayPrevision" class="w-full text-xs" data-testid="dispositivos-tabla">
          <thead class="sticky top-0 bg-surface-sunken text-[10px] uppercase">
            <tr>
              <th class="px-3 py-2 text-left text-ink-muted w-14">#</th>
              <th class="px-3 py-2 text-left text-ink-muted">Actual (TIA)</th>
              <th class="px-3 py-2 text-left text-ink-muted">Deseado (Excel)</th>
              <th class="px-3 py-2 text-left text-ink-muted">Estado</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="fila in filas" :key="fila.type + '-' + fila.uid" class="border-b border-line">
              <td class="px-3 py-1.5 font-mono text-xs text-ink-muted">{{ fila.numero }}</td>
              <td
                class="px-3 py-1.5 font-mono text-xs"
                :class="fila.status === 'eliminar' ? 'text-peligro-texto line-through' : 'text-ink'"
              >
                {{ fila.actual || "—" }}
              </td>
              <td
                class="px-3 py-1.5 font-mono text-xs"
                :class="
                  fila.status === 'agregar'
                    ? 'text-accent'
                    : fila.status === 'renombrar'
                      ? 'text-aviso-texto'
                      : 'text-ink-muted'
                "
              >
                {{ fila.nuevo || "—" }}
              </td>
              <td class="px-3 py-1.5 text-xs whitespace-nowrap" :class="estadoDe(fila).clase">
                {{ estadoDe(fila).label }}
              </td>
            </tr>
            <tr v-if="filas.length === 0">
              <td colspan="4" class="px-3 py-6 text-center text-ink-muted italic">
                ⚠️ Sin dispositivos para "{{ tipoActivo }}".
              </td>
            </tr>
          </tbody>
        </table>

        <div
          v-else
          class="flex-1 flex items-center justify-center p-10 text-center text-ink-muted"
          data-testid="dispositivos-vacio"
        >
          <div>
            <div class="text-5xl mb-3 opacity-40" aria-hidden="true">⚡</div>
            <p class="mb-2">Sin prevision generada.</p>
            <p class="text-xs">
              Pulsa <strong class="text-accent">"🔍 Generar Previsión"</strong> para ver el diff
              completo.
            </p>
          </div>
        </div>
      </div>

      <!-- el boton de aplicar -->
      <Button
        type="button"
        data-testid="dispositivos-aplicar"
        variant="default"
        size="lg"
        class="mt-3 w-full h-[46px] px-6 text-sm font-semibold rounded-md border border-line hover:bg-accent-hover transition-colors duration-200 disabled:pointer-events-auto disabled:cursor-not-allowed"
        :disabled="!puedeAplicar"
        @click="abrirDialogo"
      >
        {{ textoAplicar }}
      </Button>

      <!-- el estado de las transacciones del ultimo sync -->
      <div
        v-if="dispositivos.transacciones.length > 0"
        class="mt-3 bg-surface-raised border border-line rounded p-3"
        data-testid="dispositivos-transacciones"
      >
        <div class="text-[10px] uppercase text-ink-muted mb-1">Transacciones</div>
        <ul class="text-xs">
          <li
            v-for="transaccion in dispositivos.transacciones"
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
    </section>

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
