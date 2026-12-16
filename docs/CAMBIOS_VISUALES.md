# Cambios visuales de la migracion a shadcn-vue

Registro de la migracion de la SPA a shadcn-vue puro: lo que cambia en
aspecto y en comportamiento respecto a `main`, como quedaron los colores
de dominio con los tokens semanticos, las anomalias conocidas y lo que
queda pendiente de decidir. Se cierra cuando el operario decida el estado
final de cada punto.

Las siete vistas del area de alimentacion (`Inicio`, `Entidades`,
`Dispositivos`, `Procesos`, `DefinicionProgramacion`, `ComentariosProceso`
y `CrearProceso`) estan migradas a la Variante A del demo
(`frontend/demo/vistas/*.html`). El detalle de la composicion adoptada
esta en "La migracion a la Variante A del demo".

La guia canonica de como se compone una vista (la que hay que seguir al
migrar una vista nueva) esta en
[`GUIA_DISENO_VISTAS.md`](GUIA_DISENO_VISTAS.md).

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
- Los estados del diff y de las transacciones ya no usan la paleta cocida
  (`text-green-600`, `text-amber-700`, `text-red-700`, ...): salen de los
  tokens semanticos del tema, y el tema trae dos tokens de texto nuevos
  (`--primary-texto` y `--destructive-texto`). Detalle en "Colores de
  dominio: como quedo".
- Las tarjetas de las siete vistas del area siguen el patron puro de
  `nucleo/vistas/Plc.vue` y `nucleo/vistas/Logs.vue`: `Card` +
  `CardHeader` (`CardTitle` + `CardDescription` + `CardAction`) +
  `CardContent` + `CardFooter`, con el padding del primitivo (sin `p-4` en
  la `Card` raiz ni `p-0` en el `CardHeader`/`CardContent`). Afecta a
  `Inicio.vue`, `Entidades.vue`, `Dispositivos.vue`, `Procesos.vue`,
  `DefinicionProgramacion.vue`, `ComentariosProceso.vue` y
  `CrearProceso.vue`. Los avisos son `Alert` puro con `AlertTitle`,
  `AlertDescription` y `AlertAction`; los estados vacios son `Empty` con
  `EmptyMedia variant="icon"` (icono lucide, no emoji); las tarjetas
  pulsables son `Item as="button"`; los iconos se importan solo de
  `@lucide/vue`.
- Los avisos y errores de las vistas del area dejan de ser `div` con
  clases cocidas. Hay dos clases de mensaje: los **errores de trabajo** no
  se pintan en la vista (los anuncia `toast.error` desde
  `nucleo/stores/trabajos.js`, que ya los emite para todos los trabajos,
  asi que las vistas no los duplican), y los **errores de red** de la
  prevision (`areas/alimentacion/stores/_prevision.js`) y de la creacion
  de proceso (`areas/alimentacion/stores/crear_proceso.js`) tambien van a
  `toast.error`. En la vista solo quedan **persistentes** los bloqueos de
  formulario, las colisiones con detalle y las precondiciones, en
  `<Alert>` puro (`AlertTitle`, `AlertDescription` y `AlertAction` si
  llevan boton), como el error de carga del fichero de
  `DefinicionProgramacion.vue`, que tiene cierre manual. La guia esta en
  [`GUIA_DISENO_VISTAS.md`](GUIA_DISENO_VISTAS.md).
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

## La migracion a la Variante A del demo

Las siete vistas del area (`frontend/src/areas/alimentacion/vistas/`)
siguen la Variante A de `frontend/demo/vistas/*.html`. Reglas que quedan
fijadas en el codigo:

- La raiz de las seis vistas con contenedor propio es
  `mx-auto flex w-full max-w-6xl flex-col gap-5`. La septima,
  `ComentariosProceso.vue`, va embebida en la Card del padre
  (`Procesos.vue`), asi que sus bandas son planas: sin card
  dentro de card.
- El scroll vertical lo lleva el `main` del shell (`App.vue`): las vistas
  ya no scrollean por dentro (la raiz del layout antiguo con scroll
  interno ha salido). El `overflow-auto` que queda en los contenedores de
  tabla es solo el scroll horizontal.
