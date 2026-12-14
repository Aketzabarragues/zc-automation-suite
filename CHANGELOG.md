# Changelog

Formato Keep a Changelog. Fechas en `YYYY-MM-DD`.

## [No publicado]

### Changed

- 2026-12-14 — Los testids del sidebar se separan y el menu del area cuelga del primitivo: el grupo de vistas lleva `sidebar-grupo-vistas` y el de area `sidebar-grupo-area` (antes el primero llevaba `sidebar-plc`, el mismo que el boton de la vista `plc`, y el menu vivia en un `div` sin estilos). El boton de cada vista conserva `sidebar-<clave>`. `sidebar.spec.js` comprueba ademas que no haya dos elementos con el mismo `data-testid` en el sidebar.
- 2026-12-14 — La tabla de datos pagina con el primitivo `Pagination`: el pie deja de llevar los botones de pagina hechos a mano y los numeros de pagina son navegables. Se conservan el contador de filas, el selector de tamano de pagina, el texto de pagina actual y los cuatro `data-testid` de navegacion.
- 2026-12-14 — Los separadores de las vistas pasan al primitivo `Separator`: las lineas que delimitaban secciones con `border-t` y `border-b` en divs crudos (barra superior, sidebar, consola de trazabilidad, bandas de la vista PLC, tiras de pestanas y pie del editor de bloques). El borde del panel de la consola contra la ventana se queda: es borde de superficie.
- 2026-12-14 — Las tarjetas de las vistas se componen con el primitivo `Card`: las que lo usaban como simple superficie pasan a `CardHeader`, `CardTitle`, `CardDescription`, `CardContent` y `CardFooter` (editor de bloques, inicio del area, dispositivos, entidades, bienvenida). Los pies de accion que se dibujaban a mano con `border-t` pasan a `CardFooter`.
- 2026-12-14 — Los indicadores de carga usan el primitivo `Spinner` en vez de caracteres que giraban a mano: titulo y pasos del faceplate de progreso, panel de preparando y aviso de aplicacion del editor de bloques, boton de actualizar de la vista PLC y botones de generar y aplicar del area de alimentacion.
- 2026-12-14 — El banner de configuracion incompatible pasa del primitivo `Card` con el color destructivo puesto a mano al primitivo `Alert` con su variante `destructive`. La franja sigue siendo solida y pegada al borde superior: se le fijan la superficie y el color del texto.
- 2026-12-14 — Los `space-x-*` y `space-y-*` de las vistas pasan a `flex` + `gap-*`; los `SelectItem` van en su `SelectGroup` y los items de menu en su `DropdownMenuGroup`; los iconos que viven dentro de un primitivo ya no llevan clase de tamano.
- 2026-12-14 — Los 22 primitivos de `frontend/src/components/ui/` se regeneran con el CLI contra el registro `reka-nova` actual (diff contra el registro limpio) y se reaplica sobre `table/Table.vue` la unica personalizacion del repo: el `div[data-slot="table-container"]` sin `overflow-x-auto`, que el CLI vuelve a anadir y rompe el `thead sticky`. `components.json` gana `"font": "geist-sans"`.
- 2026-12-14 — La animacion de overlays (overlay, select, sheet, tooltip y alert-dialog) pasa de `data-open:`/`data-closed:` (custom-variant del CSS vendorizado) a `data-[state=open]:`/`data-[state=closed]:` (variante nativa de Tailwind v4), segun el registro actual. La vendorizacion del CSS en `src/assets/` y su guard se mantienen: `@tailwindcss/vite` en Windows resuelve los imports de CSS sin la condicion `style`.
- 2026-12-14 — Los estados vacios usan el primitivo `empty`: vista PLC (`plc-lista-vacia`, `plc-vacio`), editor de bloques (tres estados; los emojis dan paso a iconos lucide) y definicion de programacion (`definicion-vacio`). Los textos visibles no cambian; la forma la da el primitivo (`p-6`, `rounded-xl`) y la caja punteada se conserva con `class="border"` donde era visible.

