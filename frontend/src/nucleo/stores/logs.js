/**
 * Store de los registros de actividad.
 *
 * Cada linea de log del backend llega por el evento `log`. Si el registro
 * trae un detalle (un traceback, o cualquier texto que ponga el emisor), se
 * muestra desplegado bajo el mensaje.
 */
import { defineStore } from "pinia";

/** Cuantas lineas se guardan antes de empezar a descartar las antiguas. */
// shortcut: sin virtualizar, 250 filas; subir solo con medicion
export const MAXIMO_MENSAJES = 250;

export const useLogsStore = defineStore("logs", {
  state: () => ({
    /** Las lineas de log, en orden de llegada. */
    mensajes: [],
    /** Contador de lineas, para poder distinguir unas de otras. */
    contador: 0,
    /** Avisos y errores recibidos desde la ultima vez que se vio la vista. */
    avisosSinLeer: 0,
  }),

  getters: {
    /** Las lineas invertidas: la mas reciente arriba. */
    invertidos: (state) => [...state.mensajes].reverse(),
  },

  actions: {
    /**
     * Aplica un evento `log` del backend.
     *
     * @param {object} evento el evento.
     */
    aplicar(evento) {
      this.contador += 1;
      const nivel = evento.nivel || "info";
      this.mensajes.push({
        id: this.contador,
        nivel,
        mensaje: evento.mensaje || "",
        detalle: evento.detalle || null,
        hora: new Date().toLocaleTimeString("es-ES", { hour12: false }),
      });
      if (this.mensajes.length > MAXIMO_MENSAJES) {
        this.mensajes.shift();
      }
      if (nivel === "warning" || nivel === "error") {
        this.avisosSinLeer += 1;
      }
    },

    /** Vacia la consola. */
    limpiar() {
      this.mensajes = [];
    },

    /** El operario ha visto los avisos: el indicador del topbar se apaga. */
    marcarLeidos() {
      this.avisosSinLeer = 0;
    },
  },
});
