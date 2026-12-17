import { flushPromises, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it } from "vitest";
import FaceplateProgreso from "../componentes/FaceplateProgreso.vue";
import { usarFaceplateProgreso } from "../componentes/faceplate.js";
import { PROGRESO_VACIO, useTrabajosStore } from "../stores/trabajos.js";
import { useAreasStore } from "../stores/areas.js";
import { Toaster } from "@/components/ui/sonner";

const PROGRESO = {
  type: "progress",
  active: true,
  operation: "sincronizar",
  label: "Sincronizar dispositivos",
  current: 1,
  total: 3,
  percent: 33,
  stages: [
    { id: "exportar", label: "Exportar bloques", status: "done", detail: "12 bloques" },
    { id: "comparar", label: "Comparar", status: "running", detail: null },
    { id: "aplicar", label: "Aplicar los cambios", status: "pending", detail: null },
  ],
  started_at: null,
  finished_at: null,
  error: null,
};

/** El progreso terminal del mismo trabajo, con todos los pasos hechos. */
const PROGRESO_TERMINAL = {
  ...PROGRESO,
  active: false,
  current: 3,
  percent: 100,
  stages: PROGRESO.stages.map((paso) => ({ ...paso, status: "done", detail: "hecho" })),
};

describe("FaceplateProgreso", () => {
  let pinia;

  beforeEach(() => {
    pinia = createPinia();
    setActivePinia(pinia);
  });

  it("no se ve cuando no hay nada que reportar", () => {
    const wrapper = mount(FaceplateProgreso, { global: { plugins: [pinia] } });
    expect(wrapper.find('[data-testid="faceplate-progreso"]').exists()).toBe(false);
  });

  it("enseña los pasos del trabajo en curso", () => {
    const trabajos = useTrabajosStore();
    trabajos.aplicar(PROGRESO);
    const wrapper = mount(FaceplateProgreso, { global: { plugins: [pinia] } });

    expect(wrapper.find('[data-testid="faceplate-progreso"]').attributes("data-mode")).toBe(
      "running",
    );
    expect(wrapper.text()).toContain("Exportar bloques");
    expect(wrapper.text()).toContain("Aplicar los cambios");
    expect(wrapper.text()).toContain("12 bloques");
  });

  it("enseña el error cuando el trabajo falla", () => {
    const trabajos = useTrabajosStore();
    trabajos.aplicar({ ...PROGRESO, active: false, error: "La compilación tiene errores" });
    const wrapper = mount(FaceplateProgreso, { global: { plugins: [pinia] } });

    expect(wrapper.find('[data-testid="faceplate-progreso"]').attributes("data-mode")).toBe(
      "error",
    );
    expect(wrapper.text()).toContain("La compilación tiene errores");
  });

  it("el boton de cerrar limpia el progreso", async () => {
    const trabajos = useTrabajosStore();
    trabajos.aplicar(PROGRESO);
    const wrapper = mount(FaceplateProgreso, { global: { plugins: [pinia] } });

    await wrapper.find('[data-testid="faceplate-cerrar"]').trigger("click");
    expect(wrapper.find('[data-testid="faceplate-progreso"]').exists()).toBe(false);
    expect(trabajos.progreso).toEqual(PROGRESO_VACIO);
  });

  it("el icono del titulo solo gira en running", () => {
    const trabajos = useTrabajosStore();

    trabajos.aplicar(PROGRESO);
    let wrapper = mount(FaceplateProgreso, { global: { plugins: [pinia] } });
    expect(wrapper.find('[data-testid="faceplate-icono"]').classes()).toContain(
      "animate-spin",
    );

    trabajos.limpiarProgreso();
    trabajos.aplicar({ ...PROGRESO, active: false });
    wrapper = mount(FaceplateProgreso, { global: { plugins: [pinia] } });
    expect(wrapper.find('[data-testid="faceplate-icono"]').classes()).not.toContain(
      "animate-spin",
    );

    trabajos.limpiarProgreso();
    trabajos.aplicar({ ...PROGRESO, active: false, error: "Fallo del trabajo" });
    wrapper = mount(FaceplateProgreso, { global: { plugins: [pinia] } });
    expect(wrapper.find('[data-testid="faceplate-icono"]').classes()).not.toContain(
      "animate-spin",
    );
  });

  it("pinta el progreso que recibe por prop", () => {
    const { type, ...avance } = PROGRESO;
    const wrapper = mount(FaceplateProgreso, {
      props: { progreso: avance },
      global: { plugins: [pinia] },
    });

    expect(wrapper.find('[data-testid="faceplate-progreso"]').exists()).toBe(true);
    expect(wrapper.text()).toContain("Sincronizar dispositivos");
    expect(wrapper.find('[data-testid="faceplate-pasos"]').text()).toContain(
      "Exportar bloques",
    );
  });

  it("es una tarjeta flotante: Card con w-112 y sin tokens de sidebar", () => {
    const trabajos = useTrabajosStore();
    trabajos.aplicar(PROGRESO);
    const wrapper = mount(FaceplateProgreso, { global: { plugins: [pinia] } });

    const raiz = wrapper.find('[data-testid="faceplate-progreso"]');
    expect(raiz.exists()).toBe(true);
    expect(raiz.attributes("data-slot")).toBe("card");
    expect(raiz.classes()).toContain("w-112");
    expect(raiz.classes()).toContain("shadow-lg");
    // Flota sobre el fondo de la app: ni tokens de sidebar ni
    // `group-data-[collapsible=icon]:hidden`, y ya no lleva separador.
    expect(raiz.classes().some((clase) => clase.includes("sidebar"))).toBe(false);
    expect(raiz.find('[data-slot="separator"]').exists()).toBe(false);

    // El contrato de la lista de pasos: crece con el contenido, sin
    // tope de alto ni scroll propio.
    const pasos = wrapper.find('[data-testid="faceplate-pasos"]');
    expect(pasos.classes()).not.toContain("max-h-40");
    expect(pasos.classes()).not.toContain("overflow-y-auto");
  });

  it("la fila reparte las 3 columnas con subgrid y trunca etiqueta y detalle", () => {
    const detalleLargo = "1 N_MAX, 20 operaciones de constantes, 21 comentarios de operacion";
    const { type, ...avance } = PROGRESO;
    const wrapper = mount(FaceplateProgreso, {
      props: {
        progreso: {
          ...avance,
          stages: [
            {
              id: "consolidar",
              label: "Esperar consolidacion TIA del proyecto",
              status: "running",
              detail: detalleLargo,
            },
            { id: "exportar", label: "Exportar bloques", status: "done", detail: "12 bloques" },
          ],
        },
      },
      global: { plugins: [pinia] },
    });

    const ol = wrapper.find('[data-testid="faceplate-pasos"]');
    expect(ol.classes()).toContain("grid");
    // La columna de la etiqueta lleva tope fijo (11rem) y la del detalle es
    // `1fr`: con `auto` en la del detalle ganaba y la etiqueta se queda en 0.
    expect(ol.classes()).toContain("grid-cols-[auto_11rem_1fr]");

    const fila = ol.find("li");
    expect(fila.classes()).toContain("col-span-full");
    expect(fila.classes()).toContain("grid");
    expect(fila.classes()).toContain("grid-cols-subgrid");
    expect(fila.classes()).not.toContain("flex");

    // Estructura que hace posible el reparto: `min-w-0` en las dos celdas
    // para que su `truncate` pueda actuar dentro de la subgrid.
    const etiqueta = fila.find(".col-start-2");
    expect(etiqueta.exists()).toBe(true);
    expect(etiqueta.classes()).toContain("min-w-0");
    expect(etiqueta.classes()).toContain("truncate");

    const detalle = fila.find(".col-start-3");
    expect(detalle.exists()).toBe(true);
    expect(detalle.classes()).toContain("min-w-0");
    expect(detalle.classes()).toContain("truncate");
    expect(detalle.classes()).toContain("text-right");
    // El detalle se trunca en pantalla pero el `title` lleva el texto completo.
    expect(detalle.attributes("title")).toBe(detalleLargo);
    expect(etiqueta.attributes("title")).toBeUndefined();
  });
});

