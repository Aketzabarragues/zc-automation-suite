# Cambios visuales de la migracion a shadcn-vue

Registro de la migracion de la SPA a shadcn-vue puro: lo que cambia en
aspecto y en comportamiento respecto a `main`, los colores de dominio
pendientes de tokens, las anomalias conocidas y lo que queda pendiente de
decidir. Se cierra cuando el operario decida el estado final de cada punto.

## Aspecto respecto a `main`

- El tema neutro del CLI sustituye al tema "Industrial Claro": los tokens
  legacy (`bg-surface*`, `text-ink*`, `border-line*`, `bg-shell*`,
  `text-on-shell*`, `text-accent`, `bg-accent`) han salido de
  `frontend/src/style.css` (queda solo `--color-green-500` y
  `--color-amber-500`, tokens del proyecto que usa `ConsolaLogs` y
  `FaceplateProgreso`) y las vistas usan los tokens de shadcn.
- Botones, inputs y tablas usan los tamanos y radios de los primitivos:
  nada de alturas forzadas ni de `font-*` sobre controles.
- El sidebar navy pasa al `Sidebar` de shadcn: claro, colapsable a icono.
- La barra de scroll del sidebar deja de ser la del navegador: la aplica la
  clase `no-scrollbar` del primitivo
  (`frontend/src/components/ui/sidebar/SidebarContent.vue`).
- La pantalla de inicio deja de ser navy.
- El banner de config pasa a `bg-destructive` solido
  (`BannerConfig.vue`). Es el primitivo `Alert` con su variante
  `destructive`, al que se le fijan la superficie y el color del texto
  para que la franja siga siendo solida.
- El faceplate de progreso sale del inset y vive al pie del sidebar, pegado
  al borde inferior (`ShellSidebar.vue` lo monta como hermano del
  `SidebarFooter`, justo encima): un `Separator` lo delimita del boton de
  volver al inicio. Al colapsar el sidebar a icono se oculta: no cabe en la
  rail de 3rem.
- El shell toma la composicion de shadcn-vue por defecto:
  - La cabecera del sidebar es de marca (logo "ZC", "Zeus Control" y
    "Automatización TIA Portal"), no del area: el area activa vive en las
    migas del topbar. El logo es un `div` con "ZC", no el asset
    `logo-zeus-control.png` (que es el logo de la empresa, con "Ingenieros"),
    para que no quede una imagen con texto a media resolución. El layout lo
    impone el `SidebarHeader` del primitivo: la cabecera no lleva alto ni
    borde propios.
  - Los grupos del menu llevan `SidebarGroupContent`, como en la
    composicion oficial, y sus etiquetas son las del primitivo
    (`SidebarGroupLabel`), sin tocar.
  - Los items del menu se pintan con iconos lucide (el emoji del menu queda
    como dato del area, pero el shell lo traduce a lucide).
  - El topbar es `h-14` fijo (sin `flex-wrap`) con las migas en caso normal
    (`text-sm`), que es lo que trae el primitivo `Breadcrumb`.
  - La pastilla del PLC es `rounded-full` con icono `CpuIcon`.
  - Los tokens son los de fabrica: `--background` blanco, `--card` blanco y
    `--sidebar` gris (0.985), el color que define el propio shadcn-vue. El
    preset de la web de shadcn (azul: primary, sidebar-primary, secondary y
    charts con su tinte) se aplico tal cual. El radio es el del CLI de
    shadcn-vue (`--radius: 0.625rem`): la escala `--radius-sm`..`--radius-4xl`
    la genera el CLI sobre ese token, de modo que todo el radio de la app
    sale de una sola linea.

## Comportamiento respecto a `main`

- `DialogoConfirmacion` mantiene sus props, emits y los 5 testids, pero el
  panel se teletransporta al `body` (el primitivo lo hace) y el clic en el
  fondo sigue cancelando a traves de un `div` oculto dentro del
  `DialogContent` que solo aporta el testid y el `@click="emit('cancelar')"`.
