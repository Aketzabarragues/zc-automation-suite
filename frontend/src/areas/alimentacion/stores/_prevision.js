/**
 * Logistica comun del patron prevision + aplicar de los stores del area.
 *
 * Los tres dominios (dispositivos, entidades y procesos) comparten el mismo
 * esquema: el backend calcula la prevision en un trabajo (POST 202 con el
 * `job_id`, el resultado llega por el bus de eventos) y otro trabajo la
 * aplica en TIA. Lo comun vive aqui; las diferencias vivas entran por
 * parametros: la prevision de procesos es por proceso, lleva `proc_uid` en
 * el body, valida que haya uno elegido y guarda cuando se aplico.
 *
 * Modulo interno del area: solo lo usan sus stores. Funciones sin estado
 * propio: reciben el store y los datos.
 */
import { toast } from "vue-sonner";

import { pedir } from "../../../nucleo/api.js";
import { usePlcStore } from "../../../nucleo/stores/plc.js";
import { useSesionStore } from "../../../nucleo/stores/sesion.js";
import { useTiaStore } from "../../../nucleo/stores/tia.js";
import { useTrabajosStore } from "../../../nucleo/stores/trabajos.js";

/** Identificador del area en la sesion del backend. */
const ID_AREA = "alimentacion";

/**
 * La prevision que vale ahora: la del PLC seleccionado y con TIA conectado.
 * Si cambia el PLC o se pierde TIA, deja de verse (como main:
 * `area_clear_disp_prevision`).
 *
 * @param {object} state el estado del store.
 * @returns {object|null} la prevision, o `null` si no vale.
 */
export function previsionVigente(state) {
  if (!state.prevision) return null;
  if (!useTiaStore().conectado) return null;
  if (state.previsionPlc !== usePlcStore().seleccionado) return null;
  return state.prevision;
}

/**
 * Aplica la prevision guardada en la sesion del backend, una sola vez (la
 * foto de la sesion es la de cuando se cargo la pagina).
 *
 * @param {object} store el store que recibe la prevision.
 * @param {string} clavePrevision la clave de la prevision en la sesion.
 * @param {boolean} porProceso `true` si ademas restaura el `proc_uid`.
 */
export function hidratarPrevision(store, clavePrevision, porProceso = false) {
  if (store.hidratado) return;
  store.hidratado = true;
  const estado = useSesionStore().area(ID_AREA);
  const guardada = estado && estado[clavePrevision];
  if (guardada && guardada.resultado) {
    store.prevision = guardada.resultado;
    store.previsionPlc = guardada.plc || "";
    if (porProceso) store.procUid = guardada.proc_uid ?? null;
  }
}

/**
 * Genera la prevision: POST 202, espera del trabajo y pintado del resultado.
 *
 * @param {object} store el store que recibe prevision y error.
 * @param {object} opciones la ruta, el PLC y, si es por proceso, el uid.
 * @returns {Promise<boolean>} si el trabajo termino bien.
 */
export async function generarPrevision(store, { ruta, plc, porProceso = false, procUid = null }) {
  if (!plc) {
    store.error = "Elige un PLC antes de generar la prevision.";
    return false;
  }
  if (porProceso && procUid == null) {
    store.error = "Elige un proceso antes de generar la prevision.";
    return false;
  }
  store.error = null;
  store.generando = true;
  try {
    const datos = await pedir(ruta, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(porProceso ? { plc, proc_uid: procUid } : { plc }),
    });
    const job = await useTrabajosStore().esperar(datos.job_id);
    if (job.estado === "ok") {
      store.prevision = job.resultado;
      store.previsionPlc = plc;
      if (porProceso) store.procUid = procUid;
      store.hidratado = true;
      return true;
    }
    store.error = job.error || "No se pudo generar la prevision.";
    return false;
  } catch (error) {
    toast.error(error.message);
    store.error = error.message;
    return false;
  } finally {
    store.generando = false;
  }
}

/**
 * Aplica en TIA Portal los cambios de la prevision. El trabajo devuelve la
 * prevision recalculada y el estado de cada transaccion: lo que se confirmo,
 * lo que se revirtio y lo que no llego a ejecutarse.
 *
 * @param {object} store el store que recibe prevision, transacciones y error.
 * @param {object} opciones la ruta, el PLC y, si es por proceso, el uid.
 * @returns {Promise<boolean>} si el sync se completo.
 */
export async function aplicarPrevision(store, { ruta, plc, porProceso = false, procUid = null }) {
  if (!plc) {
    store.error = "Elige un PLC antes de aplicar los cambios.";
    return false;
  }
  if (porProceso && procUid == null) {
    store.error = "Elige un proceso antes de aplicar los cambios.";
    return false;
  }
  store.error = null;
  store.aplicando = true;
  try {
    const datos = await pedir(ruta, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(porProceso ? { plc, proc_uid: procUid } : { plc }),
    });
    const job = await useTrabajosStore().esperar(datos.job_id);
    if (job.estado === "ok") {
      const resultado = job.resultado || {};
      // Si el backend no pudo recalcular la prevision, esta viene vacia:
      // la vista se queda sin ella.
      store.prevision = resultado.prevision || null;
      store.previsionPlc = plc;
      if (porProceso) {
        store.procUid = procUid;
        store.aplicadoEn = new Date().toISOString();
      }
      store.transacciones = resultado.transacciones || [];
      store.hidratado = true;
      return true;
    }
    store.error = job.error || "No se pudo sincronizar.";
    return false;
  } catch (error) {
    toast.error(error.message);
    store.error = error.message;
    return false;
  } finally {
    store.aplicando = false;
  }
}