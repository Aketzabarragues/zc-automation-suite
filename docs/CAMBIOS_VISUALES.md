# Cambios visuales (comparacion antes/despues)

Informe de la comparacion visual entre la rama `feature/ui-shadcn-tokens`
(tokens de color + shadcn-vue) y `main`. Mide lo que la migracion cambio en
pantalla: geometria de botones (igualada a `main`; tras repetir la
comparacion se corrigieron las desviaciones de la segunda ronda, ver
`Segunda ronda`) y los cambios de color que quedan (previstos, todos
medidos).

## Como se comparo

Modo demo de la SPA (`?demo=1`: datos fijos, sin TIA), con dos dev servers a
la vez:

| Cosa | Donde |
|---|---|
| Rama actual | `npm run dev` en el repo, puerto `5173` |
| Base `main` | `npm run dev` en un worktree de `main` (`/root/proyectos/zc-main`), puerto `5174` |
| Navegador | Playwright, tomado de `/usr/lib/node_modules/@playwright/mcp/node_modules/playwright` (nada se instala en el repo) |
| Viewport | `1440x900` en los dos |

Vistas comparadas: `inicio`, `dispositivos`, `entidades`, `procesos`, `plc`.

La medicion que vale es la del DOM, no la de las capturas. Por elemento se
lee `getBoundingClientRect().height` (y `width`), `getComputedStyle()` de
`border-radius`, `font-size` y `font-weight`, en los dos servidores, y se
compara. Las capturas sirven para lo que el DOM no dice (colores), no para
geometria: el antialiasing de texto y bordes mete 1-2px de ruido en el diff
por pixeles, que da falsos positivos en el alto y el radio. En capturas, las
vistas del area muestran ~1.2% de pixeles distintos y el analisis por bloques
localiza todo el residuo en el badge «DEMO» del topbar; el contenido
(`dispositivos`, `entidades`, `procesos`) da 0 celdas con diferencia.

Las capturas antes/despues (`base-<vista>.png` = main, `ahora-<vista>.png` =
rama) y los recortes (`cmp-*`, `zoom*`, `diff-*`) estan en
`/root/proyectos/_informes/capturas/`.

## Resultado

Primera ronda: 54 elementos comparados por DOM entre rama y base, **0
diferencias** en alto, ancho, radio de borde, tamano y peso de fuente.
La comparacion se repitio tras migrar los botones y encontro dos
desviaciones que la primera ronda no cubria; ambas corregidas y
volidas contra `main` (ver `Segunda ronda`).

| Grupo | Elementos |
|---|---|
| Botones de accion de area (dispositivos/entidades) | «Generar prevision», «Aplicar» |
| Botones de PLC | «Conectar», «Desconectar», «Actualizar» |
| Consola | «Limpiar» |
| Definicion de programacion | Botones del fichero y de la definicion |
| Crear proceso | Botones de ruta, plantilla, crear |
| Tarjetas de modo de procesos | Crear / comentarios |
| Items del sidebar | Navegacion del shell y del area |
| Cards de PLC | Tarjetas de PLC disponible |
| Faceplate | Boton de cierre |
| DialogoConfirmacion | «No» y «Sí, aplicar» |

Los botones migrados a shadcn-vue se forzaron a la geometria de `main` con
clases explicitas (ver `Correcciones aplicadas`); el resto de elementos ya
era nativo y no se toco.

## Correcciones aplicadas

Cuatro desviaciones detectadas en la comparacion, corregidas en la rama
(commits `6eaa26c`, `fedbbe2`, `7676f66`):

| # | Que | Antes | Despues | Motivo |
|---|---|---|---|---|
| 1 | Alto de los botones | Los tamaños del primitivo `h-7` (28px), `h-11` (44px), `h-6` (24px), `h-5` (20px), `h-9` (36px) | `h-[30px]` (los de `py-1.5`), `h-[46px]` (los «Aplicar», `px-6`), `h-[26px]` (los de crear, `py-1`), `h-[22px]` (el del faceplate), `h-[30px]` (Cancelar del dialogo) | El primitivo trae altos fijos por tamaño que no son los de la app: quedaba 2px mas bajo que en `main` |
| 2 | Escala de radios | shadcn calcula la escala de radios sobre `--radius: 0.625rem` (da 8/10/14px) | `--radius: 0.25rem` y `--radius-sm/md/lg/xl` fijos a 0.25/0.375/0.5/0.75rem (4/6/8/12px, los de Tailwind v3) | La app usa radios 6/8/12px; la escala calculada de shadcn daba 8/10/14px |
| 3 | Peso de fuente del boton de cierre del faceplate | El primitivo `Button` aporta `font-medium` (500) | `font-normal` | El boton nativo no fijaba peso y se veia a 400 |
| 4 | Altura de linea de los labels migrados | El `Label` de shadcn trae `leading-none` | `leading-4` | Igualar la altura de linea de los labels de `main` |

