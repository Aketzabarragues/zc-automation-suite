import { mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it } from "vitest";
import FaceplateProgreso from "../componentes/FaceplateProgreso.vue";
import { useTrabajosStore } from "../stores/trabajos.js";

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

  it("encaja en el pie del sidebar: separador, tokens de sidebar y oculto al colapsar a icono", () => {
    const trabajos = useTrabajosStore();
    trabajos.aplicar(PROGRESO);
    const wrapper = mount(FaceplateProgreso, { global: { plugins: [pinia] } });

    const raiz = wrapper.find('[data-testid="faceplate-progreso"]');
    // El faceplate no lleva bordes propios: el Separador lo delimita del
    // contenido de arriba y la seccion interior trae los tokens del sidebar.
    expect(raiz.classes()).toContain("group-data-[collapsible=icon]:hidden");
    expect(raiz.classes()).not.toContain("border-t");
    expect(raiz.classes()).not.toContain("border-b");

    const separador = raiz.find('[data-slot="separator"]');
    expect(separador.exists()).toBe(true);
    expect(separador.classes()).toContain("bg-sidebar-border");

    const seccion = raiz.find("section");
    expect(seccion.classes()).toContain("bg-sidebar");
    expect(seccion.classes()).toContain("text-sidebar-foreground");

    expect(
      wrapper.find('[data-testid="faceplate-pasos"]').classes(),
    ).toEqual(
      expect.arrayContaining(["max-h-40", "overflow-y-auto"]),
    );
  });
});
