# Componentes de UI (shadcn-vue)

Base instalada de shadcn-vue sobre Tailwind CSS 4 y los tokens semanticos de
`frontend/src/assets/tokens.css`. Los controles de la SPA son los primitivos
de la tabla, mas los controles nativos que se quedan por decision (la ultima
seccion, y el guard de controles que la aplica). La comparacion visual
antes/despues contra `main` (geometria igualada y cambios de color que
quedan) esta en `docs/CAMBIOS_VISUALES.md`.

## Que hay instalado

Primitivos, en `frontend/src/components/ui/` (un directorio por primitivo,
`index.js` + sus `.vue`):

| Primitivo | Directorio |
|---|---|
| `alert` | `components/ui/alert/` |
| `alert-dialog` | `components/ui/alert-dialog/` |
| `badge` | `components/ui/badge/` |
| `button` | `components/ui/button/` |
| `card` | `components/ui/card/` |
| `input` | `components/ui/input/` |
| `label` | `components/ui/label/` |
| `progress` | `components/ui/progress/` |
| `select` | `components/ui/select/` |
| `table` | `components/ui/table/` |
| `tabs` | `components/ui/tabs/` |
| `textarea` | `components/ui/textarea/` |
| `tooltip` | `components/ui/tooltip/` |

Base, en `frontend/`:

| Cosa | Donde |
|---|---|
| `reka-ui` | `package.json`: los primitivos accesibles que generan los componentes (dialogos, select, tabs, tooltip...) |
| `class-variance-authority` | ibidem: las variantes de los componentes (`buttonVariants`...) |
| `clsx` + `tailwind-merge` | ibidem: la combinacion de clases `cn()` |
| `lucide-vue-next` | ibidem: los iconos |
| `@vueuse/core` | ibidem: `reactiveOmit` y `useVModel` dentro de los primitivos |
| `tw-animate-css` | importado en `src/style.css`: las animaciones |
| alias `@` | `vite.config.js`: apunta a `src/` |
| `components.json` | raiz de `frontend/`, estilo `new-york`, JavaScript, `cssVariables: true`, alias `@/components/ui` y `@/lib/utils` |
| `src/lib/utils.js` | `cn()`: `twMerge(clsx(...))` |

## La regla del acento

En zc, `accent` es el **azul de marca** (`--color-accent: #003466` en
`tokens.css`). En shadcn, `accent` es el **fondo suave de hover**. Chocan, y
no se redefinen tokens del uno para el otro: `--color-accent` y
`--color-accent-foreground` **no se redefinen** en el mapeo de
`@theme inline` de `src/style.css` (prohibido, con comentario en el propio
fichero); se deja el de `tokens.css` intacto, y `--color-accent-foreground`
simplemente no existe.

Por eso, al instalar componentes con el CLI, en `components/ui/` se
sustituye, por el **rol** de la clase y no por el nombre:

| shadcn trae | zc usa |
|---|---|
| `bg-accent` (hover suave) | `bg-accent-subtle` |
| `text-accent-foreground` | `text-ink` |
| `ring-accent`, `border-ring` (foco) | **se dejan**: `--color-ring` apunta a `var(--color-accent)`, el azul de marca, que es lo que se quiere |

La sustitucion se hace en los ficheros generados por el CLI, no en el mapeo.

## `default` es el boton de "peligro" de zc

En zc, el boton que **escribe en TIA** es el azul de marca
(`variant="default"`: `bg-primary` -> `--color-accent` -> `#003466`). No hay
boton "peligro" rojo: la accion de riesgo es la accion principal, y se pinta
de azul.

La variante `destructive` de shadcn **no se usa**: su `--color-destructive`
esta mapeado a `--color-peligro-fondo` (un rojo palido, oklch de fondo de
aviso), que como boton no sirve. Si un dia se necesita un boton rojo de
destruccion, se anade un token suyo; no se reutiliza `peligro-fondo`.

## Donde estan los tokens y el mapeo

