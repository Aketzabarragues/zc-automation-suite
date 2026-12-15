/**
 * Tests del escenario del modo demo.
 */
import { describe, expect, it } from "vitest";
import { ESCENARIO } from "../demo.js";

describe("demo", () => {
  it("el escenario incluye un log de nivel success", () => {
    const logs = ESCENARIO.filter(({ evento }) => evento.type === "log");
    const exitos = logs.filter(({ evento }) => evento.nivel === "success");

    expect(exitos.length).toBeGreaterThan(0);
    for (const { evento } of exitos) {
      expect(typeof evento.mensaje).toBe("string");
      expect(evento.mensaje.length).toBeGreaterThan(0);
    }
  });

  it("todos los eventos de log llevan nivel y mensaje", () => {
    const logs = ESCENARIO.filter(({ evento }) => evento.type === "log");

    expect(logs.length).toBeGreaterThan(0);
    for (const { evento } of logs) {
      expect(typeof evento.nivel).toBe("string");
      expect(typeof evento.mensaje).toBe("string");
    }
  });
});