- `Select` ya no es un `<select>` nativo: es el primitivo de shadcn.
- `Tabs` sustituye a las pestanas caseras.
- `Checkbox` sustituye a los `input[type=checkbox]`: fuera de un `<form>`
  no renderiza el input nativo, se busca `[role="checkbox"]`.
- El selector de ficheros de `DefinicionProgramacion.vue` usa el primitivo
  `Input`: el input nativo sigue siendo el mismo nodo, con su aspecto de
  shadcn; no queda ningun control nativo en `src/`.
- La fuente Geist remota se elimino de `frontend/src/style.css`: la app
  funciona offline; `--font-sans` sigue declarando `'Geist Variable',
  sans-serif`, pero sin `@import` remoto resuelve a la sans del sistema.

## Primitivos adaptados

- `Table.vue`: el wrapper `div[data-slot="table-container"]` ha perdido la
  `overflow-x-auto` que anade el CLI (queda `class="relative w-full"`); con
  ella el scroll horizontal vivia en el `div` y rompía el `thead sticky`.
  El scroll horizontal lo resuelve el `overflow-auto` de la vista. Detalle en
  `docs/componentes-ui.md`.
- `sidebar/index.js`: el registro actual vuelve a exportar
  `SidebarMenuSkeleton` y su fichero vuelve al arbol: lo usa el propio
  `sidebar` para el estado de carga del menu.
- `cn`: los primitivos importan `cn` del paquete npm oficial `cn`
  (shadcn-ui/cn), que es lo que genera el registro actual. No hay helper
  propio de clases: `frontend/src/lib/utils.js` ya no existe.
- `skeleton/`: primitivo nuevo del registro, con `Skeleton.vue` e
  `index.js`. Lo usa la definicion de programacion mientras sube el Excel
  maestro.
- El resto, `frontend/src/components/ui/**`, esta tal cual lo genero el CLI.

## Pendiente de tokens

Colores de dominio que NO se han tocado y que la fase de tokens de marca
debe sustituir por tokens semanticos. Lista real obtenida con:

```
rg -o -n '(bg|text|border|ring)-(red|green|amber|blue|yellow|orange)-[0-9]{2,3}' frontend/src --glob '!frontend/src/components/ui/**' --glob '!**/__tests__/**'
```

### `frontend/src/areas/alimentacion/stores/dispositivos.js`

- L34 `text-amber-700`: estado RENOMBRAR del diff de dispositivos.
- L35 `text-red-700`: estado ELIMINAR del diff de dispositivos.

### `frontend/src/areas/alimentacion/stores/entidades.js`

- L34 `text-amber-700`: estado RENOMBRAR del diff de entidades.
- L35 `text-red-700`: estado ELIMINAR del diff de entidades.

### `frontend/src/areas/alimentacion/stores/procesos.js`

- L37 `text-green-600`: estado AGREGAR del diff de procesos.
- L38 `text-amber-600`: estado RENOMBRAR del diff de procesos.
- L39 `text-red-700`: estado ELIMINAR del diff de procesos.

### `frontend/src/areas/alimentacion/vistas/CrearProceso.vue`

- L142 `text-green-700` / `text-red-700`: estado de un bloque previsto (OK /
  no-OK).
- L147 `text-green-600`: transaccion confirmada.
- L148 `text-red-600`: transaccion revertida.
- L262 `text-amber-700`: aviso de ruta de plantillas no configurada.
- L321 `text-red-700`: error de la ruta de plantillas.
- L329 `border-amber-300` / `text-amber-800`: aviso del listado de
  plantillas (carpeta inexistente o caida).
- L392 `bg-red-50`: fila del N_MAX con problema (fondo).
- L398 `text-red-700`: valor del N_MAX con problema.
- L410 `border-red-600` / `text-red-600`: aviso de minimos incumplidos.
- L431 `border-red-600` / `text-red-600`: error del store.
- L445 `border-amber-300` / `text-amber-800`: aviso de bloques ausentes y
  warnings de la prevision.
