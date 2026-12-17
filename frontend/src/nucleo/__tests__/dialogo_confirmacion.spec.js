import { flushPromises, mount } from "@vue/test-utils";
import { afterEach, describe, expect, it } from "vitest";
import DialogoConfirmacion from "../componentes/DialogoConfirmacion.vue";

/**
 * El contenido del dialogo vive teletransportado en el `body` (lo pone el
 * primitivo `AlertDialog`), asi que los nodos se leen del `document`, no del
 * `wrapper`: en el wrapper no queda nada del dialogo.
 *
 * Los botones del primitivo emiten su evento y ademas cierran el dialogo
 * (el `update:open(false)`), asi que confirmar dispara tambien `cancelar`:
 * el padre lo trata como "cerrar", idempotente.
 */
let attachTo;

/** Monta el dialogo con las props indicadas, enganchado al `body`. */
async function montar(props = {}) {
  attachTo = document.createElement("div");
  document.body.appendChild(attachTo);
  const wrapper = mount(DialogoConfirmacion, {
    props: { abierto: true, texto: "Texto de prueba", prefijo: "prueba", ...props },
    attachTo,
  });
  await flushPromises();
  return wrapper;
}

/** Dispara Escape en la ventana. */
function escape() {
  window.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape" }));
}

afterEach(() => {
  if (attachTo) {
    attachTo.remove();
    attachTo = null;
  }
  // Queda el overlay del primitivo si el wrapper no se desmonto: a limpias.
  document
    .querySelectorAll('[data-slot="alert-dialog-overlay"], [data-testid*="confirmar-"]')
    .forEach((nodo) => nodo.remove());
});

describe("DialogoConfirmacion", () => {
  it("pinta el texto", async () => {
    const wrapper = await montar();
    try {
      expect(
        document.querySelector('[data-testid="prueba-confirmar-texto"]').textContent,
      ).toBe("Texto de prueba");
    } finally {
      wrapper.unmount();
    }
  });

  it("los saltos de linea y los tabuladores del texto se pintan sin perderse", async () => {
    const texto = "Seccion:\n\tAgregar: 1\n\tEliminar: 2";
    const wrapper = await montar({ texto });
    try {
      const nodo = document.querySelector('[data-testid="prueba-confirmar-texto"]');
      // `pre-wrap` preserva tabuladores y partes lineas largas; con
      // `normal` o `pre-line` el navegador colapsa la sangria.
      expect(nodo.classList.contains("whitespace-pre-wrap")).toBe(true);
      expect(nodo.textContent).toBe(texto);
    } finally {
      wrapper.unmount();
    }
  });

  it("cerrado no pinta nada", async () => {
    const wrapper = await montar({ abierto: false });
    try {
      expect(
        document.querySelector('[data-testid="prueba-confirmar-dialogo"]'),
      ).toBeNull();
    } finally {
      wrapper.unmount();
    }
  });

  it("tiene el rol de alerta del primitivo", async () => {
    const wrapper = await montar();
    try {
      const dialogo = document.querySelector('[data-testid="prueba-confirmar-dialogo"]');
      expect(dialogo.getAttribute("role")).toBe("alertdialog");
    } finally {
      wrapper.unmount();
    }
  });

  it("el boton si emite confirmar y cierra", async () => {
    const wrapper = await montar();
    try {
      await document.querySelector('[data-testid="prueba-confirmar-si"]').click();
      await flushPromises();
      expect(wrapper.emitted("confirmar")).toHaveLength(1);
      expect(wrapper.emitted("cancelar")).toHaveLength(1);
    } finally {
      wrapper.unmount();
    }
  });

  it("el boton cancelar emite cancelar", async () => {
    const wrapper = await montar();
    try {
      await document.querySelector('[data-testid="prueba-confirmar-no"]').click();
      await flushPromises();
      expect(wrapper.emitted("cancelar")).toHaveLength(1);
    } finally {
      wrapper.unmount();
    }
  });

  it("el click en el overlay no cierra el dialogo", async () => {
    const wrapper = await montar();
    try {
      const overlay = document.querySelector('[data-slot="alert-dialog-overlay"]');
      expect(overlay).toBeTruthy();
      await overlay.click();
      await flushPromises();
      expect(wrapper.emitted("cancelar")).toBeUndefined();
      expect(
        document.querySelector('[data-testid="prueba-confirmar-dialogo"]'),
      ).toBeTruthy();
    } finally {
      wrapper.unmount();
    }
  });

  it("el click dentro del dialogo no emite cancelar", async () => {
    const wrapper = await montar();
    try {
      await document.querySelector('[data-testid="prueba-confirmar-dialogo"]').click();
      await flushPromises();
      expect(wrapper.emitted("cancelar")).toBeUndefined();
    } finally {
      wrapper.unmount();
    }
  });

  it("Escape emite cancelar", async () => {
    const wrapper = await montar();
    try {
      escape();
      await flushPromises();
      expect(wrapper.emitted("cancelar")).toHaveLength(1);
    } finally {
      wrapper.unmount();
    }
  });

  it("Escape con abierto=false no emite", async () => {
    const wrapper = await montar({ abierto: false });
    try {
      escape();
      await flushPromises();
      expect(wrapper.emitted("cancelar")).toBeUndefined();
    } finally {
      wrapper.unmount();
    }
  });
});
