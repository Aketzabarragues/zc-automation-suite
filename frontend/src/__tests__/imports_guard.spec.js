/**
 * Guard: imports de CSS de paquetes en node_modules (todo `src/`).
 *
 * Un `@import` cuyo especificador no empieza por `./` ni `../` y no es
 * `tailwindcss` apunta a un paquete de node_modules. En Windows eso rompia
 * el arranque: `@tailwindcss/vite` resuelve los imports de CSS con
 * `enhanced-resolve` sin la condicion `style`, y `shadcn-vue` solo exporta
 * su CSS con esa condicion (`Can't resolve 'shadcn-vue/tailwind.css'`).
 *
 * Regla: los CSS de paquetes se vendorizan en `src/assets/` (copiar el
 * fichero y referenciarlo con ruta local); el unico import de paquete
 * permitido es `tailwindcss`.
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

/** Unico import de CSS de paquete permitido. */
const PERMITIDOS = new Set(["tailwindcss"]);

/** `@import` con su especificador (comillas simples o dobles). */
const IMPORT = /@import\s+(?:url\(\s*)?['"]([^'"]+)['"]/g;

/** Todos los .css bajo src/ (recursivo). */
function ficherosCss(dir = RAIZ_SRC) {
  const salida = [];
  for (const nombre of readdirSync(dir)) {
    const ruta = join(dir, nombre);
    if (statSync(ruta).isDirectory()) salida.push(...ficherosCss(ruta));
    else if (nombre.endsWith(".css")) salida.push(ruta);
  }
  return salida;
}

describe("guard de imports de CSS de paquetes fuera de src/assets/", () => {
  it("no deja @import que apunten a un paquete de node_modules", () => {
    const problemas = [];
    for (const ruta of ficherosCss()) {
      const rel = relative(RAIZ_SRC, ruta).split(sep).join("/");
      const lineas = readFileSync(ruta, "utf8").split("\n");
      lineas.forEach((linea, i) => {
        for (const m of linea.matchAll(IMPORT)) {
          const espec = m[1];
          if (espec.startsWith("./") || espec.startsWith("../") || PERMITIDOS.has(espec)) continue;
          problemas.push(
            `${rel}:${i + 1}: @import "${espec}" apunta a un paquete de node_modules; ` +
              "eso rompio el arranque en Windows (@tailwindcss/vite resuelve los imports de CSS " +
              "con enhanced-resolve sin la condicion style, y shadcn-vue solo exporta su CSS con " +
              `esa condicion); vendorizar el CSS en src/assets/ y referenciarlo con ruta local`,
          );
        }
      });
    }
    expect(problemas).toEqual([]);
  });
});

// Ejemplo que este guard detectaria (no esta en ningun fichero de src/):
//   @import "shadcn-vue/tailwind.css";
// Fallo: `src/style.css:NN: @import "shadcn-vue/tailwind.css" apunta a un paquete de node_modules; ...`