| Cosa | Donde |
|---|---|
| Tokens semanticos, la unica fuente de color | `frontend/src/assets/tokens.css` |
| Mapeo de shadcn a tokens (`@theme inline`) | `frontend/src/style.css` |
| Radio base `--radius: 0.625rem` y su escala `sm`/`md`/`lg`/`xl` | `frontend/src/style.css` |

Los grupos de tokens:

| Grupo | Tokens |
|---|---|
| Superficies | `surface`, `surface-raised`, `surface-sunken` |
| Bordes | `line`, `line-strong` |
| Velo | `scrim` (el `bg-black/80` de shadcn, como token) |
| Texto | `ink`, `ink-muted`, `ink-inverse` |
| Marca | `accent`, `accent-hover`, `accent-subtle`, `accent-bright` |
| Shell | `shell`, `shell-deep`, `on-shell`, `on-shell-muted`, `on-shell-faint`, `shell-hover`, `shell-active`, `shell-border`, `shell-divider`, `shell-line` |
| Estados | `ok-*`, `aviso-*`, `peligro-*`, `info-*` (fondo, texto, borde, punto por estado) |
| Bloques TIA | `bloque-ob-*`, `bloque-db-*`, `bloque-fb-*`, `bloque-fc-*`, `bloque-udt-*`, `bloque-defecto-*` (fondo y texto por tipo; en `@theme static`: los lee `estiloTipo()` de `EditorBloques.vue` por JS inline) |

El mapeo usa la forma `var(--color-...)` con `@theme inline`, la que shadcn
espera: las utilidades generadas (`bg-background`, `text-foreground`,
`ring-ring`...) apuntan a los tokens, no a un color copiado:

| shadcn | token de zc |
|---|---|
| `background`, `foreground` | `surface`, `ink` |
| `card`, `popover` (+ sus `*-foreground`) | `surface-raised`, `ink` |
| `primary`, `primary-foreground` | `accent`, `ink-inverse` |
| `secondary`, `muted` (+ sus `*-foreground`) | `surface-sunken`, `ink` (`ink-muted` para `muted-foreground`) |
| `destructive` (+ su `foreground`) | `peligro-fondo`, `ink` |
| `border`, `input` | `line` |
| `ring` | `accent` |

## Anadir un primitivo

El comando real, desde `frontend/`:

```
cd frontend && npx shadcn-vue@latest add <componente> --yes
```

El CLI lo escribe en `src/components/ui/` usando los alias de
`components.json`. Tras cada `add`, el checklist:

1. **Regla del acento**: `bg-accent` -> `bg-accent-subtle`,
   `text-accent-foreground` -> `text-ink` en los ficheros generados (los
   anillos de foco se dejan, ver la seccion).
2. **Clases crudas**: los primitivos traen `bg-white`, `bg-black/80`,
   `text-white`... Se sustituyen por el token equivalente (`bg-surface-raised`,
   `bg-scrim`...) y se deja verificado que el guard de tokens sigue en verde.
3. **`git diff` de `frontend/package.json`**: el CLI puede traer
   dependencias de mas. Solo deben entrar paquetes que usen los ficheros
   generados: los imports de `"cn"` y de iconos se normalizan a
   `@/lib/utils` y `lucide-vue-next` (ya estan en la base) y los paquetes
   sobrantes se quitan.
4. **`npm test` y `npm run build`** en `frontend/`.

## Los dos guards

Viven en `frontend/src/__tests__/` y `npm test` los ejecuta con el resto de
la suite.

### `tokens_guard.spec.js` — ningun color suelto

Lee del disco los `.vue`, `.js` y `.css` de `src/` y falla si un color suelto
aparece fuera de `src/assets/tokens.css`, la unica fuente de verdad:

- clases de paleta cruda de Tailwind (`bg-red-600`, `text-white`...;
  `shadow-sm` y los tokens no caen);
- literales hex de 3-8 digitos (salvo las entidades `&#...;`);
- llamadas de color: `rgb(`, `rgba(`, `hsl(`, `oklch(`...

