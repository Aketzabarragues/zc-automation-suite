/**
 * Guard: imports de CSS de paquetes en node_modules (todo `src/`) y
 * imports de la libreria de iconos prohibida.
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
 *
 * Regla de iconos: la app tiene una sola libreria de iconos, la del
 * registro shadcn-vue `reka-nova` (`@lucide/vue`), que es la que usan los
 * primitivos de `src/components/ui/`. Dos librerias (`lucide-vue-next`
 * tambien) duplican el mismo set de iconos por dos rutas de import, y eso
 * infla el bundle y fragmenta el criterio de nombres. Ningun `.vue` ni
 * `.js` de `src/` puede importar de `lucide-vue-next`.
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

/** `import` de `lucide-vue-next`: con `from`, sin `from`, o multilinea. */
const IMPORT_PROHIBIDO =
  /import\s+(?:[^'"]*?\sfrom\s+)?['"]lucide-vue-next['"]/gs;

/**
 * `import` de `lucide-vue-next` (comillas simples o dobles, con `from` o
 * sin `from`, bloque multilinea incluido). Devuelve `ruta:linea: ...` por
 * cada ocurrencia.
 */
export function problemasLucideVueNext(ruta, contenido) {
  const problemas = [];
  for (const m of contenido.matchAll(IMPORT_PROHIBIDO)) {
    const linea = contenido.slice(0, m.index).split("\n").length;
    problemas.push(
      `${ruta}:${linea}: importa de "lucide-vue-next"; ` +
        'los iconos se importan de "@lucide/vue"',
    );
  }
  return problemas;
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

describe("guard de imports de la libreria de iconos", () => {
  it("ningun .vue ni .js de src/ importa de lucide-vue-next", () => {
    const problemas = [];
    for (const ruta of ficherosFuente()) {
      const rel = relative(RAIZ_SRC, ruta).split(sep).join("/");
      problemas.push(...problemasLucideVueNext(rel, readFileSync(ruta, "utf8")));
    }
    expect(problemas).toEqual([]);
  });
});

describe("problemasLucideVueNext", () => {
  it("detecta los imports prohibidos con comillas dobles, simples y sin from", () => {
    expect(
      problemasLucideVueNext("a.vue", 'import { CpuIcon } from "lucide-vue-next";\n'),
    ).toEqual(['a.vue:1: importa de "lucide-vue-next"; los iconos se importan de "@lucide/vue"']);
    expect(
      problemasLucideVueNext("b.vue", "import { CpuIcon } from 'lucide-vue-next';\n"),
    ).toEqual(['b.vue:1: importa de "lucide-vue-next"; los iconos se importan de "@lucide/vue"']);
    expect(
      problemasLucideVueNext("c.js", 'import "lucide-vue-next";\n'),
    ).toEqual(['c.js:1: importa de "lucide-vue-next"; los iconos se importan de "@lucide/vue"']);
  });

  it("cuenta la linea donde empieza el import multilinea", () => {
    const contenido = 'import {\n  CpuIcon,\n} from "lucide-vue-next";\n';
    expect(
      problemasLucideVueNext("d.vue", contenido),
    ).toEqual(['d.vue:1: importa de "lucide-vue-next"; los iconos se importan de "@lucide/vue"']);
  });

  it("no detecta el import permitido ni menciones sin import", () => {
    expect(
      problemasLucideVueNext(
        "e.vue",
        'import { CpuIcon } from "@lucide/vue";\n// lucide-vue-next se prohibio\n',
      ),
    ).toEqual([]);
  });
});

// Ejemplo que este guard detectaria (no esta en ningun fichero de src/):
//   @import "shadcn-vue/tailwind.css";
// Fallo: `src/style.css:NN: @import "shadcn-vue/tailwind.css" apunta a un paquete de node_modules; ...`

// Otro ejemplo que este guard detectaria (no esta en ningun fichero de src/):
//   import { CpuIcon } from "lucide-vue-next";
// Fallo: `src/nucleo/vistas/Plc.vue:NN: importa de "lucide-vue-next"; los iconos se importan de "@lucide/vue"`
