import { mount } from "@vue/test-utils";
import { nextTick } from "vue";
import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it } from "vitest";
import ConsolaLogs from "../componentes/ConsolaLogs.vue";
import { MAXIMO_MENSAJES, useLogsStore } from "../stores/logs.js";

describe("ConsolaLogs", () => {
  let pinia;

  beforeEach(() => {
    pinia = createPinia();
    setActivePinia(pinia);
  });

  it("espera eventos cuando esta vacia", () => {
    const wrapper = mount(ConsolaLogs, { global: { plugins: [pinia] } });
    expect(wrapper.text()).toContain("Esperando eventos");
  });

  it("enseña los mensajes, el mas reciente arriba", () => {
    const logs = useLogsStore();
    logs.aplicar({ nivel: "info", mensaje: "el primero" });
    logs.aplicar({ nivel: "info", mensaje: "el segundo" });
    const wrapper = mount(ConsolaLogs, { global: { plugins: [pinia] } });

    const texto = wrapper.text();
    expect(texto.indexOf("el segundo")).toBeLessThan(texto.indexOf("el primero"));
  });

  it("el detalle se despliega al pulsar", async () => {
    const logs = useLogsStore();
    logs.aplicar({
      nivel: "error",
      mensaje: "algo fallo",
      detalle: "Block \"DB2000_ED\" that is accessed has not been compiled.",
    });
    const wrapper = mount(ConsolaLogs, { global: { plugins: [pinia] } });

    expect(wrapper.find('[data-testid="consola-detalle"]').text()).toBe("ver detalle");
    expect(wrapper.find('[data-testid="consola-traceback"]').exists()).toBe(false);
    await wrapper.find('[data-testid="consola-detalle"]').trigger("click");
    expect(wrapper.find('[data-testid="consola-traceback"]').text()).toContain(
      "DB2000_ED",
    );
  });

  it("el boton alterna a 'ocultar detalle' con el desplegado", async () => {
    const logs = useLogsStore();
    logs.aplicar({ nivel: "error", mensaje: "algo fallo", detalle: "un detalle" });
    const wrapper = mount(ConsolaLogs, { global: { plugins: [pinia] } });

    const boton = wrapper.find('[data-testid="consola-detalle"]');
    await boton.trigger("click");
    expect(boton.text()).toBe("ocultar detalle");
    await boton.trigger("click");
    expect(boton.text()).toBe("ver detalle");
  });

  it("sin detalle no hay boton", () => {
    const logs = useLogsStore();
    logs.aplicar({ nivel: "info", mensaje: "sin detalle" });
    const wrapper = mount(ConsolaLogs, { global: { plugins: [pinia] } });

    expect(wrapper.find('[data-testid="consola-detalle"]').exists()).toBe(false);
  });

  it("el boton de limpiar vacia la consola", async () => {
    const logs = useLogsStore();
    logs.aplicar({ nivel: "info", mensaje: "hola" });
    const wrapper = mount(ConsolaLogs, { global: { plugins: [pinia] } });

    await wrapper.find('[data-testid="consola-limpiar"]').trigger("click");
    expect(wrapper.text()).toContain("Esperando eventos");
  });

  it("muestra la etiqueta textual del nivel, no solo el color", () => {
    const logs = useLogsStore();
    logs.aplicar({ nivel: "warning", mensaje: "un aviso" });
    logs.aplicar({ nivel: "error", mensaje: "un fallo" });
    logs.aplicar({ nivel: "success", mensaje: "exito" });
    logs.aplicar({ nivel: "info", mensaje: "informacion" });
    const wrapper = mount(ConsolaLogs, { global: { plugins: [pinia] } });

    const texto = wrapper.text();
    expect(texto).toContain("AVISO");
    expect(texto).toContain("ERROR");
    expect(texto).toContain("OK");
    expect(texto).toContain("INFO");
  });

  it("el boton de detalle comunica su estado con aria-expanded", async () => {
    const logs = useLogsStore();
    logs.aplicar({ nivel: "error", mensaje: "algo fallo", detalle: "un detalle" });
    const wrapper = mount(ConsolaLogs, { global: { plugins: [pinia] } });

    const boton = wrapper.find('[data-testid="consola-detalle"]');
    expect(boton.attributes("aria-expanded")).toBe("false");
    await boton.trigger("click");
    expect(boton.attributes("aria-expanded")).toBe("true");
  });

  it("el contenedor de mensajes es aria-live", () => {
    const wrapper = mount(ConsolaLogs, { global: { plugins: [pinia] } });
    const contenedor = wrapper.find('[aria-live="polite"]');
    expect(contenedor.exists()).toBe(true);
  });

  it("poda el set de desplegados cuando una linea sale del buffer", async () => {
    const logs = useLogsStore();
    // Llenar hasta el maximo y desplegar la linea mas antigua.
    for (let i = 0; i < MAXIMO_MENSAJES; i += 1) {
      logs.aplicar({ nivel: "info", mensaje: `m${i}`, detalle: `d${i}` });
    }
    const wrapper = mount(ConsolaLogs, { global: { plugins: [pinia] } });

    // La linea mas antigua (id 1) es la ultima del listado invertido.
    const botones = wrapper.findAll('[data-testid="consola-detalle"]');
    const ultimo = botones[botones.length - 1];
    await ultimo.trigger("click");
    expect(wrapper.vm.estaDesplegado(1)).toBe(true);

    // Dos lineas mas: la id 1 se expulsa del buffer y sale del Set.
    logs.aplicar({ nivel: "info", mensaje: "extra 1" });
    logs.aplicar({ nivel: "info", mensaje: "extra 2" });
    await nextTick();
    expect(wrapper.vm.estaDesplegado(1)).toBe(false);
  });
});
