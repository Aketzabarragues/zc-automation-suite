import { h } from "vue";
import { mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it } from "vitest";
import ShellSidebar from "../componentes/ShellSidebar.vue";
import { useAreasStore } from "../stores/areas.js";
import { useTrabajosStore } from "../stores/trabajos.js";
import { SidebarProvider } from "@/components/ui/sidebar";

/**
 * El sidebar de shadcn-vue inyecta el contexto del provider (el estado de
 * colapso), asi que se monta dentro de un `SidebarProvider` real, como en
 * `App.vue`.
 */
function montar(pinia) {
  return mount(
    { render: () => h(SidebarProvider, null, { default: () => h(ShellSidebar) }) },
    { global: { plugins: [pinia] } },
  );
}

describe("ShellSidebar", () => {
  let pinia;

  beforeEach(() => {
    pinia = createPinia();
    setActivePinia(pinia);
    useAreasStore().entrar("alimentacion");
  });

  it("enseña la cabecera de marca", () => {
    const wrapper = montar(pinia);
    expect(wrapper.text()).toContain("Zeus Control");
    expect(wrapper.text()).toContain("Automatización TIA Portal");
  });

  it("la cabecera de marca deja el layout al primitivo", () => {
    // El `SidebarHeader` de shadcn impone su padding: la cabecera no lleva
    // alto ni borde propios.
    const wrapper = montar(pinia);
    const cabecera = wrapper.find('[data-sidebar="header"]');
    expect(cabecera.exists()).toBe(true);
    expect(cabecera.classes()).not.toContain("h-14");
  });

  it("la seccion PLC tiene el PLC y el editor de bloques", () => {
    const wrapper = montar(pinia);

    expect(wrapper.find('[data-testid="sidebar-grupo-vistas"]').text()).toContain("PLC");
    expect(wrapper.find('[data-testid="sidebar-grupo-vistas"]').text()).toContain(
      "Editor de bloques",
    );
  });

  it("cada testid del sidebar es unico", () => {
    // El grupo de vistas y el boton de la vista `plc` comparten nombre si el
    // grupo no lleva uno propio: el selector devolveria el primero en orden
    // de documento y el test leeria el grupo en vez del boton.
    const wrapper = montar(pinia);
    const vistos = new Map();
    for (const el of wrapper.findAll("[data-testid]")) {
      const id = el.attributes("data-testid");
      vistos.set(id, (vistos.get(id) ?? 0) + 1);
    }
    const duplicados = [...vistos].filter(([, n]) => n > 1).map(([id]) => id);
    expect(duplicados).toEqual([]);
  });

  it("el boton de la vista PLC es navegable y distinto del grupo", () => {
    const wrapper = montar(pinia);
    const boton = wrapper.find('[data-testid="sidebar-plc"]');

    expect(boton.exists()).toBe(true);
    expect(boton.text()).toBe("PLC");
    expect(boton.attributes("data-sidebar")).toBe("menu-button");
  });

  it("la seccion de navegacion trae el menu del area", () => {
    const wrapper = montar(pinia);
    const menu = wrapper.find('[data-testid="sidebar-grupo-area"]');

    expect(menu.text()).toContain("Área de alimentación");
    expect(menu.text()).toContain("Definición programación");
    expect(menu.text()).toContain("Dispositivos");
    expect(menu.text()).toContain("Procesos");
    expect(menu.text()).toContain("Entidades");
  });

  it("el menu del area cuelga del grupo, sin div contenedor propio", () => {
    // El grupo lleva el testid y su texto ya incluye la etiqueta del area:
    // no hace falta un div intermedio que envuelva label y lista.
    const wrapper = montar(pinia);
    const grupo = wrapper.find('[data-testid="sidebar-grupo-area"]');

    expect(grupo.element.getAttribute("data-slot")).toBe("sidebar-group");
    expect(wrapper.find('[data-testid="sidebar-menu"]').exists()).toBe(false);
  });

  it("el item activo se marca", () => {
    const areas = useAreasStore();
    areas.irA("disp");
    const wrapper = montar(pinia);

    expect(wrapper.find('[data-area-key="disp"]').attributes("data-active")).toBe("true");
    expect(wrapper.find('[data-area-key="proc"]').attributes("data-active")).toBe("false");
  });

  it("el boton de volver al inicio sale del area", async () => {
    const areas = useAreasStore();
    const wrapper = montar(pinia);

    await wrapper.find('[data-testid="sidebar-volver"]').trigger("click");
    expect(areas.areaId).toBe("");
  });

  it("pulsar un item del menu cambia de vista", async () => {
    const areas = useAreasStore();
    const wrapper = montar(pinia);

    await wrapper.find('[data-area-key="proc"]').trigger("click");
    expect(areas.vista).toBe("proc");
  });

  it("el faceplate va pegado encima del pie, fuera del contenedor del boton de volver", () => {
    useTrabajosStore().aplicar({
      type: "progress",
      active: true,
      operation: "sincronizar",
      label: "Sincronizar dispositivos",
      current: 1,
      total: 2,
      percent: 50,
      stages: [{ id: "a", label: "Paso", status: "running", detail: null }],
      started_at: null,
      finished_at: null,
      error: null,
    });
    const wrapper = montar(pinia);

    const faceplate = wrapper.find('[data-testid="faceplate-progreso"]');
    expect(faceplate.exists()).toBe(true);
    // Fuera del footer (no comparte padre con el boton de volver): un
    // Separador lo delimita del pie y va pegado al SidebarFooter.
    const separador = wrapper.find('[data-testid="sidebar-separador-pie"]');
    const boton = wrapper.find('[data-testid="sidebar-volver"]');
    expect(faceplate.element.parentElement).not.toBe(boton.element.parentElement);
    expect(separador.exists()).toBe(true);
    expect(boton.element.parentElement.previousElementSibling).toBe(separador.element);
    expect(separador.element.previousElementSibling).toBe(faceplate.element);
  });
});
