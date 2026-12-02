import { readFileSync, readdirSync } from "node:fs";
import { dirname, extname, join, relative, sep } from "node:path";
import { fileURLToPath } from "node:url";
import { parse as parsePlantilla } from "@vue/compiler-dom";
import { parse as parseSfc } from "@vue/compiler-sfc";
import { describe, expect, it } from "vitest";

/**
 * Guard de controles: falla si un control nativo (`<button>`, `<input>`,
 * `<select>`, `<textarea>`, `<table>`) aparece en los `.vue` de `src/`
 * fuera de la lista de excepciones, y falla si una excepcion apunta a un
 * control que ya no esta (se migro o se borro: la excepcion queda obsoleta).
 *
 * Se lee del disco el contenido real de cada `.vue` (se excluyen
 * `components/ui/`, que son los primitivos, y `__tests__/`). Cada
 * excepcion es POR ELEMENTO: fichero + un identificador estable (un
 * `data-testid` o un trozo de atributo unico del elemento), nunca solo el
 * numero de linea, que se mueve con cualquier edicion. El motivo de cada
 * excepcion esta escrito en la lista.
 */

const RAIZ_SRC = join(dirname(fileURLToPath(import.meta.url)), "..");
const ETIQUETAS = ["button", "input", "select", "textarea", "table"];

/**
 * Excepciones POR ELEMENTO: `fichero -> [{ marcador, motivo }]`.
 *
 * `marcador` es un subcadena unica del elemento en su fuente (el tramo
 * del `<tag` al final del elemento; para las tablas, hasta el `</thead>`).
 * Si un elemento se migra o se borra, su marcador deja de coincidir y el
 * guard falla obligando a actualizar la lista.
 *
 * Motivos (seccion 6/7 del diseno de variantes, `_informes/06_variantes.md`):
 * - pestañas: el primitivo `tabs` decide el montaje del contenido
 *   (`v-if` -> `TabsContent`) y estira los triggers a `flex-1`: cambio de
 *   comportamiento y de layout.
 * - tarjetas: contenido multilinea apilado (`flex flex-col items-start`),
 *   anillo o borde de estado; el `Button` es `inline-flex justify-center`.
 * - items de nav del shell: borde izquierdo de estado (`border-l-2`) y
 *   tokens `shell-*`/`on-shell-*` que ningun primitivo cubre.
 * - campos de celda: 24px de alto, `text-xs` monoespaciado y estado por
 *   `clasesCampo()`; el `Input` del primitivo es de 36px.
 */
