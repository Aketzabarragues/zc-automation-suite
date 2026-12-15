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

/** Dos bloques de tipos y rutas distintas, para probar los filtros de la tabla. */
const BLOQUES_FILTRO = [
  { nombre: "OB1_MAIN", numero: 1, tipo: "OB", ruta: "" },
  { nombre: "DB_DATOS", numero: 10, tipo: "DB", ruta: "Programa/Datos" },
];

/** Arbol con carpetas anidadas, para probar el plegado del arbol. */
const BLOQUES_ARBOL = [
  { nombre: "OB1_MAIN", numero: 1, tipo: "OB", ruta: "" },
  { nombre: "DB_A", numero: 1, tipo: "DB", ruta: "Datos" },
  { nombre: "DB_B", numero: 2, tipo: "DB", ruta: "Datos" },
  { nombre: "FC_C", numero: 3, tipo: "FC", ruta: "Programa/Sub" },
];

function montar(versionTia, bloques = BLOQUES) {
  const pinia = createPinia();
  setActivePinia(pinia);
  const tia = useTiaStore();
  tia.aplicar({ conectado: true, version_tia: versionTia || "" });
  const plc = usePlcStore();
  plc.seleccionado = "ZC_PLC_STD";
  plc.bloques = bloques;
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

/** Abre la tabla de propiedades con los bloques de filtro preparados. */
async function abrirTablaFiltro() {
  const { wrapper, trabajos } = montar("", BLOQUES_FILTRO);
  await wrapper.find('[data-testid="editor-seleccionar-todos"]').trigger("click");
  await wrapper.find('[data-testid="editor-editar"]').trigger("click");
  trabajos.aplicar({
    type: "job",
    job: "j1",
    estado: "ok",
    resultado: { bloques: BLOQUES_FILTRO },
    error: null,
  });
  await flushPromises();
  return { wrapper, trabajos };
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

  it("expandir y colapsar todo mueven el plegado del arbol", async () => {
    const { wrapper } = montar("", BLOQUES_ARBOL);
    const disparadores = () => wrapper.findAll('[data-slot="collapsible-trigger"]');
    const filas = () => wrapper.findAll('[data-testid="editor-arbol-lista"] [data-slot="item"]');
    const boton = (texto) =>
      wrapper.findAll("button").find((b) => b.text() === texto);

    // El arbol arranca plegado: bloque raiz + carpetas visibles (Datos y
    // Programa; Sub solo aparece al abrir Programa).
    expect(disparadores()).toHaveLength(2);
    expect(filas()).toHaveLength(3);
    for (const disparador of disparadores()) {
      expect(disparador.attributes("data-state")).toBe("closed");
      expect(disparador.attributes("aria-expanded")).toBe("false");
    }

    // Expandir todo abre todas las carpetas y pinta sus bloques.
    await boton("Expandir todo").trigger("click");
    expect(disparadores()).toHaveLength(3);
    expect(filas()).toHaveLength(7);
    for (const disparador of disparadores()) {
      expect(disparador.attributes("data-state")).toBe("open");
      expect(disparador.attributes("aria-expanded")).toBe("true");
    }

    // Colapsar todo las cierra y vuelve a las filas de siempre.
    await boton("Colapsar todo").trigger("click");
    expect(disparadores()).toHaveLength(2);
    expect(filas()).toHaveLength(3);
    for (const disparador of disparadores()) {
      expect(disparador.attributes("data-state")).toBe("closed");
    }

    // Un clic en un disparador alternla solo esa carpeta.
    await disparadores()[0].trigger("click");
    expect(disparadores().map((d) => d.attributes("data-state"))).toEqual([
      "open",
      "closed",
    ]);
    expect(filas()).toHaveLength(5);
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

  it("durante la edicion el arbol no se pinta y al cancelar vuelve con la seleccion", async () => {
    const { wrapper, trabajos } = montar();

    expect(wrapper.find('[data-testid="editor-arbol"]').exists()).toBe(true);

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

    // Modo editando: las vistas son secuenciales, el arbol no se pinta.
    expect(wrapper.find('[data-testid="editor-arbol"]').exists()).toBe(false);
    expect(wrapper.find('[data-testid="editor-tabla"]').exists()).toBe(true);

    await wrapper.find('[data-testid="editor-cancelar"]').trigger("click");
    await flushPromises();

    // Cancelar vuelve al arbol y la seleccion se conserva.
    expect(wrapper.find('[data-testid="editor-arbol"]').exists()).toBe(true);
    expect(wrapper.find('[data-testid="editor-tabla"]').exists()).toBe(false);
    expect(wrapper.find('[data-testid="editor-arbol"]').text()).toContain("1 seleccionados");
  });

  it("el filtro por texto reduce las filas de la tabla", async () => {
    const { wrapper } = await abrirTablaFiltro();

    const filas = () => wrapper.findAll('[data-testid="editor-tabla"] tbody tr');
    expect(filas()).toHaveLength(2);

    // Una parte del nombre deja solo la fila que lo contiene.
    await wrapper.find('[data-testid="editor-filtro"]').setValue("db_");
    await flushPromises();
    expect(filas()).toHaveLength(1);
    expect(wrapper.find('[data-testid="editor-nombre-DB_DATOS"]').exists()).toBe(true);
    expect(wrapper.find('[data-testid="editor-nombre-OB1_MAIN"]').exists()).toBe(false);

    // Sin coincidencias, la tabla queda sin filas de datos y con su aviso.
    await wrapper.find('[data-testid="editor-filtro"]').setValue("zzz");
    await flushPromises();
    expect(wrapper.findAll('[data-testid="editor-tabla"] tbody input')).toHaveLength(0);
    expect(wrapper.find('[data-testid="editor-tabla"] tbody').text()).toContain(
      "Sin resultados con el filtro actual.",
    );
  });

  it("el filtro de tipo deja solo las filas del tipo elegido", async () => {
    const { wrapper } = await abrirTablaFiltro();

    const opcion = (texto) =>
      wrapper
        .find('[data-testid="editor-tipos"]')
        .findAll("button")
        .find((boton) => boton.text() === texto);

    await opcion("DB").trigger("click");
    await flushPromises();
    expect(opcion("DB").attributes("aria-pressed")).toBe("true");
    expect(wrapper.find('[data-testid="editor-nombre-DB_DATOS"]').exists()).toBe(true);
    expect(wrapper.find('[data-testid="editor-nombre-OB1_MAIN"]').exists()).toBe(false);

    // Todos vuelve a mostrar las dos filas.
    await opcion("Todos").trigger("click");
    await flushPromises();
    expect(wrapper.find('[data-testid="editor-nombre-OB1_MAIN"]').exists()).toBe(true);
    expect(wrapper.find('[data-testid="editor-nombre-DB_DATOS"]').exists()).toBe(true);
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

  it("un numero de bloque vacio no se guarda ni se envia", async () => {
    const { wrapper, trabajos } = montar("V21.0");
    await abrirTabla({ wrapper, trabajos });

    const numero = wrapper.find('[data-testid="editor-numero-OB1_MAIN"]');
    await numero.setValue("");
    await flushPromises();

    // Aviso claro y ningun cambio pendiente: sin esto el bloque se renumeraria
    // a 0 (o se enviaria null) sin que el operario lo pidiera.
    expect(wrapper.find('[data-testid="editor-error"]').text()).toContain(
      "El numero de bloque debe ser un entero",
    );
    expect(
      wrapper.find('[data-testid="editor-aplicar-cambios"]').attributes("disabled"),
    ).toBeDefined();

    // Un numero valido si se guarda y se envia tal cual.
    await numero.setValue("5");
    await flushPromises();
    expect(wrapper.find('[data-testid="editor-error"]').exists()).toBe(false);
    expect(
      wrapper.find('[data-testid="editor-aplicar-cambios"]').attributes("disabled"),
    ).toBeUndefined();

    await wrapper.find('[data-testid="editor-aplicar-cambios"]').trigger("click");
    await flushPromises();
    trabajos.aplicar({ type: "job", job: "j1", estado: "ok", resultado: {}, error: null });
    await flushPromises();

    const editarLlamadas = global.fetch.mock.calls.filter((llamada) =>
      String(llamada[0]).includes("editar"),
    );
    expect(editarLlamadas.length).toBe(1);
    const payload = JSON.parse(editarLlamadas[0][1].body);
    expect(payload.cambios.OB1_MAIN.Number).toBe(5);
  });

  it("un numero de bloque que no es entero no se guarda", async () => {
    const { wrapper } = montar("V21.0");
    await abrirTabla({ wrapper, trabajos: useTrabajosStore() });

    const numero = wrapper.find('[data-testid="editor-numero-OB1_MAIN"]');
    // El backend exige un entero (`validar_numero`): un 1.5 lo rechaza, asi
    // que el frontend no debe dejar pasar un valor que el backend va a
    // rechazar con un 400.
    await numero.setValue("1.5");
    await flushPromises();

    expect(wrapper.find('[data-testid="editor-error"]').text()).toContain(
      "El numero de bloque debe ser un entero",
    );
    expect(
      wrapper.find('[data-testid="editor-aplicar-cambios"]').attributes("disabled"),
    ).toBeDefined();
  });
});
