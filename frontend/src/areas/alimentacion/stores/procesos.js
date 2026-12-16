/**
 * Store de la sincronizacion de los comentarios de un proceso.
 *
 * La prevision la calcula el backend en un trabajo: el POST responde 202 con
 * el `job_id` y el resultado llega por el stream de eventos. Cuando el
 * trabajo termina, la prevision queda aqui y la vista la pinta.
 *
 * A diferencia de dispositivos y entidades, la prevision es por proceso: el
 * POST lleva el `proc_uid` del proceso elegido en la vista. Cambiar de
 * proceso limpia la prevision anterior para no ver el diff del proceso
 * equivocado.
 */
import { defineStore } from "pinia";
import {
  aplicarPrevision,
  generarPrevision,
  hidratarPrevision,
  previsionVigente,
} from "./_prevision.js";

/** Clave de la prevision en la sesion del backend. */
const CLAVE_PREVISION = "prevision_procesos";

/** Ruta del endpoint de la prevision. */
const RUTA_PREVISION = "/api/v1/areas/alimentacion/procesos/preview";

/** Ruta del endpoint que aplica los cambios en TIA Portal. */
const RUTA_SINCRONIZAR = "/api/v1/areas/alimentacion/procesos/sincronizar";

/**
 * Los estados de un slot y como se pintan.
 *
 * Mismos labels que main (`disp_status.js`); los colores salen de los tokens
 * semanticos del tema (primary-texto, warning, destructive, muted), no de
 * clases de color cocidas.
 */
export const PROC_STATUS = Object.freeze({
  agregar: { label: "➕ AGREGAR", clase: "text-primary-texto font-semibold" },
  renombrar: { label: "✏️ RENOMBRAR", clase: "text-warning font-semibold" },
  eliminar: { label: "🗑️ ELIMINAR", clase: "text-destructive font-semibold" },
  sin_cambios: { label: "✓ OK", clase: "text-muted-foreground italic" },
});

/** Los arrays del proceso, en el orden de las pestanas. */
export const ARRAYS = Object.freeze(["PReal", "PInt", "ALM"]);

/**
 * Las etiquetas legibles de los N_MAX, por kind.
 *
 * La constante de TIA se llama `100_N_MAX_PREAL` (kind + uid): al operario
 * le interesa el sufijo humano. Un kind que no esta aqui usa el `name` de
 * la constante.
 */
export const ETIQUETAS_NMAX = Object.freeze({
  preal: "N_MAX PReal",
  pint: "N_MAX PInt",
  alm: "N_MAX Alarmas",
});

