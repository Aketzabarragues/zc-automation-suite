/**
 * Store de las areas y de la vista activa.
 *
 * El shell tiene dos niveles: la pantalla de inicio (selector de area) y el
 * interior de un area. Dentro del area hay vistas: las del area (las aporta
 * su menu), las del shell (PLC y editor de bloques, comunes a todas las
 * areas) y los registros de actividad, que abre el boton del topbar.
 */
import { defineStore } from "pinia";
import { AREAS, VISTAS } from "../../areas/index.js";

/** Vistas del shell, comunes a todas las areas. */
export const VISTAS_SHELL = [
  { clave: "plc", etiqueta: "PLC", icono: "🔌" },
  { clave: "block-editor", etiqueta: "Editor de bloques", icono: "🔧" },
];

export const useAreasStore = defineStore("areas", {
  state: () => ({
    /** Id del area activa. Vacio en la pantalla de inicio. */
    areaId: "",
    /** Clave de la vista activa. */
    vista: "inicio",
    /** La vista anterior a "logs", para poder volver a ella. */
    vistaPrevia: "",
  }),

  getters: {
    /** Todas las areas de la app. */
    areas: () => AREAS,

    /** El area activa, o ``null``. */
    area: (state) => AREAS.find((area) => area.id === state.areaId) || null,

    /** El menu del area activa. */
    menu() {
      return this.area ? this.area.menu : [];
    },

    /** La etiqueta de la vista activa, para las migas. */
    etiquetaVista() {
      // "logs" no esta en VISTAS_SHELL ni en el menu del area: se abre con
      // el boton del topbar, asi que su miga se fija aqui.
      if (this.vista === "logs") return "Registros";
      const shell = VISTAS_SHELL.find((vista) => vista.clave === this.vista);
      if (shell) return shell.etiqueta;
      const item = this.menu.find((entrada) => entrada.clave === this.vista);
      return item ? item.etiqueta : "Inicio";
    },

    /** El componente de la vista activa, si existe. */
    componenteVista() {
      const item = this.menu.find((entrada) => entrada.clave === this.vista);
      if (!item || !item.vista) return null;
      return VISTAS[item.vista] || null;
    },
  },

  actions: {
    /** Entra en un area. */
    entrar(areaId) {
      this.areaId = areaId;
      this.vista = "inicio";
      this.vistaPrevia = "";
    },

    /** Cambia de vista dentro del area. */
    irA(vista) {
      this.vista = vista;
    },

    /**
     * Abre los registros desde el boton del topbar; si ya estaban abiertos,
     * vuelve a la vista anterior.
     */
    irALogs() {
      if (this.vista === "logs") {
        this.vista = this.vistaPrevia || "inicio";
        this.vistaPrevia = "";
      } else {
        this.vistaPrevia = this.vista;
        this.vista = "logs";
      }
    },

    /** Vuelve a la pantalla de inicio. */
    volver() {
      this.areaId = "";
      this.vista = "inicio";
      this.vistaPrevia = "";
    },
  },
});
