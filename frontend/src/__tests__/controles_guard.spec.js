/**
 * Guard: controles nativos en vistas y componentes propios (todo `src/`
 * excepto `src/components/ui/` y los tests).
 *
 * - `button`, `select`, `textarea`: cualquier aparicion es un fallo; se
 *   usan los primitivos de shadcn-vue.
 * - `input`: solo se admite `<input type="file">`, y solo con excepcion
 *   documentada. Las excepciones se identifican por un marcador estable
 *   (fichero + trozo de atributo unico del elemento, nunca por numero de
 *   linea). Si una excepcion apunta a un elemento que ya no existe, el
 *   guard falla (excepcion obsoleta).
 * - `table`: solo se admite la tabla desnuda que exigen los
 *   sub-primitivos de shadcn: el fichero importa de `@/components/ui/table`
 *   y dentro del `<table>` no aparece ningun hijo nativo (`thead`, `tbody`,
 *   `tr`, `th`, `td`); los hijos van por los componentes `TableHeader`,
 *   `TableBody`, `TableRow`, `TableHead`, `TableCell` y `TableEmpty`.
 *
 * Si un dia se necesita otro `<input type="file">`, se anade su excepcion
 * aqui, con su motivo, antes de tocar el template.
 */
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join, relative, sep } from "node:path";
import { fileURLToPath } from "node:url";
import { compile } from "@vue/compiler-dom";
import { parse } from "@vue/compiler-sfc";
import { describe, expect, it } from "vitest";

// El spec vive en `src/__tests__/`, la raiz vigilada es `src/`.
const RAIZ_SRC = fileURLToPath(import.meta.url).replace(
  /[/\\]__tests__[/\\][^/\\]*\.spec\.js$/,
  "",
);

/** Excepciones del `<input type="file">`: marcador estable + motivo. */
const EXCEPCIONES_INPUT = [
  {
    fichero: join("areas", "alimentacion", "vistas", "DefinicionProgramacion.vue"),
    marcador: 'data-testid="definicion-fichero"',
    motivo:
      "selector de fichero nativo: el primitivo Input no reenvia `files` ni `accept`, " +
      "y la vista necesita inputFichero.value.files en @change",
  },
];

/** Etiquetas nativas vigiladas y sus hijos nativos de tabla. */
const NATIVOS = new Set(["button", "select", "input", "textarea", "table"]);
const HIJOS_TABLA = new Set(["thead", "tbody", "tr", "th", "td"]);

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

/**
 * Recorre el arbol del template (elementos, ramas v-if y nodos v-for) y
 * llama a `visitar` con cada elemento.
 */
function recorrer(nodo, visitar) {
  if (nodo.type === 9) {
    nodo.branches.forEach((rama) => recorrer(rama, visitar));
    return;
  }
  if (nodo.type === 1) visitar(nodo);
  const hijos = nodo.children ?? [];
  hijos.forEach((hijo) => recorrer(hijo, visitar));
}

/** Todos los descendientes (incluido el propio) que son elementos. */
function elementosDe(nodo) {
  const salida = [];
  recorrer(nodo, (el) => salida.push(el));
  return salida;
}

function valorAtributo(el, nombre) {
  const prop = el.props.find((p) => p.type === 6 && p.name === nombre);
  if (!prop || !prop.value) return "";
  return prop.value.content ?? "";
}

describe("guard de controles nativos fuera de src/components/ui/", () => {
  it("no deja controles nativos ni tablas mal montadas", () => {
    const problemas = [];
    const excepcionesUsadas = new Set();

    for (const ruta of ficherosVue()) {
      const rel = relative(RAIZ_SRC, ruta).split(sep).join("/");
      if (rel.startsWith("components/ui/") || rel.includes("__tests__/")) continue;

      const fuente = readFileSync(ruta, "utf8");
      const { descriptor, errors } = parse(fuente, { filename: ruta });
      expect(errors, `SFC sin parsear: ${rel}`).toEqual([]);
      const { ast } = compile(descriptor.template.content);
      const base = descriptor.template.loc.start.line - 1;
      const linea = (nodo) => base + nodo.loc.start.line;
      const importaTablaShadcn = /@\/components\/ui\/table/.test(fuente);

      for (const el of elementosDe(ast)) {
        if (!NATIVOS.has(el.tag)) continue;
        const donde = `${rel}:${linea(el)} <${el.tag}>`;
        if (el.tag === "table") {
          if (!importaTablaShadcn) {
            problemas.push(
              `${donde}: la tabla no usa los sub-primitivos de shadcn (falta el import de @/components/ui/table)`,
            );
          }
          const nativosDentro = elementosDe(el).filter((h) => HIJOS_TABLA.has(h.tag));
          for (const h of nativosDentro) {
            problemas.push(
              `${rel}:${linea(h)} <${h.tag}>: hijo nativo de tabla dentro del <table> de ${rel}:${linea(el)}; ` +
                "usar TableHeader, TableBody, TableRow, TableHead, TableCell o TableEmpty",
            );
          }
        } else if (el.tag === "input") {
          if (valorAtributo(el, "type") !== "file") {
            problemas.push(`${donde}: input nativo; usar el primitivo Input`);
            continue;
          }
          const excepcion = EXCEPCIONES_INPUT.find(
            (e) => e.fichero === rel && el.loc.source.includes(e.marcador),
          );
          if (!excepcion) {
            problemas.push(`${donde}: <input type="file"> sin excepcion documentada en el guard`);
          } else {
            excepcionesUsadas.add(excepcion);
          }
        } else {
          problemas.push(
            `${donde}: control nativo; usar el primitivo de shadcn-vue (${el.tag[0].toUpperCase()}${el.tag.slice(1)})`,
          );
        }
      }
    }

    for (const excepcion of EXCEPCIONES_INPUT) {
      if (!excepcionesUsadas.has(excepcion)) {
        problemas.push(
          `excepcion obsoleta en ${excepcion.fichero} (marcador ${excepcion.marcador}): ` +
            "el elemento ya no existe; borrarla del guard",
        );
      }
    }

    expect(problemas).toEqual([]);
  });
});

// Ejemplo que este guard detectaria (no esta en ningun fichero de src/):
//   <button class="btn">Pulsa</button>
// Fallo: `areas/.../X.vue:NN <button>: control nativo; usar el primitivo de shadcn-vue (Button)`