/** El orden de las pestanas cuando el operario no ha elegido ninguna. */
export const useProcesosStore = defineStore("procesos", {
  state: () => ({
    /** El uid del proceso seleccionado en la vista. */
    procUid: null,
    /** La ultima prevision, con su shape del backend. */
    prevision: null,
    /** El PLC de la prevision: solo vale mientras siga seleccionado. */
    previsionPlc: "",
    /** `true` cuando ya se aplico la prevision de la sesion (una vez). */
    hidratado: false,
    /** `true` mientras se genera la prevision. */
    generando: false,
    /** `true` mientras se sincroniza el PLC con el Excel. */
    aplicando: false,
    /** El estado de cada transaccion del ultimo sync. */
    transacciones: [],
    /** Ultimo error de la vista. */
    error: null,
    /** Momento del ultimo apply terminado bien, en ISO. */
    aplicadoEn: null,
  }),

  getters: {
    /**
     * La prevision que vale ahora: la del PLC seleccionado y con TIA
     * conectado. Si cambia el PLC o se pierde TIA, deja de verse.
     */
    vigente(state) {
      return previsionVigente(state);
    },

    /** `true` si hay prevision. */
    hayPrevision() {
      const prevision = this.vigente;
      return Boolean(prevision && prevision.precondiciones_ok);
    },

    /** El resumen de la prevision: cuantos hay de cada. */
    resumen() {
      const prevision = this.vigente;
      if (!prevision) return { agregados: 0, renombrados: 0, eliminados: 0, sin_cambios: 0, total: 0 };
      return prevision.summary || { agregados: 0, renombrados: 0, eliminados: 0, sin_cambios: 0, total: 0 };
    },

    /** Las tarjetas de N_MAX: todas las del resultado. */
    tarjetasNMax() {
      const prevision = this.vigente;
      if (!prevision || !prevision.nmax) return [];
      return prevision.nmax.todos || [];
    },

    /** El resumen de los N_MAX. */
    resumenNMax() {
      const prevision = this.vigente;
      if (!prevision || !prevision.nmax) return { actualizar: 0, sin_cambios: 0, total: 0 };
      return prevision.nmax.summary || { actualizar: 0, sin_cambios: 0, total: 0 };
    },

    /**
     * La etiqueta legible de una tarjeta de N_MAX: la del kind conocido
     * (`preal`, `pint`, `alm`) o, si no, el nombre de la constante.
     *
     * @param {object} tarjeta la tarjeta de N_MAX del backend.
     */
    etiquetaNMax: () => (tarjeta) => {
      if (!tarjeta) return "";
      return ETIQUETAS_NMAX[tarjeta.kind] || tarjeta.name || tarjeta.kind || "";
    },

    /**
     * Cuantos cambios van a aplicarse: los slots que se agregan, se renombran
     * o se eliminan, mas los N_MAX que hay que actualizar.
     */
    numeroDeCambios() {
      if (!this.hayPrevision) return 0;
      const resumen = this.resumen;
      const nmax = this.resumenNMax;
      return (
        (resumen.agregados || 0) +
        (resumen.renombrados || 0) +
        (resumen.eliminados || 0) +
        (nmax.actualizar || 0)
      );
    },

    /**
     * Las filas de un array, ordenadas por slot.
     *
     * @param {string} array uno de `PReal`, `PInt` o `ALM`.
     * @returns {Array<{slot: number, current: string|null, desired: string|null, action: string}>}
     */
    filasDe: (state) => (array) => {
      const prevision = state.vigente || state.prevision;
      if (!prevision || !prevision.arrays) return [];
      const arr = prevision.arrays[array];
      if (!arr || !arr.slot_map) return [];
      return Object.keys(arr.slot_map)
        .map((clave) => {
          const entrada = arr.slot_map[clave];
          return {
            slot: parseInt(clave, 10),
            current: entrada.current,
            desired: entrada.desired,
            action: entrada.action,
          };
        })
        .sort((a, b) => a.slot - b.slot);
    },

    /**
     * El numero de cambios de un array (renombrar + agregar + eliminar),
     * del `summary` que calcula el backend.
     *
     * @param {string} array uno de `PReal`, `PInt` o `ALM`.
     */
    cambiosDe: (state) => (array) => {
      const prevision = state.vigente || state.prevision;
      const arr = prevision && prevision.arrays && prevision.arrays[array];
      const summary = (arr && arr.summary) || {};
      return (
        (summary.agregados || 0) + (summary.renombrados || 0) + (summary.eliminados || 0)
      );
    },
  },

  actions: {
    /**
     * Aplica la prevision guardada en la sesion del backend, una sola vez
     * (la foto de la sesion es la de cuando se cargo la pagina).
     */
    hidratar() {
      hidratarPrevision(this, CLAVE_PREVISION, true);
    },

    /**
     * Elige el proceso activo. Cambiar de proceso limpia la prevision
     * anterior: no vale para el nuevo proceso.
     *
     * @param {number|null} uid el uid del proceso, o `null` para ninguno.
     */
    elegir(uid) {
      if (uid === this.procUid) return;
      this.procUid = uid;
      if (uid === null) return;
      this.prevision = null;
      this.previsionPlc = "";
      this.transacciones = [];
      this.aplicadoEn = null;
      this.error = null;
    },

    /**
     * Genera la prevision de los comentarios del proceso elegido.
     *
     * @param {string} plc el PLC elegido.
     * @param {number} procUid el uid del proceso.
     * @returns {Promise<boolean>} si se lanzo el trabajo.
     */
    async generar(plc, procUid) {
      return generarPrevision(this, {
        ruta: RUTA_PREVISION,
        plc,
        porProceso: true,
        procUid,
      });
    },

    /**
     * Aplica en TIA Portal los cambios de la prevision.
     *
     * El trabajo devuelve la prevision recalculada y el estado de cada
     * transaccion: lo que se confirmo, lo que se revirtio y lo que no llego
     * a ejecutarse.
     *
     * @param {string} plc el PLC elegido.
     * @param {number} procUid el uid del proceso.
     * @returns {Promise<boolean>} si el sync se completo.
     */
    async aplicar(plc, procUid) {
      return aplicarPrevision(this, {
        ruta: RUTA_SINCRONIZAR,
        plc,
        porProceso: true,
        procUid,
      });
    },
  },
});
