/**
 * Guard: tokens semanticos en vez de clases de color de dominio.
 *
 * Prohibe, en todo `.vue` y `.js` de `src/` (excepto `src/components/ui/`
 * y los tests), una clase utilitaria de color de dominio con numero:
 * `bg-`, `text-`, `border-` o `ring-` con red|green|amber|blue|yellow|
 * orange|emerald|slate|gray|zinc y tono (50..900). Todos los estados de la
 * app salen de los tokens semanticos del tema (`style.css`): success,
 * warning, destructive-texto, primary-texto y muted-foreground.
 *
 * Excepciones documentadas:
 * - `green-500`: el token propio del proyecto (`--color-green-500` en
 *   `style.css`), el punto de estado del PLC en `Plc.vue` y el icono de
 *   paso hecho en `FaceplateProgreso.vue`.
 * - el chip de tipo de bloque de `EditorBloques.vue` (`COLORES_TIPO`):
 *   colores de dominio de TIA Portal con valores inline, pendiente de
 *   tokens. La excepcion se identifica por un marcador estable (fichero +
 *   fragmento unico, nunca un numero de linea); si apunta a algo que ya no
 *   existe, el guard falla.
 *
 * Ademas comprueba el contrato de los colores de estado:
 * - `DISP_STATUS`, `ENT_STATUS` y `PROC_STATUS` pintan con tokens
 *   semanticos, no con clases cocidas.
 * - `claseDeTransaccion` devuelve las clases semanticas.
 * - `style.css` expone el token de texto primario: en claro repite el
 *   `--primary` de fabrica y en oscuro trae un valor propio (el de fabrica
 *   no pasa AA como texto sobre el card oscuro).
 * - `style.css` expone `--destructive-texto` como color de tema: el
 *   destructivo de fabrica da 3.99:1 sobre el fondo tintado bg-destructive/10
 *   y no pasa AA como texto; el token lo oscurece en claro (text-destructive-texto).
 */
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join, relative, sep } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import { DISP_STATUS } from "../areas/alimentacion/stores/dispositivos.js";
import { ENT_STATUS } from "../areas/alimentacion/stores/entidades.js";
import { PROC_STATUS } from "../areas/alimentacion/stores/procesos.js";
import { claseDeTransaccion } from "../areas/alimentacion/transacciones.js";

// El spec vive en `src/__tests__/`, la raiz vigilada es `src/`.
const RAIZ_SRC = fileURLToPath(import.meta.url).replace(
  /[/\\]__tests__[/\\][^/\\]*\.spec\.js$/,
  "",
);

/**
 * Clase utilitaria de color de dominio con numero. El `(?!\d)` hace que el
 * tono se consuma entero (`green-500` no se matchea como `green-50`).
 */
const COLOR_COCIDO =
  /(?:bg|text|border|ring)-(red|green|amber|blue|yellow|orange|emerald|slate|gray|zinc)-(50|100|200|300|400|500|600|700|800|900)(?!\d)/g;

/** Tokens semanticos de texto admitidos para pintar un estado.
 *  `destructive-texto` va antes que `destructive` para que el token de
 *  texto se consuma entero. El limite `(?![-\w])` corta en el guion: sin
 *  el, `text-destructive-foo` pasaria por `text-destructive`. */
const TOKEN_TEXT =
  /text-(success|warning|primary-texto|muted-foreground|destructive-texto|destructive)(?![-\w])/;

/** Excepciones de color cocido: marcador estable + motivo. */
const EXCEPCIONES = [
  {
    fichero: join("nucleo", "vistas", "EditorBloques.vue"),
    marcador: "COLORES_TIPO",
    motivo:
      "chip de tipo de bloque: colores de dominio de TIA Portal con valores " +
      "inline, pendiente de tokens",
  },
];

/** La linea (1-based) donde empieza un offset dentro de `fuente`. */
function lineaDe(fuente, offset) {
  return fuente.slice(0, offset).split("\n").length;
}

/** Todos los .vue y .js bajo src/ (recursivo, sin __tests__/). */
function ficherosFuente(dir = RAIZ_SRC) {
  const salida = [];
  for (const nombre of readdirSync(dir)) {
    if (nombre === "__tests__") continue;
    const ruta = join(dir, nombre);
    if (statSync(ruta).isDirectory()) salida.push(...ficherosFuente(ruta));
    else if (nombre.endsWith(".vue") || nombre.endsWith(".js")) salida.push(ruta);
  }
  return salida;
}

/**
 * Los colores cocidos de un fichero: `null` si no hay, la lista de fallos si
 * los hay, o un fallo unico por cada excepcion obsoleta si el fichero es
 * excepcion y algun marcador deja de existir. `green-500` es el token del
 * proyecto y no cuenta como fallo.
 */
