/**
 * Tests del store de la consola de trazabilidad.
 */
import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it } from "vitest";
import { MAXIMO_MENSAJES, useLogsStore } from "../stores/logs.js";

describe("store de logs", () => {
  let pinia;

  beforeEach(() => {
    pinia = createPinia();
    setActivePinia(pinia);
  });

  it("no crece sin limite: como maximo MAXIMO_MENSAJES lineas", () => {
    const logs = useLogsStore();
    const total = MAXIMO_MENSAJES + 20;
    for (let i = 1; i <= total; i += 1) {
      logs.aplicar({ nivel: "info", mensaje: `m${i}` });
    }

    expect(logs.mensajes).toHaveLength(MAXIMO_MENSAJES);
  });

  it("expulsa las lineas mas antiguas", () => {
    const logs = useLogsStore();
    const total = MAXIMO_MENSAJES + 20;
    for (let i = 1; i <= total; i += 1) {
      logs.aplicar({ nivel: "info", mensaje: `m${i}` });
    }

    // Las 20 primeras se expulsaron; quedan las 20 ultimas.
    expect(logs.mensajes[0].mensaje).toBe(`m${total - MAXIMO_MENSAJES + 1}`);
    expect(logs.mensajes[logs.mensajes.length - 1].mensaje).toBe(`m${total}`);
  });

  it("limpiar vacia la consola", () => {
    const logs = useLogsStore();
    logs.aplicar({ nivel: "info", mensaje: "hola" });
    logs.limpiar();

    expect(logs.mensajes).toHaveLength(0);
  });
});