const EXCEPCIONES = {
  "nucleo/componentes/DialogoConfirmacion.vue": [
    {
      marcador: "confirmar-si",
      motivo:
        "boton «Sí, aplicar»: emite solo `confirmar` (no es un DialogClose de reka); el primitivo aporta el esqueleto y la variante `default` es el azul de marca",
    },
  ],
  "nucleo/componentes/Bienvenida.vue": [
    {
      marcador: ':data-area-key="area.id"',
      motivo:
        "tarjeta de area (icono + titulo + descripcion multilinea): es una tarjeta pulsable, no un boton",
    },
  ],
  "nucleo/componentes/ConsolaLogs.vue": [
    {
      marcador: 'data-testid="consola-detalle"',
      motivo:
        "enlace con subrayado punteado que desaparece en hover (`decoration-dotted hover:no-underline`): no hay equivalente en la variante `link`",
    },
  ],
  "nucleo/componentes/ShellSidebar.vue": [
    {
      marcador: "'sidebar-' + vista.clave",
      motivo:
        "item de navegacion del shell: estado activo por `border-l-2` y `claseItem()` (tokens `shell-*`/`on-shell-*`)",
    },
    {
      marcador: ':data-area-key="item.clave"',
      motivo:
        "item de navegacion del area: mismo patron que el item del shell",
    },
    {
      marcador: 'data-testid="sidebar-volver"',
      motivo:
        "«Volver al inicio» sobre fondo navy (`bg-shell-deep`): ningun primitivo cubre los tokens del shell",
    },
  ],
  "nucleo/vistas/EditorBloques.vue": [
    {
      marcador: 'data-testid="editor-seleccionar-todos"',
      motivo:
        "checkbox «Seleccionar todos»: no hay primitivo de checkbox instalado",
    },
    {
      marcador: "alternarCarpeta(nodo)",
      motivo: "checkbox de carpeta: no hay primitivo de checkbox instalado",
    },
    {
      marcador: "alternar(nodo.bloque)",
      motivo: "checkbox de bloque: no hay primitivo de checkbox instalado",
    },
    {
      marcador: ">Name*</th>",
      motivo:
        "tabla de edicion de bloques: el `Table` de shadcn envuelve en un `div` con `overflow-auto` (doble scroll: rompe el `thead sticky`) y fija el padding a `p-2`",
    },
    {
      marcador: "'editor-nombre-' + bloque.nombre",
      motivo:
        "campo de celda (Name): 24px de alto, `text-xs` monoespaciado y estado por `clasesCampo()`; el `Input` del primitivo es de 36px",
    },
    {
      marcador: "'editor-numero-' + bloque.nombre",
      motivo:
        "campo de celda (Number): 24px de alto, `text-xs` monoespaciado y estado por `clasesCampo()`; el `Input` del primitivo es de 36px",
    },
    {
      marcador: "'editor-titulo-' + bloque.nombre",
      motivo:
        "campo de celda (Title): 24px de alto, `text-xs` monoespaciado y estado por `clasesCampo()`; el `Input` del primitivo es de 36px",
    },
    {
      marcador: "'editor-autor-' + bloque.nombre",
      motivo:
        "campo de celda (Author): 24px de alto, `text-xs` monoespaciado y estado por `clasesCampo()`; el `Input` del primitivo es de 36px",
    },
    {
      marcador: "'editor-version-' + bloque.nombre",
      motivo:
        "campo de celda (Version): 24px de alto, `text-xs` monoespaciado y estado por `clasesCampo()`; el `Input` del primitivo es de 36px",
    },
    {
      marcador: "'editor-comentario-' + bloque.nombre",
      motivo:
        "comentario de celda: el `style` inline fija `min-height: 24px` y `clasesCampo()` manda en el estado deshabilitado",
    },
  ],
  "nucleo/vistas/Plc.vue": [
    {
      marcador: "'plc-card-' + disponible.nombre",
      motivo:
        "tarjeta de seleccion de PLC (anillo `ring-ok-borde` y color de estado por bloque `bg-ok-punto`): tarjeta pulsable, no un boton",
    },
    {
      marcador: "@click=\"pestana = 'bloques'\"",
      motivo: "pestaña: ver el motivo de las pestañas en la cabecera del guard",
    },
    {
      marcador: "@click=\"pestana = 'variables'\"",
      motivo: "pestaña: ver el motivo de las pestañas en la cabecera del guard",
    },
    {
      marcador: "@click=\"pestana = 'udt'\"",
      motivo: "pestaña: ver el motivo de las pestañas en la cabecera del guard",
    },
    {
      marcador: "v-if=\"pestana === 'bloques' && plc.escaneado\"",
      motivo: "tabla de bloques: ver el motivo de las tablas en la cabecera del guard",
    },
    {
      marcador: "v-else-if=\"pestana === 'variables' && plc.escaneado\"",
      motivo: "tabla de variables: ver el motivo de las tablas en la cabecera del guard",
    },
    {
      marcador: "v-else-if=\"pestana === 'udt' && plc.escaneado\"",
      motivo: "tabla de UDTs: ver el motivo de las tablas en la cabecera del guard",
    },
  ],
  "areas/alimentacion/vistas/Procesos.vue": [
    {
      marcador: 'data-testid="procesos-select"',
      motivo:
        "selector de proceso: el `Select` de shadcn es otro widget (boton + lista en portal con check) y el `@change` con `$event.target.value` habria que reescribirlo",
    },
    {
      marcador: 'data-testid="procesos-tarjeta-crear"',
      motivo:
        "tarjeta de modo «crear»: contenido multilinea apilado y borde que cambia segun el modo; el `Button` es `inline-flex justify-center`",
    },
    {
      marcador: 'data-testid="procesos-tarjeta-comentarios"',
      motivo:
        "tarjeta de modo «comentarios»: mismo patron que la tarjeta de crear",
    },
  ],
  "areas/alimentacion/vistas/DefinicionProgramacion.vue": [
    {
      marcador: 'data-testid="definicion-fichero"',
      motivo:
        "selector de ficheros: el `Input` del primitivo no sirve para `type=\"file\"` (cambia el boton del selector) y el input necesita el `ref`",
    },
    {
      marcador: "definicion-pestana-' + item.clave",
      motivo: "pestaña: ver el motivo de las pestañas en la cabecera del guard",
    },
    {
      marcador: "definicion-subpestana-' + tipo.canonico",
      motivo: "subpestaña: ver el motivo de las pestañas en la cabecera del guard",
    },
    {
      marcador: "definicion-subpestana-' + sub.clave",
      motivo: "subpestaña: ver el motivo de las pestañas en la cabecera del guard",
    },
    {
      marcador: 'data-testid="definicion-tabla-datos"',
      motivo: "tabla de datos: ver el motivo de las tablas en la cabecera del guard",
    },
  ],
  "areas/alimentacion/vistas/ComentariosProceso.vue": [
    {
      marcador: ":key=\"array\"",
      motivo: "pestaña por array: ver el motivo de las pestañas en la cabecera del guard",
    },
    {
      marcador: 'data-testid="procesos-tabla"',
      motivo: "tabla de comentarios: ver el motivo de las tablas en la cabecera del guard",
    },
  ],
  "areas/alimentacion/vistas/Dispositivos.vue": [
    {
      marcador: "'dispositivos-tipo-' + pestana.hw_type",
      motivo: "pestaña por tipo de dispositivo: ver el motivo de las pestañas en la cabecera del guard",
    },
    {
      marcador: 'data-testid="dispositivos-tabla"',
      motivo: "tabla de dispositivos: ver el motivo de las tablas en la cabecera del guard",
    },
  ],
  "areas/alimentacion/vistas/Entidades.vue": [
    {
      marcador: 'data-testid="entidades-tabla"',
      motivo: "tabla de entidades: ver el motivo de las tablas en la cabecera del guard",
    },
  ],
  "areas/alimentacion/vistas/CrearProceso.vue": [
    {
      marcador: 'data-testid="crear-plantilla-select"',
      motivo:
        "selector de plantilla: el `Select` de shadcn es otro widget (boton + lista en portal con check) y el `@change` con `$event.target.value` habria que reescribirlo",
    },
    {
      marcador: ">PROCESO NUEVO</th>",
      motivo: "tabla de minimos (N_MAX): ver el motivo de las tablas en la cabecera del guard",
    },
    {
      marcador: ">BLOQUE ORIGINAL</th>",
      motivo: "tabla de bloques previstos: ver el motivo de las tablas en la cabecera del guard",
    },
    {
      marcador: ">DEPENDENCIA PLC</th>",
      motivo: "tabla de dependencias faltantes: ver el motivo de las tablas en la cabecera del guard",
    },
  ],
};

