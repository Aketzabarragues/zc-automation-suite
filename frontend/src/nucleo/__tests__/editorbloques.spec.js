import { flushPromises, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it, vi } from "vitest";
import EditorBloques from "../vistas/EditorBloques.vue";
import { usePlcStore } from "../stores/plc.js";
import { useTiaStore } from "../stores/tia.js";
import { useTrabajosStore } from "../stores/trabajos.js";

const BLOQUES = [
  {
    nombre: "OB1_MAIN",
    numero: 1,
    tipo: "OB",
    ruta: "",
    extended: {
      title: "Principal",
      comment: "Ciclo principal",
      author: "Aketza",
      version: "1.0",
      programming_language: null,
      memory_layout: null,
    },
  },
];

function montar(versionTia) {
  const pinia = createPinia();
  setActivePinia(pinia);
  const tia = useTiaStore();
  tia.aplicar({ conectado: true, version_tia: versionTia || "" });
  const plc = usePlcStore();
  plc.seleccionado = "ZC_PLC_STD";
  plc.bloques = BLOQUES;
  const wrapper = mount(EditorBloques, { global: { plugins: [pinia] } });
  return { wrapper, trabajos: useTrabajosStore() };
}

/** Abre la tabla de propiedades con el bloque de ejemplo preparado. */
async function abrirTabla({ wrapper, trabajos }) {
  await wrapper.find('[data-testid="editor-arbol"] [role="checkbox"]').trigger("click");
  await wrapper.find('[data-testid="editor-editar"]').trigger("click");
  trabajos.aplicar({
    type: "job",
    job: "j1",
    estado: "ok",
    resultado: { bloques: BLOQUES },
    error: null,
  });
  await flushPromises();
}

