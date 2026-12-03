/**
 * Guard: medidas arbitrarias en px en vistas y componentes propios
 * (todo `src/` excepto `src/components/ui/` y los tests).
 *
 * Busca clases utilitarias con valor arbitrario en px, por ejemplo un alto
 * o una fuente con valor en `px` dentro de corchetes. El px arbitrario no
 * escala con los tokens del tema: se usan las escalas de Tailwind (p-2,
 * w-64, text-xs) o unidades relativas (`rem`, `%`, `vh`); un minimo de alto
 * en `rem` dentro de corchetes no es un fallo.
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

/** Prefijos de utilidad vigilados, seguidos de `[NUMpx]`. */
const MEDIDA_PX = /\b(?:min-w|min-h|max-w|h|w|text|p|m|gap|top|left)-\[\d+px\]/;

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

describe("guard de medidas arbitrarias en px fuera de src/components/ui/", () => {
  it("no deja medidas en px arbitrarias en vistas y componentes propios", () => {
    const problemas = [];
    for (const ruta of ficherosVue()) {
      const rel = relative(RAIZ_SRC, ruta).split(sep).join("/");
      if (rel.startsWith("components/ui/") || rel.includes("__tests__/")) continue;
      const lineas = readFileSync(ruta, "utf8").split("\n");
      lineas.forEach((linea, i) => {
        if (MEDIDA_PX.test(linea)) {
          problemas.push(`${rel}:${i + 1}: ${MEDIDA_PX.exec(linea)[0]} (medida arbitraria en px)`);
        }
      });
    }
    expect(problemas).toEqual([]);
  });
});

// Ejemplo que este guard detectaria (no esta en ningun fichero de src/):
// un div con la clase de fuente arbitraria de diez pixeles (text- con
// corchetes y valor en px). Fallo: `.../X.vue:NN: <clase> (medida arbitraria en px)`