- L459 `border-red-600` / `text-red-700`: banner de colisiones con bloques
  existentes.
- L473 `text-red-600`: consejo de colisiones (cambiar proceso o plantilla).
- L546 `text-red-700` / `text-green-700`: dependencia FALTA / OK.
- L586 `border-green-600` / `text-green-700`: banner de resultado de
  aplicar.
- L622 `text-amber-700`: aviso de compilacion con errores.
- L631 `text-amber-700`: aviso de escaneo no refrescado.

### `frontend/src/areas/alimentacion/vistas/Entidades.vue`

- L111 `text-green-600`: transaccion confirmada.
- L112 `text-red-600`: transaccion revertida.
- L134 `text-amber-700`: resumen, entidades a renombrar.
- L135 `text-red-700`: resumen, entidades a eliminar.
- L186 `text-amber-700`: nombre nuevo en la tarjeta del diff.
- L216 `text-red-700`: fila del diff con estado eliminar (tachado).
- L221 `text-red-700`: ditto, segunda columna.
- L231 `text-amber-800`: etiqueta de estado renombrar de la fila.
- L242 `text-amber-800`: ditto, columna del PLC tag.

### `frontend/src/areas/alimentacion/vistas/Procesos.vue`

- L109 `border-amber-300` / `text-amber-800`: banner sin Excel / sin PLC /
  sin procesos.

### `frontend/src/areas/alimentacion/vistas/DefinicionProgramacion.vue`

- L247 `text-green-600`: aviso "Excel cargado".
- L257 `border-red-600` / `text-red-600`: error del Excel.
- L265 `text-red-600`: boton de cerrar el aviso de error.
- L277 `border-amber-300` / `text-amber-800`: avisos del Excel maestro.
- L286 `text-amber-600`: icono del aviso.

### `frontend/src/areas/alimentacion/vistas/ComentariosProceso.vue`

- L285 `text-green-600`: transaccion confirmada.
- L286 `text-red-600`: transaccion revertida.
- L303 `text-amber-700`: aviso de que falta proceso seleccionado.
- L314 `text-amber-700`: resumen, slots a renombrar.
- L318 `text-red-700`: resumen, slots a eliminar.
- L360 `bg-amber-100` / `border-amber-300` / `text-amber-800`: banner de
  precondition.
- L377 `text-red-700`: etiqueta de fila que no existe en el PLC.
- L381 `text-red-600`: nota "(no existe en PLC)".
- L413 `text-amber-700`: nombre nuevo en la tarjeta del diff.
- L496 `text-green-600`: marca "Aplicado" del proceso.

### `frontend/src/areas/alimentacion/vistas/Dispositivos.vue`

- L125 `text-green-600`: transaccion confirmada.
- L126 `text-red-600`: transaccion revertida.
- L163 `text-amber-700`: resumen, dispositivos a renombrar.
- L164 `text-red-700`: resumen, dispositivos a eliminar.
- L215 `text-amber-700`: nombre nuevo en la tarjeta del diff.
- L268 `text-red-700`: fila del diff con estado eliminar (tachado).
- L278 `text-amber-800`: etiqueta de estado renombrar de la fila.

### `frontend/src/nucleo/vistas/Plc.vue`

- L37 `text-green-600`: TIA conectado.
- L113 / L115 `text-green-600`: worker activo (punto y texto).
- L190 `border-green-500` / `bg-green-50` / `ring-green-500`: PLC
  seleccionado (tarjeta).
- L200 `bg-green-500`: icono del PLC seleccionado.
- L210 `text-green-800`: nombre del PLC seleccionado.
- L224 `border-green-300` / `text-green-700`: chip del PLC seleccionado.

### `frontend/src/nucleo/componentes/FaceplateProgreso.vue`

- L25 `text-green-500`: icono del paso `done` (token del proyecto en
  `style.css`, ver la excepcion (d) de `docs/componentes-ui.md`).

