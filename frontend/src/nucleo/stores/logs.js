/**
 * Store de la consola de trazabilidad.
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
      this.mensajes.push({
        id: this.contador,
        nivel: evento.nivel || "info",
        mensaje: evento.mensaje || "",
        detalle: evento.detalle || null,
        hora: new Date().toLocaleTimeString("es-ES", { hour12: false }),
      });
      if (this.mensajes.length > MAXIMO_MENSAJES) {
        this.mensajes.shift();
      }
    },

    /** Vacia la consola. */
    limpiar() {
      this.mensajes = [];
    },
  },
});