- 2026-12-09 — El faceplate de progreso vive al pie del sidebar: `ShellSidebar.vue` lo monta como hermano del `SidebarFooter`, justo encima y pegado al borde inferior: su `border-t` cierra el contenido por arriba y el `border-t` del footer, debajo, delimita el botón de volver al inicio (el `p-2` del footer queda solo alrededor del botón). Se oculta al colapsar el sidebar a icono.

- 2026-12-04 — El selector de ficheros de `DefinicionProgramacion.vue` pasa del `<input type="file">` nativo al primitivo `Input` (`type` y `accept` caen al input nativo por fall-through; el nodo nativo se alcanza en `ref.$el` para `.files`, `.value` y `.click()`). No queda ningún control nativo en `src/` fuera de `src/components/ui/`: el guard de controles queda sin excepciones (`EXCEPCIONES_INPUT = []`) y el spec de `definicion_programacion` sigue funcionando sin cambios, porque el `data-testid` sigue cayendo al input nativo.

- 2026-12-04 — Las 11 tablas de las vistas pasan al primitivo `Table` de shadcn-vue (con `TableHeader`, `TableBody`, `TableRow`, `TableHead`, `TableCell`, `TableEmpty` dentro del `div.overflow-auto` de la vista); el wrapper del primitivo pierde la `overflow-x-auto` que anade el CLI (queda `class="relative w-full"`): con ella el scroll horizontal vivía en el `div` y rompía el `thead sticky`, y sin ella lo resuelve el `overflow-auto` de la vista. El guard de controles ya no conoce la excepcion del `<table>` desnudo: cualquier `<table>` nativo en una vista es un fallo.
- 2026-12-04 — Se retiran los primitivos sin uso `dialog` y `skeleton` (y `SidebarMenuSkeleton`, que importaba `skeleton` y no lo usaba nadie) y las variables del tema "Industrial Claro" salen de `frontend/src/style.css`: solo quedan `--color-green-500` y `--color-amber-500` (tokens del proyecto que usa `ConsolaLogs` y `FaceplateProgreso`). Las etiquetas de estado de los stores de la area mapean a tokens de shadcn: AGREGAR a `text-primary` (PROVISIONAL, el color definitivo llega con los tokens de marca) y OK a `text-muted-foreground`.
- 2026-12-04 — El guard de medidas se amplía a cualquier valor arbitrario con unidad: clases con `[..]` y unidad (`px`, `rem`, `em`, `vh`, `vw`, `ch`, `%`) y `style` inline con valores en `px`. La unica excepcion es el chip de tipo de bloque de `EditorBloques.vue` (color de dominio en pixeles, pendiente de tokens), con excepcion documentada en el guard. Los `min-h-[14rem]` de `CrearProceso.vue` y `ComentariosProceso.vue` pasan a `min-h-56` (la escala de Tailwind, 14rem).

### Added