Excepciones, con su motivo en la lista: `assets/tokens.css` (la fuente de
verdad), `nucleo/demo.js` (datos del modo demo, no componentes) y
`__tests__/` (los specs llevan cadenas de ejemplo; el guard se comprueba a si
mismo). Para anadir una excepcion: la ruta exacta relativa a `src/` en
`esExcepcion()`, con el motivo en el comentario de la lista. La lista se
mantiene corta a proposito.

### `controles_guard.spec.js` — ningun control nativo suelto

Falla si un control nativo (`<button>`, `<input>`, `<select>`, `<textarea>`,
`<table>`) aparece en los `.vue` de `src/` fuera de la lista de excepciones
(se excluyen `components/ui/`, que son los primitivos, y `__tests__/`), y
falla si una excepcion apunta a un control que ya no esta (se migro o se
borro: la excepcion queda obsoleta). Cada excepcion es **por elemento**:
fichero + un marcador (un subcadena unica del elemento en su fuente: un
`data-testid` o un trozo de atributo; nunca el numero de linea, que se mueve
con cualquier edicion) y **con su motivo escrito**:

```js
"nucleo/vistas/Plc.vue": [
  {
    marcador: "v-if=\"pestana === 'bloques' && plc.escaneado\"",
    motivo: "tabla de bloques: ver el motivo de las tablas en la cabecera del guard",
  },
],
```

Para anadir una: el marcador que solo coincide con ese elemento, el motivo por
el que el control se queda nativo (los motivos generales estan en la cabecera
del guard), y la lista se comprueba a si misma: el segundo test exige que
cada marcador siga apuntando a algo.

## Como se migra un control nativo

1. Usar el primitivo: `import { Button } from "@/components/ui/button";`.
2. Conservar sin tocar: `data-testid`, `v-model`, `ref`, los eventos
   (`@click`, `@change`, `@keydown...`), los textos, `v-if`/`v-for`, los
   slots y la posicion DOM.
3. `type="button"` **explicito siempre** en los botones: el primitivo no lo
   pone y sin el un boton dentro de un `<form>` haria submit.
4. Igualar el alto: el tamaño `default` del primitivo trae `h-9` fijo
   (`sm` -> `h-8`, `lg` -> `h-10`), que no es el alto de la app.
   Se fuerza por la prop `class` (el ultimo argumento de `cn()` manda):
   `h-7` (28px) para los pequenos, `h-11 px-6` (44px) para los de accion.
   El par de anillos de foco se porta solo a los botones que ya lo traian;
   el resto conserva `focus-visible:ring-3` del primitivo.
5. `npm test` y `npm run build` en `frontend/`: el guard de controles exige
   que el control migrado ya no este (si su excepcion quedaba en la lista,
   el guard la marca obsoleta y obliga a quitarla).

## DialogoConfirmacion sobre `alert-dialog`

`nucleo/componentes/DialogoConfirmacion.vue` es un envoltorio fino del
primitivo `alert-dialog` (reka-ui): el primitivo aporta el portal, la trampa
de foco, el foco inicial en Cancelar y la devolucion del foco. Las clases de
la caja y de los botones son las literales de antes (cambio visual cero).
Contrato publico sin cambios: props `abierto`/`texto`/`prefijo`, emites
`confirmar` y `cancelar` (sin payload), testids
`${prefijo}-confirmar-{dialogo,texto,no,si,fondo}`.

Ajustes del primitivo, en `components/ui/alert-dialog/AlertDialogContent.vue`:

- `overlayClass` (prop nueva, por defecto `bg-scrim`): el velo de la app es
  `bg-shell-deep/50`, no el `bg-scrim` del primitivo; sin la prop la clase
  del overlay no era sobreescribible.
- `overlayTestid` (prop nueva): el overlay es hermano del contenido, no su
  hijo, pero el contrato de la app lleva el testid `-fondo` en el fondo.

Decisiones del envoltorio:

