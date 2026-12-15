import { flushPromises, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it, vi } from "vitest";
import VistaPlc from "../vistas/Plc.vue";
import { usePlcStore } from "../stores/plc.js";
import { useTiaStore } from "../stores/tia.js";
import { useTrabajosStore } from "../stores/trabajos.js";

describe("VistaPlc", () => {
  let pinia;

  beforeEach(() => {
    pinia = createPinia();
    setActivePinia(pinia);
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ job_id: "abc" }),
    });
  });

  it("la tarjeta de estado de TIA Portal esta siempre visible", () => {
    const wrapper = mount(VistaPlc, { global: { plugins: [pinia] } });

    expect(wrapper.text()).toContain("Estado de TIA Portal");
    expect(wrapper.text()).toContain("Worker del backend y sesión con TIA Portal.");
    expect(wrapper.find('[data-testid="plc-conectar"]').exists()).toBe(true);
    expect(wrapper.find('[data-testid="plc-desconectar"]').exists()).toBe(true);
    expect(wrapper.find('[data-testid="plc-actualizar"]').exists()).toBe(true);
  });

  it("la vista son tarjetas independientes, no una superficie con bandas", () => {
    const wrapper = mount(VistaPlc, { global: { plugins: [pinia] } });

    // Sin conexion solo se pinta la tarjeta de estado.
    const tarjetas = wrapper.findAll('[data-slot="card"]');
    expect(tarjetas).toHaveLength(1);
    expect(tarjetas[0].find('[data-slot="card-header"]').text()).toContain(
      "Estado de TIA Portal",
    );
    // Las tarjetas se separan por `gap`, no por un Separador.
    expect(wrapper.find('[data-slot="separator"]').exists()).toBe(false);
  });

  it("la vista no anade scroll interno", () => {
    const tia = useTiaStore();
    tia.aplicar({ conectado: true });
    const plc = usePlcStore();
    plc.plcs = [{ nombre: "ZC_PLC_STD", designacion: "CPU 1516-3" }];
    plc.seleccionado = "ZC_PLC_STD";
    plc.bloques = [{ nombre: "OB1_MAIN", numero: 1, tipo: "OB", ruta: "" }];

    const wrapper = mount(VistaPlc, { global: { plugins: [pinia] } });

    // La unica barra de scroll vertical es la del `main` de App.vue: la tabla
    // crece con la tarjeta y la vista no scrollea sola. Se miran las clases,
    // no el estilo calculado: en el test no hay CSS compilado y
    // `getComputedStyle` daria siempre `visible`. `overflow-hidden` no cuenta
    // (recorta, no scrollea) y lo pone el propio primitivo `Card`.
    const conScroll = wrapper
      .findAll('[data-testid="vista-plc"] *')
      .filter((el) =>
        el
          .classes()
          .some(
            (clase) =>
              /^(overflow-y-|max-h-)/.test(clase) ||
              (/^overflow-/.test(clase) && !clase.startsWith("overflow-hidden")),
          ),
      );
    expect(conScroll.map((el) => el.classes().join(" "))).toEqual([]);
  });

  it("los botones de conexion van en el CardAction de la cabecera", () => {
    const wrapper = mount(VistaPlc, { global: { plugins: [pinia] } });

    const accion = wrapper.find('[data-slot="card-action"]');
    expect(accion.exists()).toBe(true);
    // Los tres botones cuelgan de la celda de accion: no hay una fila aparte.
    expect(accion.find('[data-testid="plc-conectar"]').exists()).toBe(true);
    expect(accion.find('[data-testid="plc-desconectar"]').exists()).toBe(true);
    expect(accion.find('[data-testid="plc-actualizar"]').exists()).toBe(true);
  });

  it("con conexion y con PLCs son tres tarjetas", () => {
    const tia = useTiaStore();
    tia.aplicar({ conectado: true });
    const plc = usePlcStore();
    plc.plcs = [{ nombre: "ZC_PLC_STD", designacion: "CPU 1516-3" }];

    const wrapper = mount(VistaPlc, { global: { plugins: [pinia] } });

    const tarjetas = wrapper.findAll('[data-slot="card"]');
    // Estado, PLCs y la del contenido sin escaneo: el estado vacio de la
    // tercera tarjeta sustituye a la de contenido.
    expect(tarjetas).toHaveLength(3);
    expect(tarjetas[1].find('[data-slot="card-header"]').text()).toContain(
      "PLC del proyecto",
    );
    // El contador de equipos va en el CardAction de su cabecera.
    expect(tarjetas[1].find('[data-slot="card-action"]').text()).toContain("1 equipo");
    // La lista de PLCs vive en el CardContent.
    expect(
      tarjetas[1]
        .find('[data-slot="card-content"]')
        .find('[data-testid="plc-card-ZC_PLC_STD"]').exists(),
    ).toBe(true);
    // La tercera tarjeta, sin escaneo, lleva el estado vacio.
    expect(tarjetas[2].find('[data-testid="plc-vacio"]').exists()).toBe(true);
  });

  it("el escaneo pinta la tercera tarjeta con su insignia en el CardAction", () => {
    const tia = useTiaStore();
    tia.aplicar({ conectado: true });
    const plc = usePlcStore();
    plc.plcs = [{ nombre: "ZC_PLC_STD", designacion: "CPU 1516-3" }];
    plc.seleccionado = "ZC_PLC_STD";
    plc.bloques = [{ nombre: "OB1_MAIN", numero: 1, tipo: "OB", ruta: "" }];

    const wrapper = mount(VistaPlc, { global: { plugins: [pinia] } });

    const tarjetas = wrapper.findAll('[data-slot="card"]');
    expect(tarjetas).toHaveLength(3);
    expect(tarjetas[2].find('[data-slot="card-header"]').text()).toContain(
      "Contenido del PLC",
    );
    expect(tarjetas[2].find('[data-slot="card-action"]').text()).toContain("ZC_PLC_STD");
    // Las pestanas del contenido van en el CardContent.
    expect(tarjetas[2].find('[data-slot="card-content"]').findAll('[role="tabpanel"]')).toHaveLength(
      3,
    );
  });

  it("sin conexion no hay franja de aviso ni las otras dos tarjetas", () => {
    const wrapper = mount(VistaPlc, { global: { plugins: [pinia] } });

    // Sin error de conexion no hay aviso: el estado se ve en el punto de TIA.
    expect(wrapper.find('[data-testid="plc-error"]').exists()).toBe(false);
    // Sin conexion no se pintan ni la tarjeta de PLCs ni la de contenido.
    expect(wrapper.find('[data-testid="plc-lista-vacia"]').exists()).toBe(false);
    expect(wrapper.find('[data-testid="plc-vacio"]').exists()).toBe(false);
    // Conectar activo; Desconectar y Actualizar apagados.
    expect(wrapper.find('[data-testid="plc-conectar"]').attributes("disabled")).toBeUndefined();
    expect(wrapper.find('[data-testid="plc-desconectar"]').attributes("disabled")).toBeDefined();
    expect(wrapper.find('[data-testid="plc-actualizar"]').attributes("disabled")).toBeDefined();
  });

  it("con un trabajo en curso los botones de conexion quedan deshabilitados", () => {
    const tia = useTiaStore();
    tia.aplicar({ conectado: true, trabajo_actual: "conectar" });

    const wrapper = mount(VistaPlc, { global: { plugins: [pinia] } });

    // Ni conectar ni desconectar durante un trabajo del hilo de TIA.
    expect(wrapper.find('[data-testid="plc-conectar"]').attributes("disabled")).toBeDefined();
    expect(wrapper.find('[data-testid="plc-desconectar"]').attributes("disabled")).toBeDefined();
  });

  it("con un error de conexion se ve la franja de aviso", () => {
    const tia = useTiaStore();
    tia.ultimo_error = "TIA Portal no responde.";

    const wrapper = mount(VistaPlc, { global: { plugins: [pinia] } });

    const aviso = wrapper.find('[data-testid="plc-error"]');
    // El aviso es el primitivo Alert, con su titulo y su descripcion. El
    // titulo cubre los tres origenes: conexion, busqueda y escaneo.
    expect(aviso.attributes("data-slot")).toBe("alert");
    expect(aviso.find('[data-slot="alert-title"]').text()).toContain(
      "Error en TIA Portal",
    );
    expect(aviso.text()).toContain("TIA Portal no responde.");
  });

  it("conectado, la lista muestra los PLCs del proyecto", () => {
    const tia = useTiaStore();
    tia.aplicar({ conectado: true, version_tia: "V21.0" });
    const plc = usePlcStore();
    plc.plcs = [{ nombre: "ZC_PLC_STD", designacion: "CPU 1516-3" }];
    plc.proyecto = { nombre: "ZC_PLC_STD", ruta: "D:\\Proyectos\\ZC_PLC_STD.ap21" };

    const wrapper = mount(VistaPlc, { global: { plugins: [pinia] } });

    expect(wrapper.text()).toContain("ZC_PLC_STD");
    expect(wrapper.text()).toContain("CPU 1516-3");
    // Un solo PLC: singular correcto.
    expect(wrapper.text()).toContain("1 equipo");
    expect(wrapper.find('[data-testid="plc-ruta"]').text()).toContain("ZC_PLC_STD.ap21");
    // Con TIA conectado no hay franja de aviso.
    expect(wrapper.find('[data-testid="plc-error"]').exists()).toBe(false);
    // Desconectar pasa a estar activo.
    expect(wrapper.find('[data-testid="plc-desconectar"]').attributes("disabled")).toBeUndefined();
  });

  it("seleccionar un PLC lo pide al servidor y lo marca", async () => {
    global.fetch = vi.fn((url) => {
      if (String(url).includes("/plcs/seleccionar")) {
        return Promise.resolve({
          ok: true,
          json: async () => ({
            plc: "ZC_PLC_STD",
            escaneo: { plc: "ZC_PLC_STD", bloques: [], tablas: [], tipos: [] },
          }),
        });
      }
      return Promise.resolve({ ok: true, json: async () => ({ job_id: "abc" }) });
    });
    const tia = useTiaStore();
    tia.aplicar({ conectado: true });
    const plc = usePlcStore();
    plc.plcs = [{ nombre: "ZC_PLC_STD", designacion: "" }];

    const wrapper = mount(VistaPlc, { global: { plugins: [pinia] } });
    await wrapper.find('[data-testid="plc-card-ZC_PLC_STD"]').trigger("click");
    await flushPromises();

    expect(plc.seleccionado).toBe("ZC_PLC_STD");
    expect(wrapper.find('[data-testid="plc-card-ZC_PLC_STD"]').attributes("data-active")).toBe(
      "true",
    );
    // La fila elegida lleva la insignia; sin designacion, el texto de reserva.
    expect(wrapper.text()).toContain("Seleccionado");
    expect(wrapper.text()).toContain("modelo no disponible");
    // Actualizar se activa al haber PLC seleccionado.
    expect(wrapper.find('[data-testid="plc-actualizar"]').attributes("disabled")).toBeUndefined();
  });

  it("seleccionar con escaneo en el servidor no escanea otra vez", async () => {
    const llamadas = [];
    global.fetch = vi.fn((url) => {
      llamadas.push(String(url));
      return Promise.resolve({
        ok: true,
        json: async () => ({
          plc: "ZC_PLC_STD",
          escaneo: {
            plc: "ZC_PLC_STD",
            bloques: [{ nombre: "OB1_MAIN", numero: 1, tipo: "OB", ruta: "" }],
            tablas: [],
            tipos: [],
          },
        }),
      });
    });
    const tia = useTiaStore();
    tia.aplicar({ conectado: true });
    const plc = usePlcStore();
    plc.plcs = [{ nombre: "ZC_PLC_STD", designacion: "" }];

    const wrapper = mount(VistaPlc, { global: { plugins: [pinia] } });
    await wrapper.find('[data-testid="plc-card-ZC_PLC_STD"]').trigger("click");
    await flushPromises();

    expect(plc.bloques).toHaveLength(1);
    expect(llamadas.filter((url) => url.includes("/escanear"))).toHaveLength(0);
  });

  it("con conexion y sin escaneo pide seleccionar un PLC", () => {
    const tia = useTiaStore();
    tia.aplicar({ conectado: true });

    const wrapper = mount(VistaPlc, { global: { plugins: [pinia] } });

    const vacio = wrapper.find('[data-testid="plc-vacio"]');
    // El estado vacio es el primitivo Empty: titulo y descripcion con su data-slot.
    expect(vacio.attributes("data-slot")).toBe("empty");
    expect(vacio.find('[data-slot="empty-title"]').text()).toContain(
      "Selecciona un PLC primero.",
    );
    expect(vacio.find('[data-slot="empty-description"]').text()).toContain("Actualizar");
    expect(vacio.text()).toContain("Selecciona un PLC primero.");
    expect(vacio.text()).toContain("Actualizar");
  });

  it("con conexion y sin PLCs se ve la lista vacia de PLCs", () => {
    const tia = useTiaStore();
    tia.aplicar({ conectado: true });

    const wrapper = mount(VistaPlc, { global: { plugins: [pinia] } });

    const lista = wrapper.find('[data-testid="plc-lista-vacia"]');
    expect(lista.exists()).toBe(true);
    // El estado vacio es el primitivo Empty: titulo y descripcion con su data-slot.
    expect(lista.attributes("data-slot")).toBe("empty");
    expect(lista.find('[data-slot="empty-title"]').text()).toContain(
      "No se han encontrado PLCs disponibles.",
    );
    expect(lista.find('[data-slot="empty-description"]').text()).toContain(
      "Conecta a TIA Portal para buscar los equipos del proyecto abierto.",
    );
  });

  it("el escaneo enseña la tarjeta de contenido con las tres pestanas", () => {
    const tia = useTiaStore();
    tia.aplicar({ conectado: true });
    const plc = usePlcStore();
    plc.seleccionado = "ZC_PLC_STD";
    plc.bloques = [
      { nombre: "OB1_MAIN", numero: 1, tipo: "OB", ruta: "" },
      { nombre: "DB10", numero: 10, tipo: "db", ruta: "0_Sistema" },
    ];
    plc.tablas = [{ nombre: "2000_Disp_ED", ruta: "0_Sistema" }];
    plc.tipos = [{ nombre: "MiTipo", numero: null, tipo: "UDT", ruta: "1_Documentado" }];

    const wrapper = mount(VistaPlc, { global: { plugins: [pinia] } });

    expect(wrapper.text()).toContain("Contenido del PLC");
    expect(wrapper.text()).toContain("Bloques");
    expect(wrapper.text()).toContain("(2)");
    expect(wrapper.text()).toContain("OB1_MAIN");
    expect(wrapper.text()).toContain("DB10");
    // La tabla es plana: no hay cabeceras de grupo por tipo.
    expect(wrapper.text()).not.toContain("1 bloque");
    expect(wrapper.text()).toContain("Solo lectura");
    // El tipo en minusculas se muestra normalizado.
    expect(wrapper.text()).toContain("DB");
    // Solo el panel de la pestana activa queda sin la clase hidden: con
    // force-mount los tres paneles estan montados, pero los inactivos se
    // ocultan desde la vista.
    const paneles = wrapper.findAll('[role="tabpanel"]');
    expect(paneles).toHaveLength(3);
    expect(paneles[0].classes()).not.toContain("hidden");
    expect(paneles[1].classes()).toContain("hidden");
    expect(paneles[2].classes()).toContain("hidden");
  });

  it("el UDT sale con el numero vacio y la ruta completa", async () => {
    const tia = useTiaStore();
    tia.aplicar({ conectado: true });
    const plc = usePlcStore();
    plc.seleccionado = "ZC_PLC_STD";
    plc.tipos = [
      {
        nombre: "MiTipo",
        numero: null,
        tipo: "UDT",
        ruta: "ZC_Controles/1_Documentado",
        extended: {},
      },
    ];

    const wrapper = mount(VistaPlc, { global: { plugins: [pinia] } });
    await wrapper
      .findAll("button")
      .find((boton) => boton.text().includes("UDT"))
      .trigger("mousedown");

    expect(wrapper.text()).toContain("ZC_Controles/1_Documentado");
    expect(wrapper.text()).toContain("MiTipo");
  });

  it("un fallo del escaneo al seleccionar vacia el contenido del PLC anterior", async () => {
    global.fetch = vi.fn((url) => {
      if (String(url).includes("/plcs/seleccionar")) {
        // Sin escaneo fresco: el servidor encola el escaneo y responde con job.
        return Promise.resolve({
          ok: true,
          json: async () => ({ job_id: "j1", plc: "PLC_NUEVO", escaneo: null }),
        });
      }
      return Promise.resolve({ ok: true, json: async () => ({ job_id: "j1" }) });
    });
    const plc = usePlcStore();
    plc.seleccionado = "PLC_VIEJO";
    plc.bloques = [{ nombre: "OB1_MAIN", numero: 1, tipo: "OB", ruta: "" }];
    plc.tablas = [{ nombre: "2000_Disp_ED" }];
    plc.tipos = [{ nombre: "MiTipo" }];

    const seleccion = plc.seleccionar("PLC_NUEVO");
    await flushPromises();
    useTrabajosStore().aplicar({
      type: "job",
      job: "j1",
      estado: "error",
      resultado: null,
      error: "No se pudo escanear",
    });
    await seleccion;

    // El contenido del PLC viejo no puede quedar bajo la cabecera del nuevo.
    expect(plc.bloques).toEqual([]);
    expect(plc.tablas).toEqual([]);
    expect(plc.tipos).toEqual([]);
    expect(plc.error).toContain("No se pudo escanear");
    expect(plc.ocupado).toBe(false);
  });

  it("un fallo de red al seleccionar vacia el contenido y libera el store", async () => {
    global.fetch = vi.fn(() => Promise.reject(new Error("backend caido")));
    const plc = usePlcStore();
    plc.seleccionado = "PLC_VIEJO";
    plc.bloques = [{ nombre: "OB1_MAIN", numero: 1, tipo: "OB", ruta: "" }];
    plc.tablas = [{ nombre: "2000_Disp_ED" }];
    plc.tipos = [{ nombre: "MiTipo" }];
    // Ocupado colgado de una operacion anterior: el catch debe liberarlo.
    plc.ocupado = true;

    await plc.seleccionar("PLC_NUEVO");

    expect(plc.bloques).toEqual([]);
    expect(plc.tablas).toEqual([]);
    expect(plc.tipos).toEqual([]);
    expect(plc.ocupado).toBe(false);
    expect(plc.error).toContain("backend caido");
  });
});