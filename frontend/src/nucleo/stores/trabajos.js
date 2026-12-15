/**
 * Store de los trabajos: el avance de la operacion en curso y el resultado
 * de los trabajos terminados.
 *
 * Un trabajo se lanza con un POST que responde 202 y el ``job_id``. Su
 * resultado llega por el stream, en el evento ``job``. Las dos cosas pueden
 * llegar **en cualquier orden**: si el trabajo es rapido, el evento sale
 * antes de que la respuesta del POST llegue al navegador.
 *
 * Por eso el store guarda los trabajos terminados por id: ``esperar()``
 * devuelve el resultado tanto si el evento ya llego como si llega después.
 */
import { defineStore } from "pinia";
import { toast } from "vue-sonner";

/** Estado de progreso vacio. */
export const PROGRESO_VACIO = {
  active: false,
  operation: null,
  label: null,
  current: 0,
  total: 0,
  percent: 0,
  stages: [],
  started_at: null,
  finished_at: null,
  error: null,
};

/** Cuantos trabajos terminados se guardan. */
export const MAXIMO_TERMINADOS = 50;

/**
 * Cuanto se espera a que termine un trabajo antes de rendirse, en ms.
 * Holgado a proposito: un trabajo puede tardar minutos (compilar, importar);
 * el timeout solo muerde cuando el backend deja de responder.
 */
export const TIMEOUT_ESPERA = 300_000;

/**
 * Las esperas, fuera del store: son promesas y temporizadores y no tienen por
 * que ser reactivos. Exportada para poder comprobar su limpieza en los tests.
 * Cada entrada es `{resolver, temporizador}`.
 */
export const ESPERAS = new Map();

export const useTrabajosStore = defineStore("trabajos", {
  state: () => ({
    /** Espejo del avance del trabajo en curso. */
    progreso: { ...PROGRESO_VACIO },
    /** Ultimo trabajo terminado. */
    ultimoJob: null,
    /** Historial de trabajos terminados, del mas reciente al mas antiguo. */
    historial: [],
    /** Los ultimos trabajos terminados, indexados por ``job_id``. */
    terminados: {},
  }),

  actions: {
    /**
     * Aplica un evento ``progress`` o ``job`` del backend.
     *
     * @param {object} evento el evento.
     */
    aplicar(evento) {
      if (evento.type === "progress") {
        const instantanea = { ...evento };
        delete instantanea.type;
        this.progreso = { ...PROGRESO_VACIO, ...instantanea };
        return;
      }
      if (evento.type !== "job") return;

      const registro = {
        job: evento.job,
        estado: evento.estado,
        resultado: evento.resultado ?? null,
        error: evento.error || null,
      };

      // Toast del trabajo terminado: error en rojo con su mensaje, el
      // resto en verde. El avance paso a paso es del faceplate; el toast
      // solo anuncia el final.
      if (registro.estado === "error") {
        toast.error(registro.error || "El trabajo ha fallado");
      } else {
        toast.success("Trabajo terminado");
      }

      this.ultimoJob = registro;
      this.historial.unshift(registro);
      if (this.historial.length > MAXIMO_TERMINADOS) {
        this.historial.pop();
      }

      this.terminados[evento.job] = registro;
      const ids = Object.keys(this.terminados);
      if (ids.length > MAXIMO_TERMINADOS) {
        for (const id of ids.slice(0, ids.length - MAXIMO_TERMINADOS)) {
          delete this.terminados[id];
        }
      }

      // Despertar a quien esperaba este trabajo y cancelar su temporizador,
      // para que no quede un timer vivo tras resolverse.
      const esperas = ESPERAS.get(evento.job);
      if (esperas) {
        ESPERAS.delete(evento.job);
        for (const { resolver, temporizador } of esperas) {
          clearTimeout(temporizador);
          resolver(registro);
        }
      }
    },

    /**
     * Espera a que termine un trabajo.
     *
     * Si el trabajo no termina (el backend deja de responder), la espera
     * expira a los ``TIMEOUT_ESPERA`` ms con estado ``error``: quien llama
     * siempre recibe una resolucion y puede liberar sus flags.
     *
     * @param {string} job_id identificador del trabajo.
     * @returns {Promise<object>} ``{job, estado, resultado, error}``. Se
     *   resuelve en el momento si el trabajo ya termino.
     */
    esperar(job_id) {
      const terminado = this.terminados[job_id];
      if (terminado) return Promise.resolve(terminado);
      return new Promise((resolve) => {
        const entrada = { resolver: resolve, temporizador: null };
        entrada.temporizador = setTimeout(() => {
          // La espera expirada se borra: no debe arrastrarse a una espera
          // posterior del mismo job.
          const esperas = ESPERAS.get(job_id) || [];
          const restante = esperas.filter((otra) => otra !== entrada);
          if (restante.length) ESPERAS.set(job_id, restante);
          else ESPERAS.delete(job_id);
          entrada.resolver({
            job: job_id,
            estado: "error",
            error: "El trabajo no termina: el backend no responde.",
          });
        }, TIMEOUT_ESPERA);
        const esperas = ESPERAS.get(job_id) || [];
        esperas.push(entrada);
        ESPERAS.set(job_id, esperas);
      });
    },

    /** Limpia el faceplate de progreso. */
    limpiarProgreso() {
      this.progreso = { ...PROGRESO_VACIO };
    },
  },
});