## Segunda ronda: botones con radio y fuente heredados

Tras migrar los botones a shadcn-vue se repitio la comparacion por DOM con
el mismo metodo (Playwright en modo demo, rama en `5173` y `main` en `5174`,
viewport `1440x900`) y se encontraron dos desviaciones que la primera
ronda no cubria. Causa comun: el primitivo `Button` de shadcn-vue impone
`text-sm font-medium` a todos los botones y `size="icon-xs"` impone
`size-6 rounded-md`; las vistas neutralizaban solo el tamano con su
`class`, y dejaban heredar el radio y la fuente del primitivo.

| Elemento | En `main` | En la rama antes | Despues del arreglo |
|---|---|---|---|
| Boton de cerrar el aviso de error del Excel (`DefinicionProgramacion.vue`, `data-testid="definicion-error-cerrar"`) | 9x16px, radio 0px, 12px, peso 400 | 11x20px, radio 6px, 14px, peso 500 | Igual que `main` |
| Links «Limpiar», «Expandir todo», «Colapsar todo» y «Cancelar» del editor de bloques (`EditorBloques.vue`) | 12px, peso 400 | 12px, peso 500 (`text-sm font-medium` de `variant="link"`) | 12px, peso 400 (`font-normal`) |

Arreglo: `rounded-none text-xs font-normal` al boton del aviso y
`font-normal` a los cuatro links (commit `750a921`).

Nota de cobertura: el boton del aviso se habia escapado de la comparacion
anterior porque solo aparece cuando hay error del Excel, y en modo demo no
aparece nunca. Se fuerza subiendo un fichero por el `input[type=file]` de
`DefinicionProgramacion.vue`, que falla al no haber backend, y deja el
aviso visible para medirlo.

## Cambios de color que quedan (previstos y medidos)

Lista final de cambios de color entre `main` y la rama, con el valor medido
(hex de `main`, hex de la rama) y donde. Los numeros de linea son los de
`main`; en la rama los mismos sitios llevan los tokens (`text-peligro-texto`,
`text-ok-texto`, `text-aviso-texto`...). Son 14 cambios de color: las 13 filas, con el badge «DEMO» contado aparte
(fila 1, y tambien entre los 8 sitios de la fila 4). 12 mejoran el contraste;
los 2 que lo bajan (filas 6 y 12, colores mas claros) siguen cumpliendo AA
sobre su fondo.