- 2026-12-14 — Primitivos del registro `reka-nova` que faltaban: `pagination/` (`Pagination`, `PaginationContent`, `PaginationItem`, `PaginationEllipsis`, `PaginationFirst`, `PaginationPrevious`, `PaginationNext`, `PaginationLast`), `spinner/` y `sonner/`. `vue-sonner` entra como dependencia y su CSS se vendoriza en `frontend/src/assets/vue-sonner.css` (el guard de imports prohibe importar CSS de paquetes: en Windows rompia el arranque). El `<Toaster />` se monta una sola vez en la raiz del shell y el resultado terminal de un trabajo se anuncia con `toast()`: en rojo si falla, con su mensaje, y en verde si termina bien. El avance paso a paso sigue siendo del faceplate y de la consola.
- 2026-12-14 — La definicion de programacion muestra un `Skeleton` mientras sube el Excel maestro, en vez del estado vacio de la cache.
- 2026-12-14 — Primitivo `skeleton/` del registro `reka-nova` (`frontend/src/components/ui/skeleton/`: `Skeleton.vue` + `index.js`) y `sidebar/SidebarMenuSkeleton.vue`, que lo usa internamente.
- 2026-12-14 — Primitivo `empty` de shadcn-vue (`frontend/src/components/ui/empty/`): `Empty`, `EmptyHeader`, `EmptyMedia` (variantes `default` e `icon`), `EmptyTitle`, `EmptyDescription`, `EmptyContent`. `Empty` trae `border-dashed` pero no el ancho de borde.
- 2026-12-14 — `docs/componentes-ui.md`: seccion nueva "Reglas de composicion" (estilos/Tailwind, composicion, componente no markup propio, iconos y formularios) adaptada al repo, variantes de `Alert`, `Empty`, `Item` y `DropdownMenu`, y el estado real del repo que incumple las reglas.
- 2026-12-03 — Dos guards de la SPA en `frontend/src/__tests__/` que vigilan todo `src/` excepto `src/components/ui/` y los tests: `controles_guard.spec.js` (no deja `<button>`, `<select>`, `<textarea>` ni `<input>` nativos sin excepcion documentada, y obliga a las tablas a usar los sub-primitivos de shadcn dentro del `<table>` desnudo) y `medidas_guard.spec.js` (no deja medidas arbitrarias en `px`: `h-`, `w-`, `text-`, `p-`, `m-`, `gap-`, `min-w-`, etc.). Las excepciones se declaran por marcador estable de elemento + motivo, nunca por numero de linea.
- 2026-12-03 — `docs/componentes-ui.md`: como se anade un primitivo con el CLI (`npx shadcn-vue@latest add`, sin red no se escriben componentes a mano), como se usa cada uno, la regla obligatoria de las tablas (sub-primitivos, no el componente `Table`), lo prohibido, las excepciones vivas y las diferencias de reka-ui que importan.

### Changed

- 2026-12-03 — La SPA pasa a los primitivos de shadcn-vue instalados con el CLI en `frontend/src/components/ui/`, tal cual los genera el CLI (ninguno adaptado a mano), con el tema neutro por defecto: el tema "Industrial Claro" y sus tokens legacy desaparecen y los botones, inputs y tablas usan los tamanos y radios de los primitivos, sin alturas forzadas.
- 2026-12-03 — El shell se migra al `Sidebar` de shadcn (claro, colapsable a icono); la pantalla de inicio deja de ser navy; el banner de config pasa a `bg-destructive` solido; el faceplate de progreso sale del sidebar y vive en el inset.
- 2026-12-03 — Los controles nativos de las vistas se sustituyen por los primitivos: `Select` ya no es un `<select>`, `Tabs` sustituye a las pestanas caseras, `Checkbox` sustituye a los `input[type=checkbox]` y `DialogoConfirmacion` pasa a `AlertDialog` (mismas props, emits y testids; el panel se teletransporta al `body` y el clic en el fondo sigue cancelando por un `div` oculto).
- 2026-12-03 — La fuente Geist remota se elimina de `frontend/src/style.css`; la app funciona offline y resuelve a la sans del sistema.
- 2026-12-03 — `docs/CAMBIOS_VISUALES.md` queda completo para la migracion: aspecto y comportamiento respecto a `main`, primitivos (ninguno adaptado), inventario de los colores de dominio pendientes de tokens por fichero y lineas, y las anomalias conocidas.

- 2026-11-20 — Edición de las propiedades de cabecera de un bloque (`Title`, `Comment`, `Author`, `Version`): el bloque se exporta a SimaticSD, se edita en disco y se reimporta en TIA (match UPDATE por nombre). El editor de bloques habilita los cuatro campos; solo en TIA Portal V21 o superior.
- 2026-11-19 — Nivel de log propio `OK` (26) en el núcleo y `normalizar_nivel`: el evento `log` publica un `nivel` cerrado (`info`, `success`, `warning`, `error`) y el trabajo terminado se registra en `OK`, que la consola web pinta en verde.
- 2026-11-17 — Módulo común de sincronización en `areas/alimentacion/sincronizacion_comun.py`: estado de transacciones, `compilar_con_aviso`, `datos_compilacion`, `mensaje_corto` y `localizar_xml`, reutilizados por los cuatro FB.

### Changed