describe("EditorBloques", () => {
  beforeEach(() => {
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ job_id: "j1" }),
    });
  });

  it("sin conexion pide conectar", () => {
    const pinia = createPinia();
    setActivePinia(pinia);
    const wrapper = mount(EditorBloques, { global: { plugins: [pinia] } });

    const vacio = wrapper.find('[data-testid="editor-sin-conexion"]');
    expect(vacio.exists()).toBe(true);
    // El estado vacio es el primitivo Empty: titulo y descripcion con su data-slot.
    expect(vacio.attributes("data-slot")).toBe("empty");
    expect(vacio.find('[data-slot="empty-title"]').text()).toContain(
      "Conecta a TIA Portal",
    );
    expect(vacio.find('[data-slot="empty-description"]').text()).toContain(
      "Desde la pestaña PLC pulsa 'Conectar' para empezar.",
    );
  });

  it("con bloque escaneado enseña el arbol", () => {
    const { wrapper } = montar();

    expect(wrapper.find('[data-testid="editor-arbol-lista"]').text()).toContain("OB1_MAIN");
  });

  it("un evento que llega antes del POST tambien se aplica", async () => {
    // La carrera: el trabajo termina antes de que llegue la respuesta.
    let responder;
    global.fetch = vi.fn(
      () =>
        new Promise((resolver) => {
          responder = resolver;
        }),
    );
    const { wrapper, trabajos } = montar();

    await wrapper.find('[data-testid="editor-arbol"] [role="checkbox"]').trigger("click");
    await wrapper.find('[data-testid="editor-editar"]').trigger("click");

    // El evento sale antes de que el POST conteste.
    trabajos.aplicar({
      type: "job",
      job: "j1",
      estado: "ok",
      resultado: { bloques: BLOQUES },
      error: null,
    });
    responder({ ok: true, json: async () => ({ job_id: "j1" }) });
    await flushPromises();

    expect(wrapper.find('[data-testid="editor-tabla"]').exists()).toBe(true);
    expect(wrapper.find('[data-testid="editor-nombre-OB1_MAIN"]').exists()).toBe(true);
  });

  it("el resultado del trabajo llega a la vista", async () => {
    // El resultado del trabajo es lo que rellena la tabla de propiedades.
    const { wrapper, trabajos } = montar();

    await wrapper.find('[data-testid="editor-arbol"] [role="checkbox"]').trigger("click");
    await wrapper.find('[data-testid="editor-editar"]').trigger("click");
    await flushPromises();

    trabajos.aplicar({
      type: "job",
      job: "j1",
      estado: "ok",
      resultado: { bloques: BLOQUES },
      error: null,
    });
    await flushPromises();

    expect(wrapper.find('[data-testid="editor-tabla"]').exists()).toBe(true);
    expect(wrapper.find('[data-testid="editor-nombre-OB1_MAIN"]').element.value).toBe("OB1_MAIN");
    expect(wrapper.find('[data-testid="editor-numero-OB1_MAIN"]').element.value).toBe("1");
  });

  it("un trabajo que falla enseña el error en la vista", async () => {
    const { wrapper, trabajos } = montar();

    await wrapper.find('[data-testid="editor-arbol"] [role="checkbox"]').trigger("click");
    await wrapper.find('[data-testid="editor-editar"]').trigger("click");
    await flushPromises();

    trabajos.aplicar({
      type: "job",
      job: "j1",
      estado: "error",
      resultado: null,
      error: "No se pudo exportar el bloque",
    });
    await flushPromises();

    expect(wrapper.find('[data-testid="editor-error"]').text()).toContain("No se pudo exportar");
    expect(wrapper.find('[data-testid="editor-tabla"]').exists()).toBe(false);
  });

  it("con la tabla abierta el arbol queda deshabilitado", async () => {
    const { wrapper, trabajos } = montar();

    expect(wrapper.find('[data-testid="editor-arbol"]').classes()).not.toContain("opacity-50");

    await wrapper.find('[data-testid="editor-arbol"] [role="checkbox"]').trigger("click");
    await wrapper.find('[data-testid="editor-editar"]').trigger("click");
    await flushPromises();

    trabajos.aplicar({
      type: "job",
      job: "j1",
      estado: "ok",
      resultado: { bloques: BLOQUES },
      error: null,
    });
    await flushPromises();

    expect(wrapper.find('[data-testid="editor-arbol"]').classes()).toContain("opacity-50");
    expect(wrapper.find('[data-testid="editor-arbol"]').classes()).toContain(
      "pointer-events-none",
    );
  });

  it("con TIA V21 los campos offline son editables y muestran el valor de TIA", async () => {
    const { wrapper, trabajos } = montar("V21.0");
    await abrirTabla({ wrapper, trabajos });

    const titulo = wrapper.find('[data-testid="editor-titulo-OB1_MAIN"]');
    const comentario = wrapper.find('[data-testid="editor-comentario-OB1_MAIN"]');
    const autor = wrapper.find('[data-testid="editor-autor-OB1_MAIN"]');
    const version = wrapper.find('[data-testid="editor-version-OB1_MAIN"]');
    for (const campo of [titulo, comentario, autor, version]) {
      expect(campo.exists()).toBe(true);
      expect(campo.attributes("disabled")).toBeUndefined();
      expect(campo.classes()).not.toContain("disabled:bg-muted");
    }
    expect(titulo.element.value).toBe("Principal");
    expect(comentario.element.value).toBe("Ciclo principal");
    expect(autor.element.value).toBe("Aketza");
    expect(version.element.value).toBe("1.0");
    expect(wrapper.find('[data-testid="editor-nota-version"]').exists()).toBe(false);
  });

  it("escribir un campo lo marca pendiente y volver al valor original lo quita", async () => {
    const { wrapper, trabajos } = montar("V21.0");
    await abrirTabla({ wrapper, trabajos });

    const campo = wrapper.find('[data-testid="editor-titulo-OB1_MAIN"]');
    await campo.setValue("Renombrado");
    await flushPromises();
    expect(campo.element.value).toBe("Renombrado");
    const aplicar = wrapper.find('[data-testid="editor-aplicar-cambios"]');
    expect(aplicar.attributes("disabled")).toBeUndefined();
    expect(aplicar.text()).toContain("1");

    await campo.setValue("Principal");
    await flushPromises();
    expect(wrapper.find('[data-testid="editor-aplicar-cambios"]').attributes("disabled")).toBeDefined();
  });

  it("con TIA V18 los campos offline quedan en solo lectura y aparece la nota", async () => {
    const { wrapper, trabajos } = montar("V18.0");
    await abrirTabla({ wrapper, trabajos });

    for (const testid of [
      "editor-titulo-OB1_MAIN",
      "editor-comentario-OB1_MAIN",
      "editor-autor-OB1_MAIN",
      "editor-version-OB1_MAIN",
    ]) {
      const campo = wrapper.find(`[data-testid="${testid}"]`);
      expect(campo.attributes("disabled")).toBeDefined();
      expect(campo.classes()).toContain("disabled:bg-muted");
      expect(campo.classes()).toContain("disabled:cursor-not-allowed");
    }
    expect(wrapper.find('[data-testid="editor-nota-version"]').exists()).toBe(true);
  });

  it("el payload de editarBloques lleva los campos offline editados", async () => {
    const { wrapper, trabajos } = montar("V21.0");
    await abrirTabla({ wrapper, trabajos });

    await wrapper.find('[data-testid="editor-titulo-OB1_MAIN"]').setValue("T2");
    await wrapper.find('[data-testid="editor-comentario-OB1_MAIN"]').setValue("C2");
    await wrapper.find('[data-testid="editor-autor-OB1_MAIN"]').setValue("A2");
    await wrapper.find('[data-testid="editor-version-OB1_MAIN"]').setValue("2.0");
    await flushPromises();
    await wrapper.find('[data-testid="editor-aplicar-cambios"]').trigger("click");
    await flushPromises();
    trabajos.aplicar({ type: "job", job: "j1", estado: "ok", resultado: {}, error: null });
    await flushPromises();

    const editarLlamadas = global.fetch.mock.calls.filter((llamada) =>
      String(llamada[0]).includes("editar"),
    );
    expect(editarLlamadas.length).toBe(1);
    const payload = JSON.parse(editarLlamadas[0][1].body);
    expect(payload.cambios).toEqual({
      OB1_MAIN: { Title: "T2", Comment: "C2", Author: "A2", Version: "2.0" },
    });
  });
});