describe("FaceplateProgreso como toast global", () => {
  let pinia;

  /**
   * Host del shell reducido: el Toaster real y el mismo composable que
   * monta `App.vue`.
   */
  const Host = {
    components: { Toaster },
    setup() {
      usarFaceplateProgreso();
      return {};
    },
    template: "<Toaster />",
  };

  /**
   * Espera a que el toast se desmonte del DOM: el despido encadena dos
   * `requestAnimationFrame` y luego los 200 ms de animacion de salida.
   */
  function esperarCierre() {
    return new Promise((resolver) => setTimeout(resolver, 400));
  }

  beforeEach(() => {
    pinia = createPinia();
    setActivePinia(pinia);
    useAreasStore().entrar("alimentacion");
  });

  function montarHost() {
    return mount(Host, { global: { plugins: [pinia] } });
  }

  it("el faceplate se monta como toast y se actualiza en sitio", async () => {
    const trabajos = useTrabajosStore();
    const wrapper = montarHost();

    trabajos.aplicar(PROGRESO);
    await flushPromises();

    expect(wrapper.find('[data-testid="faceplate-progreso"]').exists()).toBe(true);
    expect(wrapper.text()).toContain("Sincronizar dispositivos");

    // Segundo evento `progress`: con el mismo id el toast se actualiza en
    // sitio, no se duplica.
    trabajos.aplicar({ ...PROGRESO, current: 2, percent: 66 });
    await flushPromises();

    expect(wrapper.findAll('[data-testid="faceplate-progreso"]')).toHaveLength(1);
    expect(wrapper.text()).toContain("2/3");
  });

  it("el boton de cerrar despide el toast y limpia el progreso", async () => {
    const trabajos = useTrabajosStore();
    const wrapper = montarHost();

    trabajos.aplicar(PROGRESO);
    await flushPromises();
    expect(wrapper.find('[data-testid="faceplate-progreso"]').exists()).toBe(true);

    await wrapper.find('[data-testid="faceplate-cerrar"]').trigger("click");

    expect(trabajos.progreso).toEqual(PROGRESO_VACIO);
    await esperarCierre();
    expect(wrapper.find('[data-testid="faceplate-progreso"]').exists()).toBe(false);
  });

  it("al terminar el trabajo el faceplate cierra y queda el toast terminal", async () => {
    const trabajos = useTrabajosStore();
    const wrapper = montarHost();

    trabajos.aplicar(PROGRESO);
    await flushPromises();
    expect(wrapper.find('[data-testid="faceplate-progreso"]').exists()).toBe(true);

    // El trabajo termina antes de que llegue el `progress` final: el
    // progreso sigue `active`, y el cierre lo dispara el evento `job`.
    trabajos.aplicar({ type: "job", job: "j1", estado: "ok", resultado: null, error: null });
    expect(trabajos.progreso.active).toBe(true);

    trabajos.aplicar(PROGRESO_TERMINAL);
    await esperarCierre();

    // Solo queda el toast terminal que emite el store: el faceplate no se
    // duplica ni se queda ahi.
    expect(wrapper.find('[data-testid="faceplate-progreso"]').exists()).toBe(false);
    const toasts = wrapper.findAll("[data-sonner-toast]");
    expect(toasts).toHaveLength(1);
    expect(toasts[0].text()).toContain("Trabajo terminado");
  });
});