- Las tablas llevan `min-h-56` para no aplastarse.
- Cero emojis: las etiquetas de estado de `PROC_STATUS`
  (`stores/procesos.js`) son texto plano (`AGREGAR`, `RENOMBRAR`,
  `ELIMINAR`, `OK`) y los iconos de los estados vacios y del faceplate
  salen solo de `@lucide/vue`.
- Cero `Separator` estructurales: las bandas se separan con `gap` de la
  raiz, como en `Plc.vue`.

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
- `DialogoConfirmacion` es ahora el `AlertDialog` de shadcn-vue puro
  (commit `33b3866e`): la jerarquia del primitivo
  (`AlertDialog` > `Content` > `Header`/`Title`/`Description` >
  `Footer` > `Cancel`/`Action`) sin overrides ni envoltorios propios.
  Mantiene sus props, emits y los 5 testids; lo unico propio son los
  testids con el prefijo que pasa cada vista. La apertura va controlada
  por la prop `abierto` (no lleva `AlertDialogTrigger`); Escape cierra por
  `update:open(false)` del primitivo, y el cierre del primitivo emite
  `cancelar`, que el padre trata como idempotente (confirmar dispara
  tambien `cancelar`).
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

## Colores de dominio: como quedo

Los colores de dominio migraron a los tokens semanticos del tema
(`frontend/src/style.css`). El guard `tokens_semanticos`
(`frontend/src/__tests__/tokens_semanticos.spec.js`) impide que vuelvan:
prohibe, en todo `.vue` y `.js` de `src/` fuera de `src/components/ui/` y
los tests, cualquier clase utilitaria de color de dominio con numero
(`bg-`, `text-`, `border-`, `ring-` con red|green|amber|blue|yellow|
orange|emerald|slate|gray|zinc y tono 50..900).

### Los dos tokens de texto nuevos

`--primary` y `--destructive` de fabrica estan hechos para relleno
(`bg-primary` + `--primary-foreground` en los primitivos `Button` y
`Badge`), no para texto: el `--primary` de fabrica en oscuro da solo
2.03:1 sobre el card oscuro, y el `--destructive` de fabrica en claro da
3.99:1 sobre el fondo tintado `bg-destructive/10`. Ninguno pasa AA como
texto. Por eso el tema anade dos tokens de texto; los `--primary` y
`--destructive` de fabrica NO se tocan (los usa el relleno de los
primitivos):

- `--primary-texto` (clase `text-primary-texto`): en `:root` repite el
  `--primary` de fabrica, `oklch(0.488 0.243 264.376)`, que ya pasaba AA
  sobre el card blanco (6.82:1); en `.dark` aclara el tono a
  `oklch(0.7 0.199 265.638)`, que da 6.20:1.
- `--destructive-texto` (clase `text-destructive-texto`): en `:root`
  oscurece el tono de fabrica a `oklch(0.52 0.245 27.325)`, que da 4.70:1
  (AA) sobre el fondo tintado `bg-destructive/10` (el de fabrica da
  3.99:1); en `.dark` repite el `--destructive` de fabrica,
  `oklch(0.704 0.191 22.216)`, que ahi ya pasa AA (5.46:1).

Los tokens `--success` y `--warning` ya existian (varian por modo para
pasar AA sobre el card); del bloque `@theme inline` de `style.css` salen
ademas todas sus variantes (`border-success`, `border-warning`,
`bg-warning/10`, `bg-success/10`, ...).

### Los estados del diff y de las transacciones

- `DISP_STATUS` (`frontend/src/areas/alimentacion/stores/dispositivos.js`),
  `ENT_STATUS` (`frontend/src/areas/alimentacion/stores/entidades.js`) y
  `PROC_STATUS` (`frontend/src/areas/alimentacion/stores/procesos.js`):
  agregar -> `text-primary-texto`, renombrar -> `text-warning`, eliminar
  -> `text-destructive`, sin_cambios -> `text-muted-foreground`.
