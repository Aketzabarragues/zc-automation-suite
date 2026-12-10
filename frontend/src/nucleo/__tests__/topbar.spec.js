import { h } from "vue";
import { mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it } from "vitest";
import ShellTopbar from "../componentes/ShellTopbar.vue";
import { useAreasStore } from "../stores/areas.js";
import { usePlcStore } from "../stores/plc.js";
import { SidebarProvider } from "@/components/ui/sidebar";

/**
 * El topbar lleva el `SidebarTrigger`, que inyecta el contexto del provider
 * (el estado de colapso del sidebar), asi que se monta dentro de un
 * `SidebarProvider` real, como en `App.vue`.
 */
function montar(pinia) {
  return mount(
    { render: () => h(SidebarProvider, null, { default: () => h(ShellTopbar) }) },
    { global: { plugins: [pinia] } },
  );
}

describe("ShellTopbar", () => {
  let pinia;

  beforeEach(() => {
    pinia = createPinia();
    setActivePinia(pinia);
  });

  it("enseña las migas del area y de la vista", () => {
    const areas = useAreasStore();
    areas.entrar("alimentacion");
    areas.irA("plc");
    const wrapper = montar(pinia);

    expect(wrapper.text()).toContain("Área de alimentación");
    expect(wrapper.text()).toContain("PLC");
  });

  it("la vista de la miga cambia con la vista activa", () => {
    const areas = useAreasStore();
    areas.entrar("alimentacion");
    areas.irA("block-editor");
    const wrapper = montar(pinia);

    expect(wrapper.text()).toContain("Editor de bloques");
  });

  it("la barra superior mide lo mismo que la cabecera del sidebar", () => {
    // h-14 en las dos: los bordes inferiores quedan alineados.
    const wrapper = montar(pinia);
    expect(wrapper.find("header").classes()).toContain("h-14");
  });

  it("la pastilla de PLC va vacia si no hay PLC seleccionado", () => {
    const wrapper = montar(pinia);
    expect(wrapper.find('[data-testid="topbar-plc"]').text()).toContain("PLC:");
    expect(wrapper.find('[data-testid="topbar-plc"]').text()).toContain("—");
  });

  it("la pastilla de PLC muestra el PLC seleccionado", () => {
    const plc = usePlcStore();
    plc.seleccionado = "ZC_PLC_STD";
    const wrapper = montar(pinia);

    expect(wrapper.find('[data-testid="topbar-plc"]').text()).toContain("ZC_PLC_STD");
  });

  it("no hay boton de conectar en la barra superior", () => {
    // La conexion se hace en la vista PLC.
    const wrapper = montar(pinia);
    expect(wrapper.find('[data-testid="topbar-boton"]').exists()).toBe(false);
  });
});
