import { h } from "vue";
import { mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it } from "vitest";
import ShellSidebar from "../componentes/ShellSidebar.vue";
import { useAreasStore } from "../stores/areas.js";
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

  it("enseña la cabecera del area", () => {
    const wrapper = montar(pinia);
    expect(wrapper.text()).toContain("Área");
    expect(wrapper.text()).toContain("Área de alimentación");
  });

  it("la seccion PLC tiene el PLC y el editor de bloques", () => {
    const wrapper = montar(pinia);

    expect(wrapper.find('[data-testid="sidebar-plc"]').text()).toContain("PLC");
    expect(wrapper.find('[data-testid="sidebar-plc"]').text()).toContain("Editor de bloques");
  });

  it("la seccion de navegacion trae el menu del area", () => {
    const wrapper = montar(pinia);
    const menu = wrapper.find('[data-testid="sidebar-menu"]');

    expect(menu.text()).toContain("Navegación");
    expect(menu.text()).toContain("Definición programación");
    expect(menu.text()).toContain("Dispositivos");
    expect(menu.text()).toContain("Procesos");
    expect(menu.text()).toContain("Entidades");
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
});
