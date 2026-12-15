import { flushPromises } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { arrancarEventos, crearClienteEventos } from "../eventos.js";
import { useLogsStore } from "../stores/logs.js";

/** Fuente de eventos falsa, con la misma interfaz que un EventSource. */
function fuenteFalsa() {
  return {
    onopen: null,
    onmessage: null,
    onerror: null,
    cerrada: false,
    close() {
      this.cerrada = true;
    },
  };
}

describe("cliente de eventos", () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("entrega los eventos que llegan", () => {
    const fuentes = [];
    const eventos = [];
    const cliente = crearClienteEventos({
      crearFuente: () => {
        const fuente = fuenteFalsa();
        fuentes.push(fuente);
        return fuente;
      },
      onEvento: (evento) => eventos.push(evento),
    });

    cliente.abrir();
    expect(fuentes).toHaveLength(1);

    fuentes[0].onmessage({
      data: JSON.stringify({ type: "log", nivel: "info", mensaje: "hola" }),
    });
    expect(eventos).toHaveLength(1);
    expect(eventos[0].mensaje).toBe("hola");
  });

  it("ignora lo que no es JSON", () => {
    const fuentes = [];
    const eventos = [];
    const cliente = crearClienteEventos({
      crearFuente: () => {
        const fuente = fuenteFalsa();
        fuentes.push(fuente);
        return fuente;
      },
      onEvento: (evento) => eventos.push(evento),
    });

    cliente.abrir();
    fuentes[0].onmessage({ data: "esto no es json" });
    expect(eventos).toHaveLength(0);
  });

  it("avisa del estado de la conexion", () => {
    const fuentes = [];
    const estados = [];
    const cliente = crearClienteEventos({
      crearFuente: () => {
        const fuente = fuenteFalsa();
        fuentes.push(fuente);
        return fuente;
      },
      onEstado: (estado) => estados.push(estado.estado),
    });

    cliente.abrir();
    fuentes[0].onopen();
    expect(estados).toContain("conectado");
  });

  it("reconecta solo cuando se cae", () => {
    const fuentes = [];
    const estados = [];
    const cliente = crearClienteEventos({
      crearFuente: () => {
        const fuente = fuenteFalsa();
        fuentes.push(fuente);
        return fuente;
      },
      onEstado: (estado) => estados.push(estado.estado),
      esperaMinima: 1000,
      esperaMaxima: 4000,
    });

    cliente.abrir();
    fuentes[0].onerror(new Error("se ha caido"));
    expect(estados).toContain("reconectando");
    expect(fuentes[0].cerrada).toBe(true);
    expect(fuentes).toHaveLength(1);

    vi.advanceTimersByTime(1000);
    expect(fuentes).toHaveLength(2);
  });

  it("espera cada vez mas entre reintentos", () => {
    const fuentes = [];
    const cliente = crearClienteEventos({
      crearFuente: () => {
        const fuente = fuenteFalsa();
        fuentes.push(fuente);
        return fuente;
      },
      esperaMinima: 1000,
      esperaMaxima: 4000,
    });

    cliente.abrir();
    fuentes[0].onerror();
    vi.advanceTimersByTime(1000);
    expect(fuentes).toHaveLength(2);

    fuentes[1].onerror();
    vi.advanceTimersByTime(1000);
    expect(fuentes).toHaveLength(2);

    vi.advanceTimersByTime(1000);
    expect(fuentes).toHaveLength(3);
  });

  it("cerrar deja de reconectar", () => {
    const fuentes = [];
    const cliente = crearClienteEventos({
      crearFuente: () => {
        const fuente = fuenteFalsa();
        fuentes.push(fuente);
        return fuente;
      },
    });

    cliente.abrir();
    cliente.cerrar();
    vi.advanceTimersByTime(10000);
    expect(fuentes).toHaveLength(1);
  });

  it("si el estado inicial falla, la consola guarda un aviso", async () => {
    setActivePinia(createPinia());
    global.fetch = vi.fn(() => Promise.reject(new Error("backend caido")));

    const cliente = arrancarEventos();
    await flushPromises();
    cliente.cerrar();

    // Sin esto, un fallo inicial de `estado()` pasaria desapercibido.
    const avisos = useLogsStore().mensajes.filter((mensaje) => mensaje.nivel === "warning");
    expect(avisos).toHaveLength(1);
    expect(avisos[0].mensaje).toContain("El backend no responde");
    expect(avisos[0].detalle).toContain("backend caido");
  });

  it("el corte del stream deja un aviso de hueco de logs, sin repetirse", async () => {
    setActivePinia(createPinia());
    const eventSourceOriginal = global.EventSource;
    const fuentes = [];
    global.EventSource = class {
      constructor() {
        this.onopen = null;
        this.onmessage = null;
        this.onerror = null;
        fuentes.push(this);
      }
      close() {}
    };
    global.fetch = vi.fn(() =>
      Promise.resolve({ ok: true, json: () => Promise.resolve({}) }),
    );

    try {
      const cliente = arrancarEventos();
      await flushPromises();
      expect(fuentes).toHaveLength(1);

      const avisosDeCorte = () =>
        useLogsStore().mensajes.filter((mensaje) =>
          mensaje.mensaje.includes("los logs emitidos durante el corte"),
        );

      // Primer corte: un aviso de que los logs del hueco se pierden.
      fuentes[0].onerror(new Error("corte"));
      expect(avisosDeCorte()).toHaveLength(1);
      expect(avisosDeCorte()[0].nivel).toBe("warning");

      // Reconecta y vuelve a caerse sin conectar en medio: no se repite.
      vi.advanceTimersByTime(1000);
      expect(fuentes).toHaveLength(2);
      fuentes[1].onerror(new Error("corte de nuevo"));
      expect(avisosDeCorte()).toHaveLength(1);

      // Tras reconectar, un corte nuevo vuelve a avisar.
      vi.advanceTimersByTime(2000);
      expect(fuentes).toHaveLength(3);
      fuentes[2].onopen();
      fuentes[2].onerror(new Error("otro corte"));
      expect(avisosDeCorte()).toHaveLength(2);
      cliente.cerrar();
    } finally {
      global.EventSource = eventSourceOriginal;
    }
  });
});