- 2026-11-28 — `docs/NUEVA_AREA.md` refleja la firma real de `catalogo` (con `ruta_config`), el prefijo real `/api/v1/areas/<id>` y el formato real de `frontend/src/areas/<id>/index.js`. El mensaje del editor de bloques ya no dice "transacción atómica": un lote que mezcla Name/Number con Title/Comment/Author/Version abre dos transacciones. El Lote 14 (fusionar las parejas previsualizar/aplicar) queda superado. Hay CI en GitHub Actions con ruff y pytest, y con vitest y build del frontend.
- 2026-11-19 — Menú del área de alimentación: Entidades va antes que Procesos. El inicio del área añade la tarjeta de Entidades, que en `main` no tenía.
- 2026-11-17 — Dispositivos, Entidades y Procesos usan el módulo común; el resultado `compilacion` de los tres sync pasa a detalle string y Crear conserva el shape `{ok, error, detalle}`.
- 2026-11-17 — Los cuatro FB se dividen en pasos y helpers con responsabilidad única; ninguna función de los cuatro ficheros supera 100 líneas.
- 2026-11-17 — `ConfigError` hereda de `ZCError`; las respuestas HTTP de la ruta de plantillas (200/400/500) no cambian.
- 2026-11-17 — Textos de la web alineados con `main`: botón y mensaje de éxito de Crear proceso, `Parametros Reales` en Definición, título de la pantalla de inicio y descripción del área.
- 2026-11-17 — Documentación de reescritura actualizada: forma real de `compilacion` y lista de textos nuevos deliberados.

### Fixed

- 2026-12-14 — `npx shadcn-vue@latest add` reescribe `frontend/src/style.css` y devuelve el import de la fuente remota de Google y el de `tw-animate-css`, que el guard de imports prohibe: la app tiene que funcionar sin red y, en Windows, el `@import` desde `node_modules` rompia el arranque. Los dos imports se quitan despues de cada `add`.
- 2026-12-09 — El icono del título del faceplate solo gira en curso: `FaceplateProgreso.vue` aplicaba `animate-spin` si `iconoTitulo` era truthy y el computed devuelve glifo (✗/✓/↻) en los tres modos, así que el check de "Completado" y la ✗ de error giraban. La condición es ahora `modo === 'running'`.

- 2026-12-04 — El CSS de `shadcn-vue` y `tw-animate-css` se vendoriza en `frontend/src/assets/` (`shadcn-vue.css`, `tw-animate.css`): el `@import` desde `node_modules` rompía el arranque en Windows, porque `@tailwindcss/vite` resuelve los imports de CSS con `enhanced-resolve` sin la condición `style` y `shadcn-vue` solo exporta su CSS con esa condición. `shadcn-vue` queda fijado a `2.9.0` en `devDependencies` (ya no hace falta en el runtime de la app).
- 2026-11-19 — Los errores de compilación de TIA se registran en nivel `error` y llevan en `detalle` todos los mensajes de cada bloque: antes la consola web solo recibía un resumen en ámbar con el primer mensaje de cada bloque, y el resto se perdía en el DEBUG que el bus no publica.
- 2026-11-19 — La consola web vuelve a tener colores: el verde, el ámbar y el rojo salían de un nivel `success` que el backend ya no publicaba.
- 2026-11-19 — Los avisos del Excel maestro y el aviso de cancelación se pintan en ámbar en vez de en neutro.
- 2026-11-19 — Los textos de la SPA ya no mandan al operario a pulsar un botón "Actualizar" que no existe: el Excel se sube al elegir el fichero en "Carga excel" (Definición programación, Procesos) y la referencia de UI se alinea.
- 2026-11-17 — La tarjeta "Crear proceso" de Procesos hace scroll vertical; el botón de aplicar es alcanzable a 900 y 1080 px y las tablas no se aplastan.
- 2026-11-17 — La compilación de Crear proceso solo se muestra cuando falla; en caso contrario ya no aparece el detalle técnico.
- 2026-11-17 — La nota de TIA V21 solo aparece cuando la versión conectada es anterior a V21.
- 2026-11-17 — El test de unicidad de IDs MLC actualiza el conjunto `used` como exige el contrato de `siguiente_id_mlc`.