| # | Cambio | Sitios (fichero:linea de `main`) |
|---|---|---|
| 1 | Badge «DEMO» del topbar: texto `#973c00` (amber-800) -> `#bb4d00` (aviso-texto = amber-700); el fondo es identico (`#fef3c6`, amber-100 = aviso-fondo) | `ShellTopbar.vue:37` |
| 2 | Texto de error: `#e7000b` (red-600) -> `#c10007` (red-700), 15 sitios | `ComentariosProceso.vue:276,369`; `CrearProceso.vue:137,392,412,454`; `DefinicionProgramacion.vue:238,244`; `Dispositivos.vue:115,167`; `Entidades.vue:103,140`; `ConsolaLogs.vue:70`; `EditorBloques.vue:613`; `Plc.vue:158` |
| 3 | Texto de ok: `#00a63e` (green-600) -> `#008236` (green-700), 11 sitios | `Plc.vue:25,108`; `ConsolaLogs.vue:68`; `FaceplateProgreso.vue:26`; `DefinicionProgramacion.vue:228`; `ComentariosProceso.vue:275,501`; `CrearProceso.vue:136`; `Dispositivos.vue:114`; `Entidades.vue:102`; `procesos.js:37` |
| 4 | Ambar: `#973c00` (amber-800) -> `#bb4d00` (amber-700), 8 sitios (el 8.º es el badge «DEMO», fila 1) | `ShellTopbar.vue:37`; `ComentariosProceso.vue:348`; `CrearProceso.vue:313,426`; `Dispositivos.vue:266`; `Entidades.vue:223,235`; `Procesos.vue:107` |
| 5 | Ambar: `#e17100` (amber-600) -> `#bb4d00` (amber-700), 1 sitio | `procesos.js:38` |
| 6 | Verde: `#016630` (green-800) -> `#008236` (green-700), 1 sitio | `Plc.vue:219` |
| 7 | Verde: `#00c950` (green-500) -> `#00a63e` (green-600), 1 sitio | `Plc.vue:209` |
| 8 | Verde: `#7bf1a8` (green-300) -> `#00c950` (green-500), 1 sitio | `Plc.vue:233` |
| 9 | Rojo: `#ffe2e2` (red-100) -> `#fef2f2` (red-50), 1 sitio (fondo) | `ComentariosProceso.vue:339` |
| 10 | Rojo: `#fb2c36` (red-500) -> `#e7000b` (red-600), 1 sitio (fondo) | `BannerConfig.vue:22` |
| 11 | Rojo: `#ffa2a2` (red-300) -> `#e7000b` (red-600), 1 sitio (borde) | `ComentariosProceso.vue:339` |
| 12 | Ambar: `#fe9a00` (amber-500) -> `#ffd230` (amber-300), 1 sitio (borde) | `DefinicionProgramacion.vue:256` |
| 13 | Gris: `#364153` (gray-700) -> `#1f2937` (ink), 1 sitio | `EditorBloques.vue:550` |

El cambio del badge «DEMO» es el unico que se ve en pantalla en la
comparacion por capturas (el residuo del ~1.2% de pixeles distintos); el
resto de los cambios son de texto sobre el mismo fondo o de bordes, y el
antialiasing los difumina por debajo del ruido.

## Lo que NO se migro y por que

No se migro a shadcn-vue, a proposito, cada uno con su motivo escrito en
`docs/componentes-ui.md` (seccion «Lo que queda nativo, y por que», con los
elementos por categoria):

| Categoria | Por que (resumen, ver el doc) |
|---|---|
| Pestanas (12) | El `tabs` de shadcn decide el montaje del contenido y estira los triggers: cambio de comportamiento, no solo de look |
| Tablas (11) | El `table` de shadcn envuelve en `overflow-auto` (doble scroll, rompe el `thead sticky`) y fija el padding |
| Tarjetas de modo | Contenido multilinea apilado y anillo de estado; el `Button` es `inline-flex justify-center` |
| Items del nav del shell | Borde izquierdo de estado y tokens `shell-*` que ningun primitivo cubre |
| Selects | El `Select` de shadcn es otro widget (boton + lista en portal): el contrato `@change` habria que reescribirlo |
| `input type="file"` | El `Input` del primitivo no sirve para `type="file"` |
| Checkbox | No hay primitivo de checkbox instalado |
| Enlace punteado de la consola | `decoration-dotted`: no hay equivalente en la variante `link` |

El guard de controles (`frontend/src/__tests__/controles_guard.spec.js`)
aplica la lista elemento a elemento, con el motivo de cada uno.

## Como reproducir la comparacion

1. `git worktree add /root/proyectos/zc-main main` (o usar el existente).
2. Levantar los dos dev servers: el de la rama en el `5173` y el de `main`
   en el `5174` (`npm run dev -- --port 5174` en el worktree).
3. Script de Playwright (fuera del repo, en `/tmp/opencode/`, no se
   versionan: se genera a mano con el Playwright de
   `/usr/lib/node_modules/@playwright/mcp/node_modules/playwright`): abrir
   cada vista con `?demo=1` en los dos orígenes, medir por DOM (
   `getBoundingClientRect()`, `getComputedStyle()`) y capturar.
4. Comparar: DOM para geometria (la medicion que vale), capturas para
   colores (recortes `cmp-*`, `zoom*`, `diff-*` en
   `/root/proyectos/_informes/capturas/`).