- `claseDeTransaccion`
  (`frontend/src/areas/alimentacion/transacciones.js`): confirmada ->
  `text-success`, revertida -> `text-destructive`, resto ->
  `text-muted-foreground`.

### Las dos excepciones vivas

- `green-500`: el token propio del proyecto `--color-green-500`
  (`frontend/src/style.css`); shadcn no trae color de exito. Lo usan el
  punto de estado del PLC en `frontend/src/nucleo/vistas/Plc.vue` y el
  icono de paso hecho en
  `frontend/src/nucleo/componentes/FaceplateProgreso.vue`. El guard lo
  reconoce como token del proyecto, no como paleta cruda.
- El chip de tipo de bloque de `frontend/src/nucleo/vistas/EditorBloques.vue`
  (`estiloTipo`, `COLORES_TIPO`): colores de dominio de TIA Portal en
  linea. Lleva excepcion por marcador estable (fichero + fragmento unico)
  en los guards de medidas y de tokens semanticos; en el de medidas es la
  excepcion documentada desde el origen. En `EditorBloques.vue` solo el
  texto "Aplicando cambios en TIA Portal" paso a `text-primary-texto`.

### El faceplate de progreso (contexto)

Flota sobre el contenido como toast global (`toast.custom` de
`vue-sonner`, id fijo `progreso-tarea`, `duration: Infinity`): lo monta
`faceplate.js` y lo actualiza en sitio con cada evento `progress`. Es una
`Card` de 24rem (`w-96`) con sombra, sin tokens de sidebar; la barra de
avance es el primitivo `Progress` y el paso en curso lo dibuja el
primitivo `Spinner`. Los estados de los pasos usan iconos lucide
(`CircleIcon` pendiente, `CircleCheckIcon` hecho, `CircleXIcon` error) en
vez de los caracteres que los pintaban antes. Se cierra cuando el trabajo
termina (evento `job`), cuando el progreso deja de estar activo o cuando
el operario lo cierra a mano; el aviso de fin queda solo en el toast
terminal que emite el store (`toast.success` / `toast.error`): el toast
del faceplate tiene id fijo y el del store id propio, asi que no se
pisan.

### La vista de logs (contexto)

`frontend/src/nucleo/vistas/Logs.vue` sustituye a la consola fija del pie
(`ConsolaLogs.vue`, borrada): los registros se ven en una vista a pagina
completa dentro del `main` del area, que hereda su scroll vertical. Los
niveles usan `text-success` / `text-warning` / `text-destructive`
(tokens semanticos de `style.css`, que varian por modo para pasar el
contraste AA) y se senalan ademas con una etiqueta textual (`INFO`, `OK`,
`AVISO`, `ERROR`), para no depender solo del color. El filtro por nivel
es un `ToggleGroup` sobre la lista, fuera de la cabecera de la tarjeta:
en el `CardAction` cabria, pero con cinco opciones aprieta el titulo a
1024px. El boton de "ver detalle" conserva `h-auto px-0` sobre el
`Button` de variante `link`: sin ellos, el boton mide 28px y sobresale
5px por encima y por debajo de la linea de texto. Es la unica altura
forzada que queda en el repo, y es aqui donde hace falta.

## Anomalias conocidas que quedan sin resolver

- Etiqueta AGREGAR de los stores
  `frontend/src/areas/alimentacion/stores/dispositivos.js`,
  `entidades.js` y `procesos.js`: antes usaba `text-accent`, que resuelve
  al acento casi blanco de shadcn (etiqueta blanca sobre blanco), y
  despues paso a `text-primary` como provisional. Ya no lo es: mapea a
  `text-primary-texto`, el token de texto del tema (la etiqueta OK, antes
  `text-ink-muted`, mapea a `text-muted-foreground` en los tres stores).
  Detalle en "Colores de dominio: como quedo".
- El chip de tipo de bloque de `frontend/src/nucleo/vistas/EditorBloques.vue`
  (`estiloTipo`, `COLORES_TIPO`) sigue con `style` inline en pixeles con
  los colores de TIA Portal; lleva excepcion por marcador estable en los
  guards de medidas y de tokens semanticos.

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