El faceplate vive al pie del sidebar, como hermano del `SidebarFooter` y
justo encima de el, con sus tokens (`bg-sidebar`, `bg-sidebar-border`,
`text-sidebar-foreground`) y sin barra propia: usa el primitivo `Progress`.
El paso en curso lo dibuja el primitivo `Spinner`.

### `frontend/src/nucleo/componentes/ConsolaLogs.vue`

- L44 `text-green-500` / `text-amber-500` y L49 `text-green-500`, L50
  `text-amber-500`: niveles `success` y `warning` de la consola (tokens del
  proyecto en `style.css`, ditto).

## Anomalias conocidas que quedan sin resolver

- La colision de `data-testid="sidebar-plc"` (grupo + boton): se mantiene a
  proposito; detalle abajo.
- El `div` sin estilos de `sidebar-menu`: detalle abajo.
- **PROVISIONAL** — etiqueta AGREGAR de los stores
  `frontend/src/areas/alimentacion/stores/dispositivos.js` y
  `entidades.js`: antes usaba `text-accent`, que resuelve al acento casi
  blanco de shadcn (etiqueta blanca sobre blanco). Ahora mapea a
  `text-primary` (y la etiqueta OK, `text-ink-muted`, a
  `text-muted-foreground`, en los tres stores: `dispositivos.js`,
  `entidades.js`, `procesos.js`). **PROVISIONAL**: el color definitivo del
  estado AGREGAR llega con los tokens de marca.
- El chip de tipo de bloque de `frontend/src/nucleo/vistas/EditorBloques.vue`
  (`estiloTipo`, `COLORES_TIPO`) sigue con `style` inline en pixeles; lleva
  excepcion documentada en el guard de medidas.

## Lo que NO se ha migrado y por que

Nada pendiente de migrar. No queda ningun control nativo en `src/` fuera de
`src/components/ui/`: el selector de ficheros de `DefinicionProgramacion.vue`
paso al primitivo `Input` (el input nativo sigue siendo el mismo nodo, con su
aspecto de shadcn; `type` y `accept` caen por fall-through y el nodo nativo se
alcanza en `ref.$el` para `.files`, `.value` y `.click()`).

## Colision de `data-testid="sidebar-plc"`

`ShellSidebar.vue` lleva **dos** elementos con `data-testid="sidebar-plc"`:

- el `SidebarGroup` del grupo PLC (contenedor del label "PLC" y de los
  botones), y
- el `SidebarMenuButton` de la vista `plc`, cuyo testid se deriva de
  `sidebar-<clave>`.

Es el estado que ya tenia el shell anterior (el contenedor del grupo y el
boton llevaban ambos el mismo testid) y `sidebar.spec.js` esta escrito contra
el: busca `[data-testid="sidebar-plc"]` y espera un contenedor cuyo texto
contenga "PLC" y "Editor de bloques". `wrapper.find()` devuelve el primero en
orden de documento (el grupo), asi que el spec pasa con la colision puesta.

Decision actual (operario, 2026-12-03): **mantener la colision** y no tocar
`sidebar.spec.js`. Quedo documentada aqui para cerrarla en el final de la
fase: o separar los testids (por ejemplo `sidebar-plc` para el boton y otro
para el grupo, actualizando el spec) o unificarlo en uno solo.

## `data-testid="sidebar-menu"` en un `div` sin estilos

`sidebar.spec.js:33` lee `.text()` del elemento con
`data-testid="sidebar-menu"` y exige que contenga "Navegación" y las
etiquetas del area. En el primitivo, `SidebarGroupLabel` y `SidebarMenu` son
hermanos dentro del `SidebarGroup`, no padre-hijo, asi que el testid no puede
ir ni en el label ni solo en el `SidebarMenu`: va en un `div` sin estilos que
envuelve a los dos. Es el unico elemento sin primitivo del sidebar; queda
documentado aqui por si en el futuro el spec cambia de forma de leerlo.
