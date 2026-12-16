/**
 * Guard: medidas arbitrarias en vistas y componentes propios (todo `src/`
 * excepto `src/components/ui/` y los tests).
 *
 * Prohibe dos cosas, porque ninguna escala con los tokens del tema:
 *
 * - una clase utilitaria con valor arbitrario con unidad: cualquier `[..]`
 *   con un numero y una unidad (`px`, `rem`, `em`, `vh`, `vw`, `ch`, `%`,
 *   `pt`) dentro de un atributo `class`/`:class`, por ejemplo `text-[10px]`
 *   o `min-h-[14rem]`. Se usan las escalas de Tailwind (`p-2`, `w-64`,
 *   `text-xs`, `min-h-56`).
 * - un `style` inline con valores en pixeles (`prop: "Npx"` en un objeto
 *   `:style`, con la clave entrecomillada o sin comillas): la medida vive
 *   en el codigo, fuera de los tokens.
 *
 * Los valores arbitrarios sin unidad (`data-[state=on]`,
 * `group-data-[collapsible=icon]`) no son medidas: no fallan.
 *
 * Las excepciones son las de `nucleo/vistas/EditorBloques.vue`: el chip de
 * tipo de bloque (la funcion `estiloTipo` y su `style` inline en pixeles, el
 * color de dominio del tipo, con los valores en pixeles que usa TIA Portal,
 * pendiente de tokens) y el tope de las dos listas del editor,
 * `max-h-[calc(100vh_-_253px)]` (arbol) y `max-h-[calc(100vh_-_281px)]`
 * (tabla): el maximo es el de pantalla, el viewport menos el chrome fijo por
 * encima del bloque; la escala de Tailwind no lleva calc con vh sin
 * corchetes. La excepcion se identifica por un marcador estable (fichero +
 * fragmento unico de codigo, nunca un numero de linea); si apunta a algo que
 * ya no existe, el guard falla.
 */
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join, relative, sep } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";

// El spec vive en `src/__tests__/`, la raiz vigilada es `src/`.
const RAIZ_SRC = fileURLToPath(import.meta.url).replace(
  /[/\\]__tests__[/\\][^/\\]*\.spec\.js$/,
  "",
);

/** Excepciones de medidas arbitrarias: marcador estable + motivo. */
const EXCEPCIONES = [
  {
    fichero: join("nucleo", "vistas", "EditorBloques.vue"),
    marcador: "COLORES_TIPO",
    motivo:
      "chip de tipo de bloque (estiloTipo): color de dominio del tipo, con los " +
      "valores en pixeles de TIA Portal, pendiente de tokens",
  },
  {
    fichero: join("nucleo", "vistas", "EditorBloques.vue"),
    marcador: "max-h-[calc(100vh_-_253px)]",
    motivo:
      "tope de la lista del arbol: el maximo es el de pantalla, el viewport " +
      "menos el chrome fijo por encima del bloque (253px medidos en el " +
      "navegador); la escala de Tailwind no lleva calc con vh sin corchetes",
  },
  {
    fichero: join("nucleo", "vistas", "EditorBloques.vue"),
    marcador: "max-h-[calc(100vh_-_281px)]",
    motivo:
      "tope de la tabla de edicion: mismo criterio que la lista del arbol, " +
      "con el chrome propio de su Card (281px medidos en el navegador)",
  },
];

/** Un atributo `class`/`:class` (comillas dobles o simples, multi-linea). */
const ATRIBUTO_CLASE = /(?::?class)\s*=\s*("[^"]*"|'[^']*')/g;

/** Una unidad de medida al final de un valor arbitrario. */
const UNIDAD = /\[[^\]]*\d(?:px|rem|em|vh|vw|ch|pt)\]|\d%]/;

/**
 * Un valor de `style` inline en pixeles: `prop: "Npx"`, con la clave
 * entrecomillada o no (el estilo de objeto JS normal).
 *
 * El valor puede ser una cadena literal (`"16px"`) o una expresion que
 * acaba en un literal con px (`nodo.profundidad * 16 + 4 + 'px'`): las dos
 * son medidas fuera de los tokens.
 */
