import { flushPromises, mount } from "@vue/test-utils";
import { afterEach, describe, expect, it } from "vitest";
import DialogoConfirmacion from "../componentes/DialogoConfirmacion.vue";

let wrapper;

/**
 * Monta el dialogo con las props indicadas y deja el portal pintado: el
 * primitivo teletransporta el contenido a `document.body` en un tick.
 */
async function montar(props = {}) {
  wrapper = mount(DialogoConfirmacion, {
    props: { abierto: true, texto: "Texto de prueba", prefijo: "prueba", ...props },
  });
  await flushPromises();
  return wrapper;
}

/** El contenido esta teleportado a `document.body`: los testids se buscan ahi. */
function enDoc(testid) {
  return document.body.querySelector(`[data-testid="${testid}"]`);
}

/** Dispara Escape en la ventana. */
function escape() {
  window.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape" }));
}

afterEach(() => {
  // Unmountar drena la limpieza de foco de reka mientras el entorno vive;
  // con el wrapper vivo el teardown del entorno lanza `Element is not
  // defined` en la cadena de cleanup de `FocusScope`.
  wrapper?.unmount();
  wrapper = undefined;
});

describe("DialogoConfirmacion", () => {
  it("pinta el texto", async () => {
    await montar();
    expect(enDoc("prueba-confirmar-texto").textContent).toBe("Texto de prueba");
  });

  it("cerrado no pinta nada", async () => {
    await montar({ abierto: false });
    expect(enDoc("prueba-confirmar-fondo")).toBeNull();
    expect(enDoc("prueba-confirmar-dialogo")).toBeNull();
    expect(enDoc("prueba-confirmar-texto")).toBeNull();
  });

  it("tiene el rol de dialogo y el aria-modal", async () => {
    await montar();
    const dialogo = enDoc("prueba-confirmar-dialogo");
    expect(dialogo.getAttribute("role")).toBe("dialog");
    expect(dialogo.getAttribute("aria-modal")).toBe("true");
  });

  it("el boton si emite confirmar y no emite cancelar", async () => {
    await montar();
    enDoc("prueba-confirmar-si").click();
    await flushPromises();
    expect(wrapper.emitted("confirmar")).toHaveLength(1);
    expect(wrapper.emitted("cancelar")).toBeUndefined();
  });

  it("el boton cancelar emite cancelar y no emite confirmar", async () => {
    await montar();
    enDoc("prueba-confirmar-no").click();
    await flushPromises();
    expect(wrapper.emitted("cancelar")).toHaveLength(1);
    expect(wrapper.emitted("confirmar")).toBeUndefined();
  });

  it("el click en el fondo no cierra (contrato del primitivo)", async () => {
    await montar();
    enDoc("prueba-confirmar-fondo").click();
    await flushPromises();
    expect(wrapper.emitted("cancelar")).toBeUndefined();
    expect(enDoc("prueba-confirmar-dialogo")).not.toBeNull();
  });

  it("el click dentro del dialogo no emite cancelar", async () => {
    await montar();
    enDoc("prueba-confirmar-dialogo").click();
    await flushPromises();
    expect(wrapper.emitted("cancelar")).toBeUndefined();
  });

  it("Escape emite cancelar", async () => {
    await montar();
    escape();
    await flushPromises();
    expect(wrapper.emitted("cancelar")).toHaveLength(1);
  });

  it("Escape con abierto=false no emite", async () => {
    await montar({ abierto: false });
    escape();
    await flushPromises();
    expect(wrapper.emitted("cancelar")).toBeUndefined();
  });
});
