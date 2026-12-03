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
  return ENT_STATUS[fila.status] || { label: fila.status, clase: "text-ink-muted" };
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
  if (estado === "confirmada") return "text-ok-texto";
  if (estado === "revertida") return "text-peligro-texto";
  return "text-ink-muted";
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
    <section class="bg-surface-raised border border-line rounded p-4 flex justify-between items-center">
      <p v-if="entidades.hayPrevision" class="text-xs text-ink-muted" data-testid="entidades-resumen">
        {{ entidades.resumen.total }} entidades analizadas —
        <span class="text-accent">{{ entidades.resumen.agregados }} a agregar</span> ·
        <span class="text-aviso-texto">{{ entidades.resumen.renombrados }} a renombrar</span> ·
        <span class="text-peligro-texto">{{ entidades.resumen.eliminados }} a eliminar</span> ·
        <span class="text-ink-muted">{{ entidades.resumen.sin_cambios }} sin cambios</span>
      </p>
      <span v-else></span>
      <Button
        type="button"
        data-testid="entidades-generar"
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
      v-if="entidades.error"
      class="bg-surface-raised border border-peligro-borde rounded p-3 text-xs text-peligro-texto"
      data-testid="entidades-error"
    >
      ✗ {{ entidades.error }}
    </div>

    <!-- ── la tarjeta del contenido ─────────────────────────────────── -->
    <section
      class="flex-1 min-h-0 bg-surface-raised border border-line rounded p-4 flex flex-col overflow-hidden"
      data-testid="entidades-contenido"
    >
      <!-- la tarjeta de N_MAX -->
      <div
        v-if="entidades.hayPrevision && entidades.tarjetasNMax.length > 0"
        class="grid grid-cols-1 md:grid-cols-2 gap-2 mb-3"
        data-testid="entidades-nmax"
      >
        <div
          v-for="tarjeta in entidades.tarjetasNMax"
          :key="tarjeta.name"
          class="bg-surface-raised border border-line rounded p-3"
        >
          <div class="text-[10px] uppercase text-ink-muted">
            {{ entidades.etiquetaNMax[tarjeta.name] || tarjeta.name }}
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

      <!-- la tabla del diff -->
      <div
        class="flex-1 min-h-[14rem] overflow-auto bg-surface-raised border border-line rounded mt-2"
      >
        <table v-if="entidades.hayPrevision" class="w-full text-xs" data-testid="entidades-tabla">
          <thead class="sticky top-0 bg-surface-sunken text-[10px] uppercase">
            <tr>
              <th class="px-3 py-2 text-left text-ink-muted w-14">#</th>
              <th class="px-3 py-2 text-left text-ink-muted">Tag Actual (TIA)</th>
              <th class="px-3 py-2 text-left text-ink-muted">Comentario Actual (TIA)</th>
              <th class="px-3 py-2 text-left text-ink-muted">Tag Deseado (Excel)</th>
              <th class="px-3 py-2 text-left text-ink-muted">Comentario Deseado (Excel)</th>
              <th class="px-3 py-2 text-left text-ink-muted">Estado</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="fila in entidades.filas" :key="fila.plc_tag + '-' + fila.status">
              <td class="px-3 py-1.5 font-mono text-xs text-ink-muted">
                {{ fila.numero_excel ?? fila.numero_tia ?? "—" }}
              </td>
              <td
                class="px-3 py-1.5 font-mono text-xs"
                :class="fila.status === 'eliminar' ? 'text-peligro-texto line-through' : 'text-ink'"
              >
                {{ fila.status === "agregar" ? "—" : fila.plc_tag }}
              </td>
              <td
                class="px-3 py-1.5 text-xs"
                :class="fila.status === 'eliminar' ? 'text-peligro-texto line-through' : 'text-ink'"
              >
                {{ fila.comment_tia ?? "—" }}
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
                {{ fila.status === "eliminar" ? "—" : fila.plc_tag }}
              </td>
              <td
                class="px-3 py-1.5 text-xs"
                :class="
                  fila.status === 'agregar'
                    ? 'text-accent'
                    : fila.status === 'renombrar'
                      ? 'text-aviso-texto'
                      : 'text-ink-muted'
                "
              >
                {{ fila.comment_excel ?? "—" }}
              </td>
              <td class="px-3 py-1.5 text-xs whitespace-nowrap" :class="estadoDe(fila).clase">
                {{ estadoDe(fila).label }}
              </td>
            </tr>
          </tbody>
        </table>

        <div
          v-else
          class="flex-1 flex items-center justify-center p-10 text-center text-ink-muted"
          data-testid="entidades-vacio"
        >
          <div>
            <div class="text-5xl mb-3 opacity-40" aria-hidden="true">🗂️</div>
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
        data-testid="entidades-aplicar"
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
        v-if="entidades.transacciones.length > 0"
        class="mt-3 bg-surface-raised border border-line rounded p-3"
        data-testid="entidades-transacciones"
      >
        <div class="text-[10px] uppercase text-ink-muted mb-1">Transacciones</div>
        <ul class="text-xs">
          <li
            v-for="transaccion in entidades.transacciones"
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
      prefijo="entidades"
      @confirmar="confirmar"
      @cancelar="cerrarDialogo"
    />
  </section>
</template>
