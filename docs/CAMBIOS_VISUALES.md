# Cambios visuales de la migracion a shadcn-vue

Registro de la migracion de la SPA a shadcn-vue puro: lo que cambia en
aspecto y en comportamiento respecto a `main`, los colores de dominio
pendientes de tokens, las anomalias conocidas y lo que queda pendiente de
decidir. Se cierra cuando el operario decida el estado final de cada punto.

## Aspecto respecto a `main`

- El tema neutro del CLI sustituye al tema "Industrial Claro": los tokens
  legacy (`bg-surface*`, `text-ink*`, `border-line*`, `bg-shell*`,
  `text-on-shell*`, `text-accent`, `bg-accent`) han salido de
  `frontend/src/style.css` (queda solo `--color-green-500`, token del
  proyecto que usa el punto de estado del PLC y el icono de paso hecho del
  faceplate) y las vistas usan los tokens de shadcn. Los niveles `success`
  y `warning` de la vista de registros usan tokens semánticos propios
  (`--success` / `--warning`), que varían por modo para pasar el contraste
  AA sobre el card.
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
- El faceplate de progreso sale del sidebar y flota sobre el contenido, en la
  esquina inferior derecha: deja de ser un panel fijo del pie de la barra
  lateral y pasa a ser un toast global (`toast.custom` de `vue-sonner`, con
  id fijo `progreso-tarea`), que `faceplate.js` monta y actualiza con los
  eventos del store de trabajos. Es una tarjeta (`Card`) de 24rem de ancho
  (`w-96`), con sombra. No aparece en la pantalla de bienvenida: solo con un
  area activa. Al terminar el trabajo se cierra y el anuncio de fin queda en
  el toast terminal que emite el store, sin duplicar notificaciones.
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
  - La pastilla del PLC es un `Badge variant="outline"` con icono `CpuIcon`
    en `data-icon="inline-start"`. Antes era un `span` con clases propias
    (`rounded-full`, `bg-muted`); el `Badge` es `h-5 rounded-4xl`, asi que
    la pastilla es algo mas baja y con el radio de la escala de shadcn-vue.
  - Los estados vacios de la app (la vista pendiente del shell, "No hay
    areas configuradas" y los tres "Sin prevision generada" de las areas)
    son el primitivo `Empty` (`EmptyHeader`, `EmptyMedia`, `EmptyTitle`,
    `EmptyDescription`), no `div` con clases propias. Los titulos pasan a
    `text-sm` (el del primitivo) y el emoji grande va en el `EmptyMedia`.
    Los `data-testid` de cada estado vacio se conservan.
  - Los tokens son los de fabrica: `--background` blanco, `--card` blanco y
    `--sidebar` gris (0.985), el color que define el propio shadcn-vue. El
    preset de la web de shadcn (azul: primary, sidebar-primary, secondary y
    charts con su tinte) se aplico tal cual. El radio es el del CLI de
    shadcn-vue (`--radius: 0.625rem`): la escala `--radius-sm`..`--radius-4xl`
    la genera el CLI sobre ese token, de modo que todo el radio de la app
    sale de una sola linea.

## Comportamiento respecto a `main`

- `Plc.vue` ya no es una superficie con tres bandas separadas por
  `Separator`: son tres tarjetas (`Card`) independientes, separadas por
  `gap`: estado de TIA Portal, PLCs del proyecto y contenido del PLC. Los
  botones de conexion van a la `CardAction` de la primera cabecera, el
  contador de equipos a la de la segunda y la insignia del PLC a la de la
  tercera; los estados vacios son tarjetas propias con el primitivo
  `Empty`. La vista no anade scroll interno: la tabla crece con la tarjeta y
  la unica barra vertical es la del `main` de `App.vue`.
- La tarjeta de estado de `Plc.vue` no pinta errores de TIA: el `Alert`
  (`data-testid="plc-error"`) se elimino porque duplicaba el toast de
  `vue-sonner` que anuncia todo trabajo en error (`stores/trabajos.js`). El
  resto de `data-testid` de la vista no cambia.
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

- L184 `bg-green-500`: punto del worker, activo.
- L199 `bg-green-500`: punto del estado de TIA, conectado (y
  `bg-muted-foreground/50` cuando no).

Es el token del proyecto en `style.css` (ver la excepcion (d) de
`docs/componentes-ui.md`); el resto de la vista va con colores semanticos.

### `frontend/src/nucleo/componentes/FaceplateProgreso.vue`

- `text-green-500`: icono del paso `done` (token del proyecto en
  `style.css`, ver la excepcion (d) de `docs/componentes-ui.md`).

El faceplate flota sobre el contenido, en la esquina inferior derecha, como
toast global: lo monta `faceplate.js` con `toast.custom` (id `progreso-tarea`,
`duration: Infinity`) y lo actualiza en sitio con cada evento `progress`. Es
una tarjeta (`Card` con `CardHeader` y `CardContent`) de 24rem (`w-96`), sin
tokens de sidebar. La barra de avance es el primitivo `Progress` y el paso en
curso lo dibuja el primitivo `Spinner`. Los estados de los pasos usan iconos
lucide (`CircleIcon` pendiente, `CircleCheckIcon` hecho, `CircleXIcon`
error) en vez de los caracteres que los pintaban antes.

Al terminar el trabajo el faceplate se cierra y el aviso de fin queda solo en
el toast terminal que emite el store (`toast.success` / `toast.error`): el
toast del faceplate tiene id fijo y el del store id propio, asi que no se
pisan. El boton de cerrar despide el toast del faceplate y limpia el
progreso del store.

### `frontend/src/nucleo/componentes/faceplate.js`

El ciclo de vida del toast del faceplate: se abre mientras hay trabajo que
reportar (`progreso.active` o `progreso.error`) y solo con un area activa, y
se cierra cuando el trabajo termina (evento `job`), cuando el progreso deja
de estar activo o cuando el operario lo cierra a mano.

### `frontend/src/nucleo/vistas/Logs.vue`

- Sustituye a la consola fija del pie (`ConsolaLogs.vue`, borrada). Los
  registros se ven en una vista a página completa, dentro del `main` del
  área, que hereda su scroll vertical: no hay alturas fijas ni scroll
  interno. Se abre con el botón de icono de la esquina derecha del
  `ShellTopbar`, que lleva un punto rojo cuando hay avisos o errores sin
  leer.
- `text-success` / `text-warning` / `text-destructive`: niveles `success`,
  `warning` y `error` de la línea (tokens semánticos de `style.css`, que
  varían por modo para pasar el contraste AA). El nivel se señala además
  con una etiqueta textual (`INFO`, `OK`, `AVISO`, `ERROR`), para no
  depender solo del color.
- El filtro por nivel es un `ToggleGroup` sobre la lista, fuera de la
  cabecera de la tarjeta: en el `CardAction` cabría, pero con cinco opciones
  aprieta el título a 1024px. La cabecera de la tarjeta lleva solo el
  contador de visibles/totales y el botón de limpiar.
- El boton de "ver detalle" conserva `h-auto px-0` sobre el `Button` de
  variante `link`: sin ellos, el boton mide 28px (el `h-6` de `size="xs"` no
  es el alto que le da el contenido) y sobresale 5px por encima y por debajo
  de la linea de texto, con lo que las lineas con detalle serian un 36% mas
  altas y el texto ganaria 16px de separacion horizontal. Es la unica
  altura forzada que queda en el repo, y es aqui donde hace falta.

## Anomalias conocidas que quedan sin resolver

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

## Testids del sidebar

Los dos testids que colisionaban se han separado, y el `div` sin estilos ha
desaparecido:

- El grupo de vistas del shell lleva `sidebar-grupo-vistas` y el de area
  lleva `sidebar-grupo-area`. Antes el primero llevaba `sidebar-plc`, el
  mismo que el boton de la vista `plc` (cuyo testid se deriva de
  `sidebar-<clave>`): dos elementos con el mismo testid, y el selector
  devolvia el primero en orden de documento, el grupo.
- El boton de cada vista conserva `sidebar-<clave>`: `sidebar-plc` y
  `sidebar-block-editor`.
- El menu del area cuelga del `SidebarGroup` (primitivo), sin `div`
  intermedio: el texto del grupo ya incluye la etiqueta del area, que vive en
  su `SidebarGroupLabel`. `sidebar-menu` ya no existe.

`sidebar.spec.js` cubre los tres: ademas del contenido de cada grupo,
comprueba que el boton de la vista `plc` es el boton (no el grupo) y que no
hay dos elementos con el mismo `data-testid` en el sidebar.