- `role="dialog"` y `aria-modal="true"` se pasan como atributos de
  `AlertDialogContent`: el fallthrough de Vue los funde despues del
  `role="alertdialog"` que pone reka y los sobreescriben (verificado en
  spec).
- El click fuera **no cierra**: reka previene `pointerdown` e
  `interact-outside` en el `AlertDialogContent` (un click accidental no debe
  perder la confirmacion). El testid `-fondo` identifica el overlay, pero
  hacer click no cierra; la spec lo asienta.
- Escape lo cierra solo el primitivo (listener propio en la ventana):
  `update:open(false)` -> `alCerrar` -> emite `cancelar` una vez. El
  envoltorio no pone otro listener de Escape: emitiria `cancelar` dos veces.
- Cancelar es `AlertDialogCancel` (reka `DialogClose`): su click va por
  `update:open(false)` -> `alCerrar` -> `cancelar` una vez.
- "Sí, aplicar" es un `<button>` plano que emite solo `confirmar` (excepcion
  del guard de controles): si fuera `DialogClose`, su click emitiria
  `update:open(false)` y saldria un `cancelar` mas, duplicando. Cerrar lo
  hace el padre con `abierto=false`.
- `AlertDialogTitle` con `class="sr-only"`: reka exige un Title en el
  contenido; el texto visible es el bloque `-texto`.
- El foco inicial lo pone reka en Cancelar (`cancelElement`), como se quiere.

## Lo que queda nativo, y por que

Lo que queda no es lo que falta por migrar: es lo que **no se migra**, con
el guard de controles aplicandolo. Los motivos por categoria estan en la
cabecera del guard (`controles_guard.spec.js`); la lista de elementos y su
motivo individual viven ahi mismo.

| Categoria | Donde | Por que se queda nativo |
|---|---|---|
| Pestanas | `Plc` (3), `DefinicionProgramacion` (pestanas + subpestanas), `Dispositivos` (por tipo), `ComentariosProceso` (por array) | El primitivo `tabs` decide el montaje del contenido (`v-if` -> `TabsContent`) y estira los triggers a `flex-1`: cambio de comportamiento y de layout, no solo de look |
| Tablas | `EditorBloques`, `Plc` (bloques/variables/UDT), `DefinicionProgramacion`, `Dispositivos`, `Entidades`, `CrearProceso` (minimos, bloques, dependencias), `ComentariosProceso` | El `Table` de shadcn envuelve en un `div` con `overflow-auto` (doble scroll: rompe el `thead sticky`) y fija el padding a `p-2`; las tablas de la app llevan filas de celda editables con estado por `clasesCampo()` |
| Campos de celda | `EditorBloques` (Name, Number, Title, Author, Version, comentario) | 24px de alto, `text-xs` monoespaciado y estado por `clasesCampo()`; el `Input` del primitivo es de 36px |
| Tarjetas pulsables | `Bienvenida` (areas), `Plc` (seleccion de PLC), `Procesos` (modo crear/comentarios) | Contenido multilinea apilado (`flex flex-col items-start`), anillo o borde de estado; el `Button` es `inline-flex justify-center` |
| Items de nav del shell | `ShellSidebar` (shell, areas, «Volver al inicio»), `Bienvenida` (areas) | Borde izquierdo de estado (`border-l-2`) y tokens `shell-*`/`on-shell-*` que ningun primitivo cubre |
| Selects | `Procesos` (proceso), `CrearProceso` (plantilla) | El `Select` de shadcn es otro widget (boton + lista en portal con check): el contrato `@change` con `$event.target.value` habria que reescribirlo |
| `input type="file"` | `DefinicionProgramacion` (selector de ficheros) | El `Input` del primitivo no sirve para `type="file"` (cambia el boton del selector) y el input necesita su `ref` |
| Checkbox | `EditorBloques` (seleccionar todos, carpeta, bloque) | No hay primitivo de checkbox instalado |
| Enlace con subrayado punteado | `ConsolaLogs` (detalle) | `decoration-dotted hover:no-underline`: no hay equivalente en la variante `link` |