/** Recoge en `salida` los `.vue` de `src/`, en silencio. */
function listarFicheros(dir, salida) {
  for (const entrada of readdirSync(dir, { withFileTypes: true })) {
    const ruta = join(dir, entrada.name);
    if (entrada.isDirectory()) {
      listarFicheros(ruta, salida);
    } else if (extname(entrada.name) === ".vue") {
      salida.push(ruta);
    }
  }
}

/**
 * Los controles nativos de un fichero, uno por cada ocurrencia en el
 * fuente: `{ etiqueta, linea, texto }`. `texto` va del `<tag` al final del
 * elemento (para las tablas, hasta el `</thead>`: es donde esta el
 * identificador estable de cada tabla).
 */
function buscarControles(ficheroRelativo, contenido) {
  const { descriptor } = parseSfc(contenido);
  const plantilla = descriptor.template;
  if (!plantilla) return [];
  const ast = parsePlantilla(plantilla.content);
  const hallazgos = [];
  const recorrer = (nodo) => {
    if (nodo.type === 1 && ETIQUETAS.includes(nodo.tag)) {
      const hasta =
        nodo.tag === "table"
          ? plantilla.content.indexOf("</thead>", nodo.loc.start.offset)
          : nodo.loc.end.offset;
      hallazgos.push({
        etiqueta: nodo.tag,
        linea:
          plantilla.loc.start.line + nodo.loc.start.line - 1,
        texto: plantilla.content
          .slice(nodo.loc.start.offset, hasta === -1 ? nodo.loc.end.offset : hasta)
          .replace(/\s+/g, " "),
      });
    }
    for (const hijo of nodo.children ?? []) recorrer(hijo);
    for (const rama of nodo.branches ?? [])
      for (const hijo of rama.children ?? []) recorrer(hijo);
  };
  recorrer(ast);
  return hallazgos;
}

describe("Guard de controles nativos", () => {
  it("todo control nativo esta en la lista de excepciones", () => {
    const ficheros = [];
    listarFicheros(RAIZ_SRC, ficheros);
    const sueltos = [];
    for (const ruta of ficheros) {
      const relativo = relative(RAIZ_SRC, ruta).split(sep).join("/");
      const partes = relativo.split("/");
      if (partes.includes("components") || partes.includes("__tests__")) continue;
      const excepciones = EXCEPCIONES[relativo] ?? [];
      const hallazgos = buscarControles(relativo, readFileSync(ruta, "utf8"));
      for (const hallazgo of hallazgos) {
        const cubierta = excepciones.some(({ marcador }) =>
          hallazgo.texto.includes(marcador),
        );
        if (!cubierta) {
          sueltos.push(
            `${relativo}:${hallazgo.linea} <${hallazgo.etiqueta}> -> ${hallazgo.texto.slice(0, 120)}`,
          );
        }
      }
    }
    expect(sueltos, sueltos.join("\n")).toEqual([]);
  });

  it("cada excepcion apunta a un control que sigue ahi", () => {
    const obsoletas = [];
    for (const [relativo, excepciones] of Object.entries(EXCEPCIONES)) {
      const ruta = join(RAIZ_SRC, ...relativo.split("/"));
      const hallazgos = buscarControles(relativo, readFileSync(ruta, "utf8"));
      for (const { marcador, motivo } of excepciones) {
        const apunta = hallazgos.some((h) => h.texto.includes(marcador));
        if (!apunta) obsoletas.push(`${relativo}: «${marcador}» (${motivo.slice(0, 60)}…)`);
      }
    }
    expect(obsoletas, obsoletas.join("\n")).toEqual([]);
  });
});
