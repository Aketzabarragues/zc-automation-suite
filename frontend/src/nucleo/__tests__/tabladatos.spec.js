import { flushPromises, mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import TablaDatos from "../componentes/TablaDatos.vue";

/** Las filas de la maqueta (docs/referencia_ui/propuesta_lista.html). */
const FILAS = [
  { nombre: "OB1_MAIN", tipo: "OB", numero: 1, ruta: "" },
  { nombre: "OB30_PID_100MS", tipo: "OB", numero: 30, ruta: "" },
  { nombre: "Documentacion", tipo: "FC", numero: 0, ruta: "" },
  { nombre: "FC99_test", tipo: "FC", numero: 99, ruta: "" },
  { nombre: "_borrar", tipo: "DB", numero: 59998, ruta: "" },
  { nombre: "OB40_HardwareInterrupt", tipo: "OB", numero: 40, ruta: "0_Sistema" },
  { nombre: "OB80_TimeErrorInterrupt", tipo: "OB", numero: 80, ruta: "0_Sistema" },
  { nombre: "OB100_Startup", tipo: "OB", numero: 100, ruta: "0_Sistema" },
  { nombre: "DB1_SYS", tipo: "DB", numero: 1, ruta: "0_Sistema" },
  { nombre: "DB3_CHECKSUM", tipo: "DB", numero: 3, ruta: "0_Sistema" },
  { nombre: "DB100_SYSTEM", tipo: "DB", numero: 100, ruta: "0_Sistema" },
  { nombre: "FB100_Cyclic", tipo: "FB", numero: 100, ruta: "@FAT" },
  { nombre: "DB2001_EA", tipo: "DB", numero: 2001, ruta: "2000_Dispositivos" },
  { nombre: "DB2005_SD", tipo: "DB", numero: 2005, ruta: "2000_Dispositivos" },
  { nombre: "DB2006_SA", tipo: "DB", numero: 2006, ruta: "2000_Dispositivos" },
  { nombre: "DB2010_V", tipo: "DB", numero: 2010, ruta: "2000_Dispositivos" },
  { nombre: "DB2015_M", tipo: "DB", numero: 2015, ruta: "2000_Dispositivos" },
  { nombre: "DB2000_ED", tipo: "DB", numero: 2000, ruta: "2000_Dispositivos" },
  { nombre: "DB2038_MEDIA_VOL", tipo: "DB", numero: 9, ruta: "2000_Dispositivos" },
  { nombre: "DB2037_MEDIA", tipo: "DB", numero: 10, ruta: "2000_Dispositivos" },
  { nombre: "DB2041_TQ", tipo: "DB", numero: 2041, ruta: "2000_Dispositivos" },
  { nombre: "FC15_ZC_GEST_PREAL", tipo: "FC", numero: 3, ruta: "ZC_Controles" },
  { nombre: "FB15049_ZC_AIRE_ESTERIL", tipo: "FB", numero: 15149, ruta: "ZC_Controles" },
  { nombre: "DB6001_ENTIDAD", tipo: "DB", numero: 6001, ruta: "6_Entidades" },
  { nombre: "DB7001_TERZA", tipo: "DB", numero: 7001, ruta: "7_Terza" },
  { nombre: "DB9001_GESTOR", tipo: "DB", numero: 9001, ruta: "9_Gestor_Dispositivos" },
  { nombre: "DB11001_INFORME", tipo: "DB", numero: 11001, ruta: "11_Informes" },
  { nombre: "DB20001_SCADA", tipo: "DB", numero: 20001, ruta: "20_Scada" },
];

const COLUMNAS = [
  { clave: "nombre", titulo: "Nombre", mono: true },
  { clave: "tipo", titulo: "Tipo" },
  { clave: "numero", titulo: "Número", alineacion: "derecha" },
  { clave: "ruta", titulo: "Ruta", mono: true },
];

function montar(props = {}) {
  return mount(TablaDatos, {
    props: {
      columnas: COLUMNAS,
      filas: FILAS,
      tipos: ["OB", "DB", "FB", "FC"],
      placeholderFiltro: "Filtrar bloques…",
      ...props,
    },
  });
}

/** Las filas del cuerpo (una por pagina visible). */
function filasCuerpo(wrapper) {
  return wrapper.findAll('[data-slot="table-body"] [data-slot="table-row"]');
}

/** El texto de la primera celda de una fila. */
function primeraCelda(fila) {
  return fila.findAll('[data-slot="table-cell"]')[0].text();
}

/** Abre un menu de reka (teleportado al body) y devuelve sus items. */
async function abrirMenu(wrapper, selector, indice = 0) {
  await wrapper.findAll(selector)[indice].trigger("click");
  await flushPromises();
  return Array.from(document.querySelectorAll('[role="menuitem"]'));
}

/** Abre un Select de reka (las opciones quedan teleportadas al body). */
async function abrirSelect(wrapper, testid) {
  await wrapper.find(`[data-testid="${testid}"]`).trigger("keydown", { key: "ArrowDown" });
  await flushPromises();
}

function clickEn(nodo) {
  nodo.dispatchEvent(new MouseEvent("click", { bubbles: true }));
}

describe("TablaDatos", () => {
  it("filtra por texto, subcadena y sin distinguir mayusculas", async () => {
    const wrapper = montar();
    expect(filasCuerpo(wrapper)).toHaveLength(10);

    await wrapper.find('[data-testid="tabladatos-filtro"]').setValue("db2001");
    await flushPromises();

    const filas = filasCuerpo(wrapper);
    expect(filas).toHaveLength(1);
    expect(primeraCelda(filas[0])).toBe("DB2001_EA");
    expect(wrapper.text()).toContain("1 de 28 filas");
  });

  it("filtra por tipo desde el Select", async () => {
    const wrapper = montar();
    await abrirSelect(wrapper, "tabladatos-tipo-trigger");

    const opcion = document.querySelector('[data-testid="tabladatos-tipo-DB"]');
    expect(opcion).not.toBeNull();
    clickEn(opcion);
    await flushPromises();

    // 18 filas DB, paginadas de 10 en 10: la pagina 1 muestra 10.
    const filas = filasCuerpo(wrapper);
    expect(filas).toHaveLength(10);
    for (const fila of filas) {
      // La segunda celda es la columna "tipo": todas DB.
      expect(fila.findAll('[data-slot="table-cell"]')[1].text()).toBe("DB");
    }
    expect(wrapper.text()).toContain("18 de 28 filas");
  });

  it("no pinta el Select de tipo cuando no llega la prop", () => {
    const wrapper = montar({ tipos: null });
    expect(wrapper.find('[data-testid="tabladatos-tipo-trigger"]').exists()).toBe(false);
  });

  it("ordena asc y desc desde el menu de la cabecera", async () => {
    const wrapper = montar();

    // La columna "numero" es la tercera cabecera.
    let items = await abrirMenu(wrapper, '[data-testid="tabladatos-cabecera"]', 2);
    expect(items.map((i) => i.textContent.trim())).toEqual(["Asc", "Desc", "Ocultar"]);
    clickEn(items[1]); // Desc
    await flushPromises();

    // Desc por numero: la mayor es _borrar (59998).
    let filas = filasCuerpo(wrapper);
    expect(primeraCelda(filas[0])).toBe("_borrar");

    items = await abrirMenu(wrapper, '[data-testid="tabladatos-cabecera"]', 2);
    clickEn(items[0]); // Asc
    await flushPromises();

    filas = filasCuerpo(wrapper);
    expect(primeraCelda(filas[0])).toBe("Documentacion");
  });

  it("oculta una columna desde Columnas y ajusta el colspan", async () => {
    const wrapper = montar();

    await abrirMenu(wrapper, '[data-testid="tabladatos-boton-columnas"]');
    const checkboxes = Array.from(document.querySelectorAll('[role="menuitemcheckbox"]'));
    expect(checkboxes.map((i) => i.textContent.trim())).toEqual([
      "Nombre",
      "Tipo",
      "Número",
      "Ruta",
    ]);
    clickEn(checkboxes[1]); // Tipo
    await flushPromises();

    // La cabecera deja de pintar "Tipo": 3 columnas visibles.
    expect(wrapper.findAll('[data-slot="table-head"]')).toHaveLength(3);
    expect(wrapper.findAll('[data-slot="table-head"]')[1].text()).toContain("Número");

    // Sin resultados: el colspan cuenta solo las columnas visibles.
    await wrapper.find('[data-testid="tabladatos-filtro"]').setValue("zzz-inexistente");
    await flushPromises();

    expect(wrapper.text()).toContain("Sin resultados.");
    expect(wrapper.find('[data-slot="table-cell"]').attributes("colspan")).toBe("3");
  });

  it("pagina con los cuatro botones, los numeros de pagina y el contador", async () => {
    const wrapper = montar();
    expect(wrapper.text()).toContain("Página 1 de 3");

    // El primitivo pinta un boton por pagina: 1, 2 y 3; la activa lleva aria-current.
    const numeros = wrapper.findAll('[data-slot="pagination-item"]');
    expect(numeros.map((numero) => numero.text())).toEqual(["1", "2", "3"]);
    const activa = () =>
      wrapper.find('[data-slot="pagination-item"][aria-current="page"]').text();
    expect(activa()).toBe("1");

    // En la primera pagina, primera y anterior quedan deshabilitadas.
    expect(
      wrapper.find('[data-testid="tabladatos-pagina-primera"]').attributes("disabled"),
    ).toBe("");
    expect(
      wrapper.find('[data-testid="tabladatos-pagina-anterior"]').attributes("disabled"),
    ).toBe("");

    const primera = filasCuerpo(wrapper)[0].text();

    await wrapper.find('[data-testid="tabladatos-pagina-siguiente"]').trigger("click");
    await flushPromises();
    expect(wrapper.text()).toContain("Página 2 de 3");
    expect(filasCuerpo(wrapper)[0].text()).not.toBe(primera);
    expect(activa()).toBe("2");

    await wrapper.find('[data-testid="tabladatos-pagina-ultima"]').trigger("click");
    await flushPromises();
    expect(wrapper.text()).toContain("Página 3 de 3");
    expect(filasCuerpo(wrapper)).toHaveLength(8); // 28 filas, tamano 10

    // En la ultima, ultima y siguiente quedan deshabilitadas y el click no mueve.
    expect(
      wrapper.find('[data-testid="tabladatos-pagina-ultima"]').attributes("disabled"),
    ).toBe("");
    await wrapper.find('[data-testid="tabladatos-pagina-ultima"]').trigger("click");
    await flushPromises();
    expect(wrapper.text()).toContain("Página 3 de 3");

    await wrapper.find('[data-testid="tabladatos-pagina-anterior"]').trigger("click");
    await flushPromises();
    expect(wrapper.text()).toContain("Página 2 de 3");

    await wrapper.find('[data-testid="tabladatos-pagina-primera"]').trigger("click");
    await flushPromises();
    expect(wrapper.text()).toContain("Página 1 de 3");
    expect(filasCuerpo(wrapper)[0].text()).toBe(primera);
  });

  it("salta a una pagina concreta pulsando su numero", async () => {
    const wrapper = montar();
    const primera = filasCuerpo(wrapper)[0].text();

    await wrapper.findAll('[data-slot="pagination-item"]')[1].trigger("click");
    await flushPromises();

    expect(wrapper.text()).toContain("Página 2 de 3");
    expect(filasCuerpo(wrapper)[0].text()).not.toBe(primera);
  });

  it("cambia el tamano de pagina", async () => {
    const wrapper = montar();
    expect(filasCuerpo(wrapper)).toHaveLength(10);

    await abrirSelect(wrapper, "tabladatos-tamano-trigger");
    const opcion = document.querySelector('[data-testid="tabladatos-tamano-20"]');
    expect(opcion).not.toBeNull();
    clickEn(opcion);
    await flushPromises();

    expect(filasCuerpo(wrapper)).toHaveLength(20);
    expect(wrapper.text()).toContain("Página 1 de 2");

    // El paginador se recalcula con el nuevo tamano: 2 paginas.
    expect(
      wrapper.findAll('[data-slot="pagination-item"]').map((numero) => numero.text()),
    ).toEqual(["1", "2"]);
  });

  it("sale Sin resultados. cuando el filtro no deja filas", async () => {
    const wrapper = montar();
    await wrapper.find('[data-testid="tabladatos-filtro"]').setValue("nada-existe");
    await flushPromises();

    // TableEmpty pinta su propia fila: una fila, con el aviso dentro.
    const filas = filasCuerpo(wrapper);
    expect(filas).toHaveLength(1);
    expect(filas[0].text()).toContain("Sin resultados.");
    expect(wrapper.text()).toContain("0 de 28 filas");
  });
});