import { mount } from "@vue/test-utils";
import { nextTick } from "vue";
import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it } from "vitest";
import VistaLogs from "../vistas/Logs.vue";
import { MAXIMO_MENSAJES, useLogsStore } from "../stores/logs.js";

describe("VistaLogs", () => {
  let pinia;

  beforeEach(() => {
    pinia = createPinia();
    setActivePinia(pinia);
  });

  function montar() {
    return mount(VistaLogs, { global: { plugins: [pinia] } });
  }

  it("muestra el estado vacio cuando no hay registros", () => {
    const wrapper = montar();
    expect(wrapper.find('[data-testid="logs-vacio"]').exists()).toBe(true);
    expect(wrapper.text()).toContain("Sin registros");
  });

  it("enseña los mensajes, el mas reciente arriba", () => {
    const logs = useLogsStore();
    logs.aplicar({ nivel: "info", mensaje: "el primero" });
    logs.aplicar({ nivel: "info", mensaje: "el segundo" });
    const wrapper = montar();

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
    const wrapper = montar();

    expect(wrapper.find('[data-testid="logs-detalle"]').text()).toBe("ver detalle");
    expect(wrapper.find('[data-testid="logs-detalle-texto"]').exists()).toBe(false);
    await wrapper.find('[data-testid="logs-detalle"]').trigger("click");
    expect(wrapper.find('[data-testid="logs-detalle-texto"]').text()).toContain(
      "DB2000_ED",
    );
  });

  it("el boton alterna a 'ocultar detalle' con el desplegado", async () => {
    const logs = useLogsStore();
    logs.aplicar({ nivel: "error", mensaje: "algo fallo", detalle: "un detalle" });
    const wrapper = montar();

    const boton = wrapper.find('[data-testid="logs-detalle"]');
    await boton.trigger("click");
    expect(boton.text()).toBe("ocultar detalle");
    await boton.trigger("click");
    expect(boton.text()).toBe("ver detalle");
  });

  it("sin detalle no hay boton", () => {
    const logs = useLogsStore();
    logs.aplicar({ nivel: "info", mensaje: "sin detalle" });
    const wrapper = montar();

    expect(wrapper.find('[data-testid="logs-detalle"]').exists()).toBe(false);
  });

  it("el boton de limpiar vacia los registros", async () => {
    const logs = useLogsStore();
    logs.aplicar({ nivel: "info", mensaje: "hola" });
    const wrapper = montar();

    await wrapper.find('[data-testid="logs-limpiar"]').trigger("click");
    expect(wrapper.text()).toContain("Sin registros");
  });

  it("muestra la etiqueta textual del nivel, no solo el color", () => {
    const logs = useLogsStore();
    logs.aplicar({ nivel: "warning", mensaje: "un aviso" });
    logs.aplicar({ nivel: "error", mensaje: "un fallo" });
    logs.aplicar({ nivel: "success", mensaje: "exito" });
    logs.aplicar({ nivel: "info", mensaje: "informacion" });
    const wrapper = montar();

    const texto = wrapper.text();
    expect(texto).toContain("AVISO");
    expect(texto).toContain("ERROR");
    expect(texto).toContain("OK");
    expect(texto).toContain("INFO");
  });

  it("el boton de detalle comunica su estado con aria-expanded", async () => {
    const logs = useLogsStore();
    logs.aplicar({ nivel: "error", mensaje: "algo fallo", detalle: "un detalle" });
    const wrapper = montar();

    const boton = wrapper.find('[data-testid="logs-detalle"]');
    expect(boton.attributes("aria-expanded")).toBe("false");
    await boton.trigger("click");
    expect(boton.attributes("aria-expanded")).toBe("true");
  });

  it("el contenedor de mensajes es aria-live", () => {
    const wrapper = montar();
    const contenedor = wrapper.find('[aria-live="polite"]');
    expect(contenedor.exists()).toBe(true);
  });

  it("poda el set de desplegados cuando una linea sale del buffer", async () => {
    const logs = useLogsStore();
    // Llenar hasta el maximo y desplegar la linea mas antigua.
    for (let i = 0; i < MAXIMO_MENSAJES; i += 1) {
      logs.aplicar({ nivel: "info", mensaje: `m${i}`, detalle: `d${i}` });
    }
    const wrapper = montar();

    // La linea mas antigua (id 1) es la ultima del listado invertido.
    const botones = wrapper.findAll('[data-testid="logs-detalle"]');
    const ultimo = botones[botones.length - 1];
    await ultimo.trigger("click");
    expect(wrapper.vm.estaDesplegado(1)).toBe(true);

    // Dos lineas mas: la id 1 se expulsa del buffer y sale del Set.
    logs.aplicar({ nivel: "info", mensaje: "extra 1" });
    logs.aplicar({ nivel: "info", mensaje: "extra 2" });
    await nextTick();
    expect(wrapper.vm.estaDesplegado(1)).toBe(false);
  });

  it("el filtro por nivel deja solo las lineas de ese nivel", async () => {
    const logs = useLogsStore();
    logs.aplicar({ nivel: "info", mensaje: "el primero" });
    logs.aplicar({ nivel: "warning", mensaje: "un aviso" });
    logs.aplicar({ nivel: "error", mensaje: "un fallo" });
    const wrapper = montar();

    await wrapper.find('[data-testid="logs-filtro-warning"]').trigger("click");
    const texto = wrapper.text();
    expect(texto).toContain("un aviso");
    expect(texto).not.toContain("el primero");
    expect(texto).not.toContain("un fallo");

    await wrapper.find('[data-testid="logs-filtro-todos"]').trigger("click");
    expect(wrapper.text()).toContain("el primero");
    expect(wrapper.text()).toContain("un fallo");
  });

  it("con el filtro sin coincidencias muestra el estado vacio de filtro", async () => {
    const logs = useLogsStore();
    logs.aplicar({ nivel: "info", mensaje: "solo hay info" });
    const wrapper = montar();

    await wrapper.find('[data-testid="logs-filtro-error"]').trigger("click");
    expect(wrapper.find('[data-testid="logs-vacio"]').exists()).toBe(true);
    expect(wrapper.text()).toContain("Ningún registro coincide");
  });

  it("el titulo de la vista aparece una sola vez (lo pone el CardTitle)", () => {
    const logs = useLogsStore();
    logs.aplicar({ nivel: "info", mensaje: "uno" });
    const texto = montar().text();

    const ocurrencias = texto.split("Registros de actividad").length - 1;
    expect(ocurrencias).toBe(1);
  });

  it("el estado vacio de filtro no invita a limpiar el historial", async () => {
    const logs = useLogsStore();
    logs.aplicar({ nivel: "info", mensaje: "solo hay info" });
    const wrapper = montar();

    await wrapper.find('[data-testid="logs-filtro-error"]').trigger("click");
    const texto = wrapper.text();
    expect(texto).not.toContain("limpia el filtro");
    expect(texto).toContain("«Todos»");
  });

  it("la etiqueta del filtro del nivel success dice OK, como la linea", () => {
    const logs = useLogsStore();
    logs.aplicar({ nivel: "success", mensaje: "exito" });
    const wrapper = montar();

    expect(wrapper.find('[data-testid="logs-filtro-success"]').text().trim()).toBe("OK");
  });

  it("el contador muestra visibles sobre total", async () => {
    const logs = useLogsStore();
    logs.aplicar({ nivel: "info", mensaje: "uno" });
    logs.aplicar({ nivel: "warning", mensaje: "dos" });
    logs.aplicar({ nivel: "error", mensaje: "tres" });
    const wrapper = montar();

    expect(wrapper.find('[data-testid="logs-contador"]').text()).toContain("3 de 3");

    await wrapper.find('[data-testid="logs-filtro-warning"]').trigger("click");
    expect(wrapper.find('[data-testid="logs-contador"]').text()).toContain("1 de 3");
  });

  it("la vista no fija alturas ni scrollea sola", () => {
    // El scroll unico es el del `main` de App.vue: la lista crece y la
    // pagina scrollea.
    const logs = useLogsStore();
    logs.aplicar({ nivel: "info", mensaje: "uno" });
    const html = montar().html();
    expect(html).not.toContain("overflow-y-auto");
    expect(html).not.toContain("h-36");
    expect(html).not.toContain("max-h-");
  });

  it("al montar marca los avisos como leidos", () => {
    const logs = useLogsStore();
    logs.aplicar({ nivel: "warning", mensaje: "un aviso" });
    logs.aplicar({ nivel: "error", mensaje: "un fallo" });

    montar();
    expect(logs.avisosSinLeer).toBe(0);
  });
});