const STYLE_PX =
  /["']?[A-Za-z-]+["']?\s*:\s*(?:["'][^"']*\dpx["']|[^,;\n]*?\d\s*\+\s*["']px["'])/g;

/** Las apariciones de `prop: "Npx"` en una fuente: la deteccion del guard
 * sobre el regex, separada del barrido de ficheros para poder testearla. */
export function medirEstiloPx(fuente) {
  return [...fuente.matchAll(STYLE_PX)];
}

/** Todos los .vue bajo src/ (recursivo). */
function ficherosVue(dir = RAIZ_SRC) {
  const salida = [];
  for (const nombre of readdirSync(dir)) {
    const ruta = join(dir, nombre);
    if (statSync(ruta).isDirectory()) salida.push(...ficherosVue(ruta));
    else if (nombre.endsWith(".vue")) salida.push(ruta);
  }
  return salida;
}

/** La linea (1-based) donde empieza un offset dentro de `fuente`. */
function lineaDe(fuente, offset) {
  return fuente.slice(0, offset).split("\n").length;
}

/**
 * Las medidas de un fichero: `null` si no hay, la lista de fallos si los
 * hay, o un fallo unico por cada excepcion obsoleta si el fichero es
 * excepcion y algun marcador deja de existir.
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
    return null;
  }
  const problemas = [];
  for (const m of fuente.matchAll(ATRIBUTO_CLASE)) {
    if (UNIDAD.test(m[1])) {
      problemas.push(
        `${rutaRel}:${lineaDe(fuente, m.index)}: clase con medida arbitraria con unidad`,
      );
    }
  }
  for (const m of medirEstiloPx(fuente)) {
    problemas.push(
      `${rutaRel}:${lineaDe(fuente, m.index)}: style inline con valores en pixeles`,
    );
  }
  return problemas.length ? problemas : null;
}

describe("guard de medidas arbitrarias fuera de src/components/ui/", () => {
  it("no deja clases con [..] y unidad ni style inline en px fuera de la excepcion", () => {
    const problemas = [];
    for (const ruta of ficherosVue()) {
      const rel = relative(RAIZ_SRC, ruta).split(sep).join("/");
      if (rel.startsWith("components/ui/") || rel.includes("__tests__/")) continue;
      const fuente = readFileSync(ruta, "utf8");
      const medidas = medir(rel, fuente);
      if (medidas) problemas.push(...medidas);
    }
    expect(problemas).toEqual([]);
  });
});

describe("medirEstiloPx", () => {
  it("detecta el valor en px con la clave entrecomillada o sin comillas", () => {
    // Clave entrecomillada: comillas dobles o simples.
    expect(medirEstiloPx('{ "padding-left": "16px" }')).toHaveLength(1);
    expect(medirEstiloPx("{ 'padding-left': '16px' }")).toHaveLength(1);
    // Clave sin comillas: el estilo de objeto JS normal.
    expect(medirEstiloPx('paddingLeft: "16px"')).toHaveLength(1);
    expect(medirEstiloPx("paddingLeft: '16px'")).toHaveLength(1);
    // Valor expresion que acaba en un literal con px: la medida tambien
    // vive en el codigo, fuera de los tokens.
    expect(medirEstiloPx("paddingLeft: 16 + 4 + 'px'")).toHaveLength(1);
    expect(medirEstiloPx("paddingLeft: nodo.profundidad * 16 + 4 + 'px'")).toHaveLength(1);
    // Lo que no es un valor literal en px no falla: la sangria del arbol
    // con el token de espaciado, o un numero sin unidad.
    expect(medirEstiloPx("paddingLeft: `calc(var(--spacing) * 5)`")).toHaveLength(0);
    expect(medirEstiloPx("padding-left: 16px")).toHaveLength(0);
  });
});

// Ejemplo que este guard detectaria (no esta en ningun fichero de src/):
// un div con una clase de fuente arbitraria en pixeles (text- con corchetes
// y valor en px) o una altura minima arbitraria en rem (min-h-[14rem]).
// Fallo: `.../X.vue:NN: clase con medida arbitraria con unidad`
