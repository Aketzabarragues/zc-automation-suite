import { readFileSync, readdirSync } from "node:fs";
import { dirname, extname, join, relative, sep } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";

/**
 * Guard de los tokens de color: falla si un color suelto aparece fuera de
 * `src/assets/tokens.css`, la unica fuente de verdad.
 *
 * Comprueba el contenido real de los `.vue`, `.js` y `.css` de `src/`
 * (leidos del disco) y rechaza:
 * - clases de paleta cruda de Tailwind: `bg-red-600`, `text-white`,
 *   `border-amber-200`... (los prefijos `shadow`, `to`, `via` solo caen con
 *   un color de paleta: `shadow-sm`/`shadow-lg`/`shadow-none` no son color;
 *   `text-accent`, `border-line`, `bg-surface-raised` son tokens y no caen);
 * - literales hex de 3, 4, 6 u 8 digitos (salvo las referencias numericas
 *   de entidad `&#128187;`);
 * - llamadas de color: `rgb(`, `rgba(`, `hsl(`, `oklch(`...
 */

const RAIZ_SRC = join(dirname(fileURLToPath(import.meta.url)), "..");

/**
 * Excepciones, con su motivo (la lista se mantiene corta a proposito):
 * - `assets/tokens.css`: la fuente de verdad de los colores; los literales
 *   son su contenido.
 * - `nucleo/demo.js`: datos del modo demo (`?demo=1`), no codigo de
 *   componentes.
 * - `__tests__/`: los specs llevan cadenas de ejemplo; este guard se
 *   comprueba asi mismo.
 */
function esExcepcion(rutaRelativa) {
  const partes = rutaRelativa.split(sep);
  if (partes.includes("__tests__")) return true;
  return (
    rutaRelativa === "assets/tokens.css" || rutaRelativa === "nucleo/demo.js"
  );
}

/** Recoge en `salida` los `.vue`, `.js` y `.css` bajo `dir`, en silencio. */
function listarFicheros(dir, salida) {
  for (const entrada of readdirSync(dir, { withFileTypes: true })) {
    const ruta = join(dir, entrada.name);
    if (entrada.isDirectory()) {
      listarFicheros(ruta, salida);
    } else if ([".vue", ".js", ".css"].includes(extname(entrada.name))) {
      salida.push(ruta);
    }
  }
}

/** Un color suelto es `{archivo, linea, patron, texto}`. */
function buscarColores(ruta, texto) {
  const hallazgos = [];
  const lineas = texto.split("\n");

  /**
   * Prefijos de utilidad de color + paleta cruda de Tailwind. `white` y
   * `black` van aqui, no como prefijo: `bg-white`, `text-black`.
   */
  const reClase = new RegExp(
    "(?<![a-z0-9-])" +
      "(?:bg|text|border|ring|fill|stroke|divide|outline|shadow|from|via|to|decoration|accent|caret|placeholder)-" +
      "(red|green|amber|yellow|orange|blue|gray|slate|zinc|neutral|stone|sky|indigo|violet|purple|pink|rose|teal|cyan|emerald|lime|fuchsia|white|black)" +
      "(?![a-z0-9])",
    "gi",
  );
  /** Hex de 3-8 digitos, sin la `&#...;` de las entidades de caracter. */
  const reHex = /(?<!&#)#[0-9a-fA-F]{3,8}(?![0-9a-fA-F;])/g;
  const reFuncion = /\b(?:rgb|rgba|hsl|hsla|oklch|hwb|lab|lch)\s*\(/g;

  for (const re of [reClase, reHex, reFuncion]) {
    re.lastIndex = 0;
    for (let n = 0; n < lineas.length; n++) {
      const linea = lineas[n];
      let m;
      while ((m = re.exec(linea)) !== null) {
        if (m.index === re.lastIndex) re.lastIndex++;
        hallazgos.push({
          archivo: relative(RAIZ_SRC, ruta),
          linea: n + 1,
          patron: m[0],
          texto: linea.trim(),
        });
      }
    }
  }
  return hallazgos;
}

describe("Guard de tokens de color", () => {
  it("ningun color suelto fuera de tokens.css", () => {
    const ficheros = [];
    listarFicheros(RAIZ_SRC, ficheros);
    const hallazgos = ficheros
      .filter((ruta) => !esExcepcion(relative(RAIZ_SRC, ruta)))
      .flatMap((ruta) => buscarColores(ruta, readFileSync(ruta, "utf8")));

    expect(
      hallazgos,
      hallazgos
        .map((h) => `${h.archivo}:${h.linea} ${h.patron} -> ${h.texto}`)
        .join("\n"),
    ).toEqual([]);
  });
});