function medir(rutaRel, fuente) {
  const excepciones = EXCEPCIONES.filter((e) => e.fichero === rutaRel);
  if (excepciones.length) {
    const obsoletas = excepciones.filter((e) => !fuente.includes(e.marcador));
    if (obsoletas.length) {
      return obsoletas.map(
        (e) =>
          `excepcion obsoleta en ${rutaRel} (marcador ${e.marcador}): ` +
          "el fragmento ya no existe; borrarla del guard",
      );
    }
  }
  const problemas = [];
  for (const m of fuente.matchAll(COLOR_COCIDO)) {
    if (m[1] === "green" && m[2] === "500") continue; // token del proyecto
    problemas.push(`${rutaRel}:${lineaDe(fuente, m.index)}: ${m[0]}`);
  }
  return problemas.length ? problemas : null;
}

/** El bloque `:root` o `.dark` del CSS, o `null`. */
function bloqueCss(css, selector) {
  const m = css.match(new RegExp(`${selector.replace(".", "\\.")}\\s*\\{([^}]*)\\}`));
  return m ? m[1] : null;
}

/** El valor de una variable dentro de un bloque de CSS. */
function variableDe(bloque, nombre) {
  const m = bloque.match(new RegExp(`${nombre.replace(/[-]/g, "\\-")}:\\s*([^;]+);`));
  return m ? m[1].trim() : null;
}

describe("guard de colores de dominio cocidos fuera de src/components/ui/", () => {
  it("no deja clases bg-/text-/border-/ring- con color de dominio y numero", () => {
    const problemas = [];
    for (const ruta of ficherosFuente()) {
      const rel = relative(RAIZ_SRC, ruta).split(sep).join("/");
      if (rel.startsWith("components/ui/")) continue;
      const fuente = readFileSync(ruta, "utf8");
      const medidas = medir(rel, fuente);
      if (medidas) problemas.push(...medidas);
    }
    expect(problemas).toEqual([]);
  });
});

describe("los estados del diff pintan con tokens semanticos", () => {
  const ESTADOS = [
    ["DISP_STATUS", DISP_STATUS],
    ["ENT_STATUS", ENT_STATUS],
    ["PROC_STATUS", PROC_STATUS],
  ];

  for (const [nombre, estados] of ESTADOS) {
    it(`${nombre} usa tokens semanticos en todos sus estados`, () => {
      const claves = Object.keys(estados);
      expect(claves.length).toBeGreaterThan(0);
      for (const clave of claves) {
        const { clase } = estados[clave];
        const cocidos = (clase.match(COLOR_COCIDO) || []).filter(
          (m) => !m.endsWith("-green-500"),
        );
        expect(cocidos, `${nombre}.${clave}: ${clase}`).toEqual([]);
        expect(clase).toMatch(TOKEN_TEXT);
      }
    });
  }
});

describe("claseDeTransaccion", () => {
  it("confirma en success, revierte en destructive-texto y el resto en muted", () => {
    expect(claseDeTransaccion("confirmada")).toBe("text-success");
    expect(claseDeTransaccion("revertida")).toBe("text-destructive-texto");
    expect(claseDeTransaccion("pendiente")).toBe("text-muted-foreground");
    expect(claseDeTransaccion("")).toBe("text-muted-foreground");
  });
});

describe("el token de texto primario de style.css", () => {
  const css = readFileSync(join(RAIZ_SRC, "style.css"), "utf8");

  it("esta expuesto como color de tema", () => {
    expect(css).toContain("--color-primary-texto: var(--primary-texto);");
  });

  it("en claro repite el --primary de fabrica y en oscuro trae valor propio", () => {
    const root = bloqueCss(css, ":root");
    const dark = bloqueCss(css, ".dark");
    expect(root).not.toBeNull();
    expect(dark).not.toBeNull();
    const primaryRoot = variableDe(root, "--primary");
    const textoRoot = variableDe(root, "--primary-texto");
    const primaryDark = variableDe(dark, "--primary");
    const textoDark = variableDe(dark, "--primary-texto");
    // En claro el token de texto es el mismo color que ya pasaba AA.
    expect(textoRoot).toBe(primaryRoot);
    // En oscuro el de fabrica no pasa AA como texto: el token se aparta.
    expect(textoDark).not.toBeNull();
    expect(textoDark).not.toBe(primaryDark);
  });
});

describe("el token de texto destructivo de style.css", () => {
  const css = readFileSync(join(RAIZ_SRC, "style.css"), "utf8");

  it("esta expuesto como color de tema para la clase text-destructive-texto", () => {
    expect(css).toContain("--color-destructive-texto: var(--destructive-texto);");
  });

  it("en claro se oscurece respecto al de fabrica y en oscuro lo repite", () => {
    const root = bloqueCss(css, ":root");
    const dark = bloqueCss(css, ".dark");
    expect(root).not.toBeNull();
    expect(dark).not.toBeNull();
    // Claro: el de fabrica da 3.99:1 sobre el tinte bg-destructive/10 y no
    // pasa AA como texto; el token se oscurece (4.70:1).
    expect(variableDe(root, "--destructive-texto")).not.toBe(variableDe(root, "--destructive"));
    // Oscuro: el de fabrica ya pasa AA (5.46:1), el token repite su valor.
    expect(variableDe(dark, "--destructive-texto")).toBe(variableDe(dark, "--destructive"));
  });
});
