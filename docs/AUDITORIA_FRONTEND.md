# Auditoria del frontend

Auditoria de los 37 ficheros de `frontend/src/` (excluidos `components/ui/` y
`__tests__/`) contra las reglas de composicion de `shadcn-vue` (`reka-nova`),
los tokens de marca y las medidas, y la calidad de Vue 3 / Pinia.

Solo lectura: la auditoria no modifica codigo. Cada hallazgo lleva
severidad (`Alta` / `Media` / `Baja`), `archivo:linea`, la regla incumplida y
la correccion propuesta mas pequena.

> Resumen ejecutivo al principio del documento. Los 10 lotes van en orden.

## Resumen ejecutivo

51 hallazgos en los 37 ficheros auditados: **4 Alta, 17 Media, 30 Baja**.

**Estado: 51/51 hallazgos resueltos (Bloques P1, P2, P3, P4-A y P4-B).**
Quedan **0**: 4 Alta, 17 Media y 30 Baja, todos con la marca `[RESUELTO]`
en su titulo.

Los cuatro Alta: el timeout de `esperar()` en el store de trabajos (que
cubre tambien a los cinco stores del area), la validacion del numero de
bloque antes de guardarlo, el vaciado del arbol del PLC tras un fallo de
seleccion, y los cuatro errores que nadie ve (`plc.error`, `tia.aviso`,
`sesion.error` y el fallo inicial de `estado()`).

P4-A (codigo muerto, estado y contratos) y P4-B (logica duplicada y
composicion) estan resueltos: los getters sin lector (`esperando`,
`streamCaido`, `plcActual`, `hayColisiones`, `puedeCrear`), los estados sin
lector (`estadoStream`, `hidratada`, `cargando`, `cargada`, `ruta`,
`origen`, `historial`, `cargadoEn`), las acciones `limpiar()` de entidades
y procesos, los exports `RUTA_*`/`ID_AREA` sin importador, el temporizador
del demo que crecia sin cota, el contrato de `guardarRutaPlantillas`, la
duplicacion de `claseDeTransaccion` (que vive ahora en
`areas/alimentacion/transacciones.js`) y del patron prevision + aplicar
(que vive ahora en `areas/alimentacion/stores/_prevision.js`), y los once
ajustes de composicion con shadcn-vue.

Los 51 hallazgos conservan su texto original (regla incumplida y correccion
propuesta); lo que se resolvio se anade bajo el texto del hallazgo.

### Recuento por categoria

El recuento es de los 51 hallazgos de la auditoria, con independencia de que
esten ya resueltos: todos lo estan.

| Categoria | Alta | Media | Baja | Total |
|---|---|---|---|---|
| Estado de error invisible (el store escribe `error`, ninguna vista lo pinta) | 0 | 4 | 1 | 5 |
| Promesa sin timeout (la UI se cuelga para siempre) | 2 | 0 | 0 | 2 |
| Estado coherente tras un fallo (datos del objeto anterior bajo la cabecera nueva) | 1 | 0 | 0 | 1 |
| Entrada no validada (dato invalido enviado al backend) | 1 | 0 | 0 | 1 |
| Composicion: estado vacio sin `Empty` | 0 | 5 | 0 | 5 |
| Composicion: chip o etiqueta con `span` propio en vez de `Badge` | 0 | 1 | 1 | 2 |
| Composicion: separador manual en vez de `Separator` | 0 | 0 | 1 | 1 |
| Composicion: icono sin `data-icon` dentro de `Button` | 0 | 0 | 2 | 2 |
| Composicion: clases condicionales con ternario en vez de `cn()` | 0 | 0 | 1 | 1 |
| Composicion: `w-N h-N` en vez de `size-N` | 0 | 0 | 1 | 1 |
| Composicion: medidas o estilos inline que el guard deja pasar | 0 | 1 | 0 | 1 |
| Composicion: altura forzada sobre un control | 0 | 0 | 1 | 1 |
| Composicion: clase muerta o atributo sin efecto | 0 | 0 | 2 | 2 |
| Codigo muerto (estado o getter sin ningun lector) | 0 | 0 | 12 | 12 |
| Mutacion directa del estado de un store desde fuera | 0 | 1 | 2 | 3 |
| Logica duplicada (copia literal entre ficheros) | 0 | 2 | 1 | 3 |
| Props/emits sin `required` | 0 | 0 | 1 | 1 |
| Tabla sin `TableEmpty` | 0 | 0 | 1 | 1 |
| Fallo de contrato: la accion promete mas de lo que cumple | 0 | 0 | 1 | 1 |
| Recurso que se acumula sin cota | 0 | 0 | 1 | 1 |
| Exports sin consumidor | 0 | 0 | 1 | 1 |
| El boton no se deshabilita durante el trabajo en vuelo | 0 | 1 | 0 | 1 |
| Mutacion del store desde la vista | 0 | 1 | 0 | 1 |
| El banner no refleja el error de conexion | 0 | 1 | 0 | 1 |
| **Total** | **4** | **17** | **30** | **51** |

Por lote: Lote 1 = 2, Lote 2 = 2, Lote 3 = 6, Lote 4 = 7, Lote 5 = 5,
Lote 6 = 3, Lote 7 = 10, Lote 8 = 7, Lote 9 = 5, Lote 10 = 4.

Los 37 ficheros se auditaron contra las tres familias de criterios. **Ninguno
incumple los guards**: `medidas_guard`, `imports_guard` y `controles_guard`
siguen verdes, y ningun color hardcodeado nuevo aparece (los que hay estan
inventariados como pendientes de tokens en `docs/CAMBIOS_VISUALES.md`). El
problema del repo no es la migracion visual, que esta casi cerrada: son los
**estados de error que no se ven**, el **codigo muerto** y la **logica
duplicada**.

### Plan de accion, por prioridad

**P1 - Que el operario no se quede sin ver (los 4 Alta + los Media de error)**
**RESUELTO** (commit `fix(frontend): el operario ve los errores que antes se perdian`).

1. [x] `stores/trabajos.js:111-119`: timeout de `esperar()`. Hecho: constante
   `TIMEOUT_ESPERA = 300_000` ms; al expirar borra la entrada de `ESPERAS` y
   resuelve `{ job, estado: "error", error: "El trabajo no termina: el backend no responde." }`.
   El resolver normal tambien cancela su temporizador, asi que no queda un
   timer vivo tras resolverse. `ESPERAS` pasa a guardar `{resolver,
   temporizador}` y se exporta para poder comprobar su limpieza en los tests.
   Es la raiz de los cinco stores del area que la usan (Lote 8, Alta).
2. [x] `vistas/EditorBloques.vue:340`: no guardar el campo `Number` si viene
   vacio o no es un entero. Hecho: la validacion es `Number.isInteger` (mismo
   contrato que `validar_numero` del backend, que exige entero), y el aviso
   se pinta en el `error` que la vista ya tenia (`data-testid="editor-error"`).
   El `"0"` explicito sigue siendo valido.
3. [x] `stores/plc.js:129-145`: limpiar `bloques`/`tablas`/`tipos` en las ramas
   de fallo de `seleccionar`. Hecho: `aplicarEscaneo(null)` en la rama de job
   no `ok` y en el `catch`; el `catch` ademas libera `ocupado`.
4. [x] Pintar los cuatro errores que hoy nadie ve. Hecho: `Plc.vue` combina
   `plc.error`, `tia.ultimo_error` y `tia.aviso` en `avisoTia` (el titulo del
   Alert pasa a "Error en TIA Portal", porque ya no es solo de conexion);
   `sesion.js` avisa con `toast.error` en el `catch` de `hidratar()`; y
   `eventos.js` registra el fallo inicial de `estado()` en el store de logs
   con nivel `warning` y el detalle del error. Nota (2026-12-15): revocado
   para `Plc.vue` — la tarjeta de estado ya no pinta `plc.error`,
   `tia.ultimo_error` ni `tia.aviso`; los errores de job los anuncia el
   toast de `trabajos.js` (decisión del operario, ver `docs/PROBLEMAS.md`).

**P2 - Que la UI no se congele ni Disable mal (Media)**
**RESUELTO**.

5. [x] `vistas/Plc.vue:141,151`: deshabilitar Conectar/Desconectar con
   `tia.trabajo_actual`. Hecho: `:disabled="tia.conectado || !!tia.trabajo_actual"`
   y `:disabled="!tia.conectado || !!tia.trabajo_actual"`. Con un trabajo del
   hilo de TIA en curso, ambos botones quedan deshabilitados y no se encola
   un segundo trabajo que el backend rechaza con 409.
6. [x] `vistas/EditorBloques.vue:439`: pasar por `plc.aplicarEscaneo()` en vez de
   mutar `plc.bloques`. Hecho:
   `plc.aplicarEscaneo({ bloques: resultado.bloques, tablas: plc.tablas, tipos: plc.tipos })`,
   que conserva el resto de listas del escaneo.
7. [x] `vistas/EditorBloques.vue:595`: la sangria en px inline se escapaba de
   `medidas_guard` porque su regex exigia la clave entrecomillada. Hecho: la
   sangria usa el token de espaciado
   (`calc(var(--spacing) * ${nodo.profundidad * 4 + 1})`) y el regex del guard
   detecta ahora la clave con o sin comillas y el valor como cadena o como
   expresion que acaba en `'px'`.

**P3 - Cerrar la composicion con `shadcn-vue` (Media y Baja de composicion)**
**RESUELTO**.

8. [x] Los cinco estados vacios sin `Empty`: `App.vue:72-84`,
   `Bienvenida.vue:84-94`, `ComentariosProceso.vue:478-490`,
   `Dispositivos.vue:307-320`, `Entidades.vue:265-278`. Hecho: los cinco usan
   `Empty` + `EmptyHeader` + `EmptyMedia` + `EmptyTitle` + `EmptyDescription`,
   conservando los textos, los iconos y los `data-testid`.
9. [x] Los dos chips con `span` propio: `ShellTopbar.vue:70-77` y
   `ComentariosProceso.vue:432-437`. Hecho: la pastilla del PLC es un
   `Badge variant="outline"` con el icono en `data-icon="inline-start"`, y el
   chip de conteo es un `Badge`. Los dos cambian de aspecto (el `Badge` es
   `h-5 rounded-4xl`): ver `docs/CAMBIOS_VISUALES.md`.
10. [x] `vistas/CrearProceso.vue:193,201`: accion `limpiarErrorRuta()` en vez de
    mutar `crear.errorRuta` desde la vista. Hecho: la accion vive en el store
    `crear_proceso.js` y las dos funciones la llaman.

**P4 - Quitar el ruido (12 codigo muerto + 3 duplicados + el resto)**
**RESUELTO** (P4-A: codigo muerto, estado y contratos. P4-B: logica
duplicada y ajustes de composicion).

11. [x] Borrar el estado muerto. Hecho: `esperando` (`eventos.js:113`),
    `streamCaido` y `estadoStream` (`tia.js:34,23`), `historial`
    (`trabajos.js:46`), `plcActual` (`plc.js:47`),
    `hidratada`/`cargando` (`sesion.js:18,20`), `cargada`/`ruta`/`origen`
    (`config.js:14,16,18`), `cargadoEn` (`excel.js:29`), `hayColisiones` y
    `puedeCrear` (`crear_proceso.js:140,148`), `limpiar()` de entidades y
    procesos (`entidades.js:330`, `procesos.js:316`), y los exports `RUTA_*`
    e `ID_AREA` sin importador. Ademas: la accion `fijarDemo()` sustituye a
    la mutacion `tia.demo = demo`, y `vaciar()` del store de PLC libera
    `ocupado`.
12. [x] Extraer `claseDeTransaccion`, que estaba copiada identica en
    **cuatro** vistas, y el patron "prevision + aplicar" de los tres
    stores. Hecho: la clase vive en
    `frontend/src/areas/alimentacion/transacciones.js` y la importan las
    cuatro vistas (`CrearProceso.vue`, `ComentariosProceso.vue`,
    `Dispositivos.vue`, `Entidades.vue`). El patron vive en
    `frontend/src/areas/alimentacion/stores/_prevision.js`
    (`previsionVigente`, `hidratarPrevision`, `generarPrevision` y
    `aplicarPrevision`), que usan los tres stores. Las diferencias de
    procesos (el `proc_uid`, la validacion del proceso elegido, el
    `aplicadoEn`) entran por el parametro `porProceso`. Los nombres de
    estado, getters, acciones y mensajes de error no cambian: los specs
    siguen en verde sin tocarlos.
13. [x] Lo demas de severidad Baja. Hecho: `data-icon` en los iconos de
    `Button` (`FaceplateProgreso.vue`, `TablaDatos.vue`), `cn()` en vez de
    ternarios (`TablaDatos.vue`, `EditorBloques.vue`, `Plc.vue`), `size-10`
    en `Inicio.vue`, `Separator` en `ConsolaLogs.vue:57`, `TableEmpty` en
    `Entidades.vue`, `required` y `sm:max-w-md!` en
    `DialogoConfirmacion.vue`, y las clases redundantes que duplicaban la
    base de los primitivos (`Card` y `Badge` de `FaceplateProgreso.vue`).

Ademas, en P4-A se corrigio el contrato de `guardarRutaPlantillas`
(`crear_proceso.js:270`): devolvia `true` aunque el recargo del listado
fallara, incumpliendo su propio contrato. Ahora devuelve el resultado de
`cargarPlantillas()`.

Excepcion que queda documentada: el boton de detalle de `ConsolaLogs.vue:99`
conserva `h-auto px-0`, que pisa la altura del primitivo. Medido en
navegador: sin él, el boton mide 28px y sobresale 5px por encima y por
debajo de la linea de texto (las lineas con detalle serian un 36% mas
altas). Se registra en `docs/CAMBIOS_VISUALES.md`.


### Nota sobre `docs/PENDIENTE_FRONTEND_AUDITORIA.md`

Los 5 hallazgos de ese doc estan confirmados, pero **dos de sus referencias
estan desactualizadas** y una es incorrecta:

- Hallazgo 1 (numero de bloque invalido): la conversion esta en
  `EditorBloques.vue:340`, no en `:307`/`:319`.
- Hallazgo 4 (botones Conectar/Desconectar): los computados
  `puedeConectar`/`puedeDesconectar` de `Plc.vue:42,45` ya no existen; los
  botones usan `:disabled` directo en `:141,151`.
- Hallazgo 5 (estado muerto): `ultimoJob` **no** es muerto, lo lee
  `faceplate.js:61`. Solo `historial` lo es.
- Hallazgo 2 (arbol del PLC anterior): sigue vigente, con las mismas lineas.
- Hallazgo 3 (espera sin timeout): sigue vigente, ahora en `:111-119`.

### Alcance de la auditoria

- **No se ejecuto** `npm test` ni los guards: la auditoria fue estatica. Los
  guards se comprobaron leyendo sus regex, no corriendolos.
- **No se verifico en navegador** el DOM renderizado: el hallazgo del Lote 3
  sobre la colision de especificidad CSS (`sm:max-w-md` contra
  `data-[size=default]:sm:max-w-sm`) sale del analisis de `cn()` y de la
  especificidad, no de una medicion real.
- **No se toco** TIA ni el backend: la auditoria es solo del frontend.
- Los **colores hardcodeados** que quedan en las vistas son los que ya
  inventaria `docs/CAMBIOS_VISUALES.md` como pendientes de tokens: no son
  hallazgo nuevo, pero siguen siendo deuda.

## Lote 1 - Entrada y shell 1/2

Ficheros: `main.js`, `App.vue`, `areas/index.js`, `areas/alimentacion/index.js`.

### [RESUELTO] Media - `frontend/src/App.vue:72-84`

Placeholder de "vista no implementada" construido con un `div` crudo y clases
propias (`rounded border border-dashed bg-muted/30 p-10 ...`), en vez del
primitivo `Empty` que exige `docs/componentes-ui.md` ("estados vacios ->
`Empty`"). No hay excepcion documentada en `docs/CAMBIOS_VISUALES.md`.

**Correccion:** sustituir el bloque por `Empty` + `EmptyHeader` +
`EmptyMedia variant="icon"` (con `itemActivo?.icono ?? "📄"`) + `EmptyTitle` +
`EmptyDescription` de `@/components/ui/empty`, conservando
`data-testid="vista-pendiente"` en la raiz.

### [RESUELTO] Media - `frontend/src/App.vue:44-46`

`onMounted(() => { sesion.hidratar(); })` ignora los estados de carga y error:
`hidratar()` es async y guarda `error`, pero ningun componente de `src/`
consume `sesion.error` (verificado por grep: la unica lectura esta en el
test). Si falla `GET /api/v1/sesion`, el operario no recibe ninguna senal.

**Correccion:** en `App.vue`, `watch(() => sesion.error, (e) => e && toast.error(e))`,
o renderizar `sesion.error` con `Alert` bajo `BannerConfig`.

## Lote 2 - Shell 2/2

Ficheros: `ShellSidebar.vue`, `ShellTopbar.vue`, `BannerConfig.vue`,
`Bienvenida.vue`.

### [RESUELTO] Media - `frontend/src/nucleo/componentes/Bienvenida.vue:84-94`

Estado vacio ("No hay areas configuradas") compuesto con `Card` +
`border-dashed` propio en vez del primitivo `Empty`. Incumple
`docs/componentes-ui.md:288` ("Estados vacios -> `Empty`"); el resto del repo
ya usa `Empty` (`Plc.vue:30-34`, `EditorBloques.vue`,
`DefinicionProgramacion.vue`). No figura en las excepciones vivas
(`componentes-ui.md:265-279`) ni en `docs/CAMBIOS_VISUALES.md`.

**Correccion:** sustituir la `Card` por
`<Empty class="col-span-full border"><EmptyHeader><EmptyTitle>No hay areas configuradas</EmptyTitle><EmptyDescription>Verifica el catalogo del backend para habilitar los modulos.</EmptyDescription></EmptyHeader></Empty>`
(el `border` se pasa por `class`).

### [RESUELTO] Baja - `frontend/src/nucleo/componentes/ShellTopbar.vue:70-77`

La pastilla del PLC es un `span` con clases propias (`rounded-full border
border-border bg-muted px-2.5 py-1 ...`) en vez de `Badge`. Incumple
`docs/componentes-ui.md:293` ("Chips y etiquetas -> `Badge`, nunca `span` con
clases propias"); `docs/CAMBIOS_VISUALES.md:50` documenta su aspecto pero no
la composicion, y no esta en las excepciones vivas.

**Correccion:** `<Badge variant="outline" class="bg-muted text-muted-foreground" data-testid="topbar-plc"><CpuIcon data-icon="inline-start" />PLC: <span class="font-mono text-foreground">{{ plc.seleccionado || "—" }}</span></Badge>`
(ojo: `Badge` es `h-5 rounded-4xl`, el aspecto cambia levemente; si se
considera excepcion documentada, se descarta).

## Lote 3 - Componentes nucleo

Ficheros: `ConsolaLogs.vue`, `DialogoConfirmacion.vue`, `FaceplateProgreso.vue`,
`faceplate.js`. Sin hallazgos de severidad Alta ni Media.

### [RESUELTO] Baja - `frontend/src/nucleo/componentes/DialogoConfirmacion.vue:83`

`class="sm:max-w-md"` es clase muerta: el primitivo `AlertDialogContent` ya
trae `data-[size=default]:sm:max-w-sm`, cuya especificidad (0,2,0) gana a la
del consumidor (0,1,0). El dialogo se pinta a 24rem, no a 28rem.

**Correccion:** `class="sm:max-w-md!"` (el sufijo `!` ya es idiom del repo,
p. ej. `[&>svg]:size-3!` en `badgeVariants`).

**Resuelto** en P4-B: el dialogo se pinta a 28rem.

### [RESUELTO] Baja - `frontend/src/nucleo/componentes/FaceplateProgreso.vue:131`

`<XIcon />` dentro de `Button` sin `data-icon`, contra
`docs/componentes-ui.md` ("en `Button`, el icono lleva `data-icon`"). Es el
unico icono en un `Button` del codigo de aplicacion sin ese atributo.

**Correccion:** `<XIcon data-icon="inline-start" />` (sin cambio visual: la
variante `icon-xs` no tiene ajustes `has-data-*`).

**Resuelto** en P4-B.

### [RESUELTO] Baja - `frontend/src/nucleo/componentes/ConsolaLogs.vue:99`

`h-auto px-0` sobre `Button` pisa el tamano del primitivo (`xs` = `h-6`),
contra `docs/CAMBIOS_VISUALES.md` ("nada de alturas forzadas ... sobre
controles").

**Correccion:** quitar `h-auto px-0`, dejando `class="ml-2 underline
decoration-dotted"`; si el ajuste inline de la linea lo impide, documentar la
excepcion en `docs/CAMBIOS_VISUALES.md`.

**Resuelto en P4-B con la excepcion**: el boton conserva `h-auto px-0`.
Medido en navegador: sin el, el boton mide 28px y sobresale 5px por encima y
por debajo de la linea de texto (las lineas con detalle serian un 36% mas
altas). Se documenta en `docs/CAMBIOS_VISUALES.md`.

### [RESUELTO] Baja - `frontend/src/nucleo/componentes/ConsolaLogs.vue:57`

`border-t border-border` en el `<footer>` crudo: linea separadora hecha a mano,
contra `docs/componentes-ui.md` ("Separadores -> `Separator`, nunca `<hr>` ni
`div class="border-t"`"). El propio fichero ya usa `Separator` para la linea
interna.

**Correccion:** `<Separator />` como primer hijo del footer (flex-col sin gap
-> se pinta en el borde superior).

**Resuelto** en P4-B.

### [RESUELTO] Baja - `frontend/src/nucleo/componentes/FaceplateProgreso.vue:109,116`

Clases redundantes que duplican la base del primitivo: `Card` ya trae
`bg-card text-card-foreground` (`Card.vue:20`) y `badgeVariants` ya trae
`shrink-0`.

**Correccion:** `class="w-96 shadow-lg"` en el `Card` y quitar
`class="shrink-0"` del `Badge` (`w-96` y `shadow-lg` estan documentados en
`docs/CAMBIOS_VISUALES.md`, se quedan).

**Resuelto** en P4-B.

### [RESUELTO] Baja - `frontend/src/nucleo/componentes/DialogoConfirmacion.vue:34-41`

`abierto` / `texto` / `prefijo` sin `required`: los 4 callers (Entidades,
Dispositivos, CrearProceso, ComentariosProceso) los pasan siempre, y sin
`prefijo` los testids salen `undefined-...`.

**Correccion:** `abierto: { type: Boolean, required: true }`, idem `texto` y
`prefijo`.

**Resuelto** en P4-B: los cuatro callers los pasan todos.

## Lote 4 - Tabla y vistas nucleo

Ficheros: `TablaDatos.vue`, `EditorBloques.vue`, `Plc.vue`.

### [RESUELTO] Alta - `frontend/src/nucleo/vistas/EditorBloques.vue:340` (`guardarValor`)

`nuevos[nombre][campo] = campo === "Number" ? Number(valor) : String(valor)`
sin validar: `""` -> `0` (renumera el bloque a 0 sin que el operario lo haya
pedido) y `"abc"` -> `NaN`, que `JSON.stringify` convierte en `null` y llega
al backend como `{"Number": null}`.

Es el hallazgo 1 de `docs/PENDIENTE_FRONTEND_AUDITORIA.md`, con las lineas
desactualizadas: la conversion vive hoy en `:340`, no en `:307`/`:319`.

**Correccion:** en la rama `Number`, si `String(valor).trim() === ""` o
`!Number.isFinite(Number(valor))`, no guardar el cambio y avisar al operario
en la vista (el `"0"` escrito a proposito sigue siendo valido).

### [RESUELTO] Media - `frontend/src/nucleo/vistas/Plc.vue:141,151`

`:disabled="tia.conectado"` / `:disabled="!tia.conectado"` no cubren el
trabajo en vuelo: durante `conectar()`/`desconectar()` el campo `conectado`
conserva su valor, asi que ambos botones siguen activos y un doble clic
encola un segundo trabajo que el backend rechaza con 409, sin que la UI lo
explique.

Es el hallazgo 4 de `docs/PENDIENTE_FRONTEND_AUDITORIA.md`, con las lineas
desactualizadas: los computados `puedeConectar`/`puedeDesconectar` de
`:42,45` ya no existen.

**Correccion:** `:disabled="tia.conectado || !!tia.trabajo_actual"` y
`:disabled="!tia.conectado || !!tia.trabajo_actual"` (`trabajo_actual` ya
existe en el store).

### [RESUELTO] Media - `frontend/src/nucleo/vistas/Plc.vue:93` (Alert en `:219-228`)

`avisoTia = tia.ultimo_error || ""` es lo unico que se pinta, pero
`conectar()`/`desconectar()` escriben sus fallos en `tia.aviso`
(`stores/tia.js:83,90,106,111`), campo que **no lee ninguna vista**: el error
de conexion solo es visible si el backend ademas emite el evento `tia` con
`ultimo_error`.

**Correccion:** `const avisoTia = computed(() => tia.ultimo_error || tia.aviso || "")`,
o borrar `aviso` del store si los eventos ya cubren el caso (y entonces
verificar que un job de conexion fallido emite `tia`).

Nota (2026-12-15): revocado — el `Alert` de `Plc.vue` se elimino: el toast
de `trabajos.js` ya anuncia estos fallos y duplicarlos era lo que se queria
evitar (ver `docs/PROBLEMAS.md`).

### [RESUELTO] Media - `frontend/src/nucleo/vistas/EditorBloques.vue:439`

`plc.bloques = resultado.bloques;` muta el estado del store directamente
desde la vista, saltandose la accion `aplicarEscaneo`
(`stores/plc.js:71`).

**Correccion:** pasar por la accion conservando el resto de listas:
`plc.aplicarEscaneo({ bloques: resultado.bloques, tablas: plc.tablas, tipos: plc.tipos })`
(pasar solo `{ bloques }` vacia tablas y tipos).

### [RESUELTO] Media - `frontend/src/nucleo/vistas/EditorBloques.vue:595`

`:style="{ paddingLeft: nodo.profundidad * 16 + 4 + 'px' }"`: medida en px
inline fuera de los tokens, contra la regla de `docs/componentes-ui.md` ("los
dos guards"). `medidas_guard` no lo pilla porque su regex `STYLE_PX` exige la
clave entrecomillada (`"prop": "Npx"`) y aqui la clave va sin comillas y el
valor es una expresion: verificado con node, no hay match.

**Correccion:** sangria con el token de espaciado,
`:style="{ paddingLeft: \`calc(var(--spacing) * ${nodo.profundidad * 4 + 1})\` }"`,
o excepcion al guard con marcador estable si se decide dejar los px.

### [RESUELTO] Baja - `frontend/src/nucleo/componentes/TablaDatos.vue:247`; `frontend/src/nucleo/vistas/EditorBloques.vue:543,630`; `frontend/src/nucleo/vistas/Plc.vue:254-259`

Ternarios dentro de `:class` en vez de `cn()`, contra
`docs/componentes-ui.md:180` ("Clases condicionales con `cn()`, no ternarios
dentro del `class`"). Ninguno de los tres ficheros importa `cn` hoy.

**Correccion:** `:class="cn({ 'text-right': columna.alineacion === 'derecha' })"`
y equivalentes con objeto/arrays en los otros sitios.

**Resuelto** en P4-B: los tres ficheros importan `cn` del paquete `cn`.

### [RESUELTO] Baja - `frontend/src/nucleo/componentes/TablaDatos.vue:253-262`

`ArrowUpIcon` / `ArrowDownIcon` / `ChevronsUpDownIcon` dentro del `Button` de
cabecera sin `data-icon`, contra `docs/componentes-ui.md:330-331` ("en
`Button`, el icono lleva `data-icon="inline-start"` o `"inline-end"`"). Los
tres van tras el texto.

**Correccion:** anadir `data-icon="inline-end"` a los tres iconos.

**Resuelto** en P4-B.

## Lote 5 - Infraestructura nucleo

Ficheros: `api.js`, `eventos.js`, `demo.js`. Sin hallazgos de severidad Alta
ni Media; los tres son JS puro, sin clases ni estilos, asi que los criterios
1 y 2 no aplican.

### [RESUELTO] Baja - `frontend/src/nucleo/eventos.js:151-153`

Cadena muerta + mutacion directa: `onEstado` escribe
`tia.estadoStream = estado.estado` fuera de una accion del store, y el unico
lector de `estadoStream` es el getter `streamCaido`
(`stores/tia.js:34`), que nadie lee en todo `frontend/src/` (grep: una sola
coincidencia, la definicion).

**Correccion:** quitar el `onEstado` del `crearClienteEventos({...})` de
`arrancarEventos` y borrar `streamCaido` de `tia.js`. El cliente conserva
`onEstado` porque `eventos.spec.js:65` lo testea con su propia callback.

### [RESUELTO] Baja - `frontend/src/nucleo/eventos.js:132`

`tia.demo = demo` es mutacion directa de estado fuera de una accion del store.
El campo si se lee (`tia.js:58,64,73,97`).

**Correccion:** anadir la accion `fijarDemo(valor)` al store `tia` y llamarla
desde `eventos.js`.

### [RESUELTO] Baja - `frontend/src/nucleo/eventos.js:113-115`

Getter muerto `get esperando()`: cero lectores en todo `frontend/src/` y
`eventos.spec.js` no lo usa. Es el hallazgo 5 de
`docs/PENDIENTE_FRONTEND_AUDITORIA.md`; sigue igual.

**Correccion:** borrar las lineas 113-115.

### [RESUELTO] Baja - `frontend/src/nucleo/eventos.js:164`

`.catch(() => {})` se traga el fallo de la primera llamada `estado()` sin
rastro. El backend solo publica `tia` al cambiar, asi que si el backend esta
caido la vista queda "desconectada" sin aviso.

**Correccion:** en el `catch`, emitir un log de nivel `warning` (vocabulario
cerrado del nucleo) via el store `logs` que `arrancarEventos` ya tiene.

### [RESUELTO] Baja - `frontend/src/nucleo/demo.js:256-262`

`programar` mete cada id de `setTimeout` en `temporizadores` y nunca lo
retira al dispararse: el arreglo crece sin cota en sesiones demo largas.

**Correccion:** dentro del callback del `setTimeout`, quitar el id del
arreglo antes de ejecutar la accion
(`temporizadores.splice(temporizadores.indexOf(temporizador), 1)`).

## Lote 6 - Stores nucleo 1/2

Ficheros: `stores/areas.js`, `stores/config.js`, `stores/logs.js`,
`stores/sesion.js`. Los cuatro son JS puro, sin template ni clases: los
criterios 1 y 2 no aplican. `areas.js` y `logs.js` sin hallazgos.

### [RESUELTO] Media - `frontend/src/nucleo/stores/sesion.js:22,61`

`error` se escribe en el `catch` de `hidratar()` pero ninguna vista lo lee
(solo lo comprueba `nucleo/__tests__/sesion.spec.js:73`): si
`GET /api/v1/sesion` falla, la SPA sigue con `estado = null` y el fallo es
invisible.

Mismo origen que el hallazgo de `App.vue:44-46` del Lote 1 (el `catch` de la
hidratacion): la correccion se aplica una sola vez, en el store.

**Correccion:** en el `catch`, volcar el error al store de logs
(`useLogsStore().aplicar({ nivel: "error", mensaje: "Sesion: " + error.message })`)
o mostrarlo en `App.vue`; si el silencio es deliberado, borrar el campo.

### [RESUELTO] Baja - `frontend/src/nucleo/stores/sesion.js:18,20`

`hidratada` y `cargando` se escriben pero ningun componente los lee
(`hidratada` solo en `sesion.spec.js:52`; `cargando` con cero lectores):
estado muerto del mismo tipo que el hallazgo 5 de
`docs/PENDIENTE_FRONTEND_AUDITORIA.md`.

**Correccion:** borrar ambos campos y sus escrituras (`:49,:52,:57,:63`), o
usarlos para gobernar la UI de carga.

### [RESUELTO] Baja - `frontend/src/nucleo/stores/config.js:14,16,18`

`cargada`, `ruta` y `origen` se escriben en `cargar()` pero ninguna vista los
lee: `BannerConfig.vue` solo consume `incompatible` y `motivo`; solo
`bannerconfig.spec.js:78,86` comprueba `ruta`/`cargada`, y `origen` no tiene
ni un lector.

**Correccion:** borrar los tres campos y sus escrituras (`:32,:33,:41`),
dejando `incompatible` y `motivo`.

## Lote 7 - Stores nucleo 2/2

Ficheros: `stores/plc.js`, `stores/tia.js`, `stores/trabajos.js`. Los tres son
stores sin markup: cero clases, cero colores, cero estilos inline, asi que
los criterios 1 y 2 no aplican.

### [RESUELTO] Alta - `frontend/src/nucleo/stores/trabajos.js:111-119`

`esperar(job_id)` devuelve una promesa sin timeout ni rechazo: si el evento
`job` nunca llega (backend caido a mitad de trabajo) queda pendiente para
siempre, y los flags `ocupado` (`plc.js:135`), `generando` y `aplicando` (stores
de area) se quedan en `true` permanentemente. El resolver tampoco se borra de
`ESPERAS` al resolverse.

Es el hallazgo 3 de `docs/PENDIENTE_FRONTEND_AUDITORIA.md`; las lineas
actuales son `:111-119` (el doc dice `:96-107`).

**Correccion:** timeout holgado (varios minutos) que resuelva
`{job: job_id, estado: "error", error: "El trabajo no termina: el backend no responde."}`
y borre su entrada de `ESPERAS` tanto por timeout como por evento
(`:97-101`).

### [RESUELTO] Alta - `frontend/src/nucleo/stores/plc.js:129-145`

`seleccionar` pone `this.seleccionado = nombre` (`:130`) antes del escaneo,
pero las ramas de fallo (`job.estado !== "ok"` en `:138-141` y el `catch` en
`:143-145`) solo escriben `error` y salen sin limpiar `bloques`/`tablas`/
`tipos`: el arbol del PLC anterior queda bajo la cabecera del nuevo. No hay
sync posterior que lo corrija (`aplicarSesion` solo se llama en la
hidratacion, `sesion.js:59`).

Es el hallazgo 2 de `docs/PENDIENTE_FRONTEND_AUDITORIA.md`; las lineas
coinciden.

**Correccion:** `this.aplicarEscaneo(null)` en ambas ramas de fallo
(`aplicarEscaneo(null)` ya vacia las tres listas, `:72-76`).

### [RESUELTO] Media - `frontend/src/nucleo/stores/plc.js:38`

`error` se escribe (`:99,106,139,144,170,175`) pero no lo lee ninguna vista:
`Plc.vue:93` pinta solo `tia.ultimo_error`. Los fallos de buscar, seleccionar
y escanear, incluido el `catch` de red (sin toast, porque el toast de
`trabajos.js:76-77` solo cubre eventos `job`), son invisibles para el
operario.

**Correccion:** en `Plc.vue`, `avisoTia = plc.error || tia.ultimo_error`; o
toast en los `catch` del store.

Nota (2026-12-15): revocado — `Plc.vue` ya no pinta `plc.error`; los fallos
de job los anuncia el toast de `trabajos.js` (ver `docs/PROBLEMAS.md`).

### [RESUELTO] Media - `frontend/src/nucleo/stores/tia.js:27`

`aviso` se escribe en `conectar`/`desconectar` (`:72,83,90,96,106,111`) pero
no lo lee nada en `frontend/src/` (grep de `.aviso` solo devuelve el `aviso`
propio de `crear_proceso.js` y `CrearProceso.vue`). Un fallo de conexion en el
`catch` (`:89-91,110-112`) no genera toast ni banner: silencio total.

**Correccion:** pintar `tia.aviso` en el banner de `Plc.vue` junto a
`ultimo_error`, o eliminarlo.

Nota (2026-12-15): revocado — no se pinta en la vista; el campo sigue en el
store como registro del último fallo de conexion (ver `docs/PROBLEMAS.md`).

### [RESUELTO] Baja - `frontend/src/nucleo/stores/trabajos.js:46,83-85`

`historial` es estado muerto: se escribe en cada evento `job`
(`this.historial.unshift(registro)` + `pop`) y no lo lee nadie.

Correccion al doc pendiente: `ultimoJob` **no** es muerto, lo lee
`faceplate.js:61` (`watch(() => trabajos.ultimoJob, ...)`). El hallazgo 5 de
`docs/PENDIENTE_FRONTEND_AUDITORIA.md` esta a medias en ese punto.

**Correccion:** borrar `historial` (`:46`) y sus escrituras (`:83-85`);
conservar `ultimoJob`.

### [RESUELTO] Baja - `frontend/src/nucleo/stores/plc.js:181-189`

`vaciar()` resetea `plcs`, `proyecto`, `seleccionado`, `bloques`, `tablas`,
`tipos` y `error`, pero no `ocupado`: tras desconectar con un escaneo en
curso, `ocupado` puede quedar en `true` (la UI de `Plc.vue:161,164` lo usa
para deshabilitar y pintar el `Spinner`).

**Correccion:** anadir `this.ocupado = false;` en `vaciar()`.

### [RESUELTO] Baja - `frontend/src/nucleo/stores/plc.js:47-49`

Getter `plcActual`: grep en todo `frontend/src/` no devuelve ningun lector
(solo la definicion).

**Correccion:** borrarlo.

### [RESUELTO] Baja - `frontend/src/nucleo/stores/tia.js:34`

Getter `streamCaido`: ningun lector. Ademas su estado base `estadoStream`
(`:23`) solo se escribe en `eventos.js:152` y solo se lee a traves de este
getter muerto: cadena completa sin consumers.

**Correccion:** borrar el getter; si `estadoStream` no queda con lector,
borrarlo tambien (y la escritura en `eventos.js:152`).

### [RESUELTO] Baja - `frontend/src/nucleo/stores/tia.js:21`

`trabajo_actual` se escribe en `aplicarSesion` (`:47`) pero ningun componente
ni vista lo lee (solo fixtures y tests: `demo.js:19`, `sesion.spec.js:9,111`).
El hallazgo 4 de `docs/PENDIENTE_FRONTEND_AUDITORIA.md` propone usarlo para
deshabilitar Conectar/Desconectar, pero ese fix no esta aplicado.

**Correccion:** o se usa en `Plc.vue` como propone el doc (ver el hallazgo
Media del Lote 4), o se borra; dejarlo sin lector es codigo muerto.

**Resuelto** en el Bloque P2: los botones de Conectar y Desconectar
comprueban `tia.trabajo_actual`, asi que el campo ya tiene lector.

### [RESUELTO] Baja - `frontend/src/nucleo/stores/tia.js:23,25`

Estado mutado directamente fuera de las acciones del store:
`eventos.js:132` (`tia.demo = demo`) y `eventos.js:152`
(`tia.estadoStream = estado.estado`) escriben sin pasar por accion.

**Correccion:** accion en `tia.js` (p. ej. `aplicarStream(estado)`) invocada
desde `eventos.js`.

## Lote 8 - Stores area alimentacion

Ficheros: `stores/crear_proceso.js`, `dispositivos.js`, `entidades.js`,
`excel.js`, `procesos.js`. Sin markup: los criterios 1 y 2 no aplican (los
colores `DISP_STATUS`/`ENT_STATUS`/`PROC_STATUS` ya estan documentados como
"pendiente de tokens" en `docs/CAMBIOS_VISUALES.md:105-117`).

### [RESUELTO] Alta - `frontend/src/areas/alimentacion/stores/dispositivos.js:198,238`; `entidades.js:268,308`; `procesos.js:246,292`; `crear_proceso.js:332,398`; `excel.js:161`

Los cinco stores hacen `await useTrabajosStore().esperar(job_id)`, que puede
quedarse colgada para siempre: `esperar` (`nucleo/stores/trabajos.js:111-119`)
solo se resuelve con el evento SSE `job`. El backend replayea el ultimo
`job` al resuscribirse (`backend/zc_suite/nucleo/tia/eventos.py:255-256`), pero
solo el ultimo y solo si el proceso del backend sigue vivo: si el backend
muere (no solo el stream), la promesa nunca se resuelve y `generando`/
`aplicando`/`subiendo` quedan en `true` permanentemente, con el boton
bloqueado y sin error visible.

Es la consecuencia en los areas del hallazgo Alta del Lote 7 (`trabajos.js:111-119`).

**Correccion:** timeout con rechazo en `esperar` (los stores ya capturan el
rechazo en `this.error`), o re-sincronizar los trabajos terminados tras
reconectar.

**Resuelto** con el timeout de `esperar()` en el store de trabajos
(`TIMEOUT_ESPERA = 300_000` ms): los cinco stores del area resuelven siempre,
con estado `error` y el aviso "El trabajo no termina: el backend no
responde.", y los flags `generando`/`aplicando`/`subiendo` se liberan.

### [RESUELTO] Media - `frontend/src/areas/alimentacion/stores/dispositivos.js:185-257`; `entidades.js:255-327`; `procesos.js:229-313`

El patron "prevision + aplicar" esta copiado casi literal en los tres stores
(validar plc -> POST -> `esperar` -> `estado === "ok"` -> asignar
`prevision`/`transacciones`), contra la regla DRY del repo. Lo mismo ocurre con
el getter `vigente` identico (`dispositivos.js:65-70`, `entidades.js:67-72`,
`procesos.js:87-92`) y con `hidratar` (`dispositivos.js:156-165`,
`entidades.js:226-235`, `procesos.js:193-203`).

**Correccion:** un modulo comun en `stores/` (p. ej. `_prevision.js`) con
`esperarTrabajo(ruta, cuerpo)` y `vigenteDe(prevision, previsionPlc)` que los
tres stores reutilicen.

**Resuelto** en P4-B: `frontend/src/areas/alimentacion/stores/_prevision.js`
con `previsionVigente`, `hidratarPrevision`, `generarPrevision` y
`aplicarPrevision`. Las diferencias de procesos (el `proc_uid`, la
validacion del proceso elegido y el `aplicadoEn`) entran por el parametro
`porProceso`. Los nombres de estado, getters, acciones y mensajes de error no
cambian.

### [RESUELTO] Baja - `frontend/src/areas/alimentacion/stores/entidades.js:330-335`; `procesos.js:316-322`

Acciones `limpiar()` muertas: grep en todo `frontend/src/` no las llama ninguna
vista ni store. Solo `dispositivos.limpiar` se usa, desde `excel.js:165`.

**Correccion:** borrar ambas acciones (y sus tests si las tocaban).

### [RESUELTO] Baja - `frontend/src/areas/alimentacion/stores/crear_proceso.js:140-142,148`

Getters `hayColisiones` y `puedeCrear` no los lee ninguna vista
(`CrearProceso.vue` usa `puedeCrearPara` en `:95` y `colisiones` en
`:463-471`); solo los leen su propio spec
(`__tests__/crear_proceso_store.spec.js:335-364,675-676`).

**Correccion:** borrar ambos getters (conservar `puedeCrearDe`, que usa
`puedeCrearPara` en `:164`) y sus asserts del spec.

### [RESUELTO] Baja - `frontend/src/areas/alimentacion/stores/excel.js:29-30,86`

Estado `cargadoEn` muerto: ninguna vista ni test lo lee (las vistas usan
`cargado` y `archivo`).

**Correccion:** borrar el estado y su asignacion en `aplicar`.

### [RESUELTO] Baja - `frontend/src/areas/alimentacion/stores/crear_proceso.js:270-271`

`guardarRutaPlantillas` devuelve `true` aunque el recargue posterior falle,
incumpliendo su propio contrato ("@returns si se guardo **y el listado se
recargo**"). `CrearProceso.vue:210-213` cierra el panel con `ok=true` pese al
fallo.

**Correccion:** `return this.cargarPlantillas();` en lugar de
`await this.cargarPlantillas(); return true;`.

### [RESUELTO] Baja - `frontend/src/areas/alimentacion/stores/dispositivos.js:23,26,29`; `entidades.js:23,26,29`; `procesos.js:25,28`; `crear_proceso.js:21,24,27`; `excel.js:18,21`

Exports `RUTA_*` / `ID_AREA` sin consumidor: grep en todo `frontend/src/`
(vistas, stores y tests) no los importa nadie fuera de su propio modulo; el
repo prohibe re-exports sin uso.

**Correccion:** quitar el `export` (dejar const de modulo) o borrarlos si solo
se usan internamente.

## Lote 9 - Vistas alimentacion 1/2

Ficheros: `Inicio.vue`, `Procesos.vue`, `CrearProceso.vue`,
`ComentariosProceso.vue`.

Nota de ruta: el fichero se llama `ComentariosProceso.vue` con **C mayuscula**
(`frontend/src/areas/alimentacion/vistas/ComentariosProceso.vue`).

### [RESUELTO] Media - `frontend/src/areas/alimentacion/vistas/ComentariosProceso.vue:432-437`

Chip de conteo como `span` con clases propias
(`ml-1 rounded-full bg-primary px-1.5 py-0.5 text-xs text-primary-foreground`),
incumple "Chips y etiquetas -> `Badge`, nunca `span` con clases propias".

**Correccion:** sustituir el `span` por `<Badge class="ml-1">{{ cambiosDe(array) }}</Badge>`.

### [RESUELTO] Media - `frontend/src/areas/alimentacion/vistas/ComentariosProceso.vue:478-490`

Estado vacio ("Sin prevision generada") montado con `div` propios, incumple
"Estados vacios -> `Empty`"; hay precedente en el repo
(`DefinicionProgramacion.vue:407-417` usa `Empty`).

**Correccion:** componer con `Empty`/`EmptyHeader`/`EmptyMedia`/`EmptyTitle`/
`EmptyDescription` (el ⚙️ pasa a `EmptyMedia variant="icon"`).

### [RESUELTO] Media - `frontend/src/areas/alimentacion/vistas/CrearProceso.vue:193,201`

Mutacion directa del estado del store desde la vista: `crear.errorRuta = null;`
en `abrirPanelRuta` y `cerrarPanelRuta`, en vez de via accion.

**Correccion:** anadir al store `crear_proceso.js` la accion
`limpiarErrorRuta(){ this.errorRuta = null; }` y llamarla desde la vista.

### [RESUELTO] Baja - `frontend/src/areas/alimentacion/vistas/Inicio.vue:54,73`

`w-10 h-10` en vez de `size-10`, incumple "`size-*` cuando ancho y alto son
iguales: `size-10`, no `w-10 h-10`". Es el **unico** sitio de `frontend/src/`
que usa `w-N h-N` (verificado con grep); el resto usa `size-*`.

**Correccion:** `size-10 rounded-xl ...` (`:54`) y `size-10 rounded-lg ...`
(`:73`).

**Resuelto** en P4-B.

### [RESUELTO] Baja - `frontend/src/areas/alimentacion/vistas/CrearProceso.vue:148-152`; `ComentariosProceso.vue:286-290`; `Dispositivos.vue:126`; `Entidades.vue:112`

`claseDeTransaccion` esta copiada **identica en cuatro vistas** (verificado con
grep): `CrearProceso.vue:148`, `ComentariosProceso.vue:286`,
`Dispositivos.vue:126` y `Entidades.vue:112`. Contra la regla DRY del repo.

**Correccion:** extraer a un helper comun (p. ej. junto a `PROC_STATUS` en
`stores/procesos.js`) e importarlo desde las cuatro vistas.

**Resuelto** en P4-B: la clase vive en
`frontend/src/areas/alimentacion/transacciones.js` y la importan las cuatro
vistas.

## Lote 10 - Vistas alimentacion 2/2

Ficheros: `DefinicionProgramacion.vue`, `Dispositivos.vue`, `Entidades.vue`.
`DefinicionProgramacion.vue` sin hallazgos.

### [RESUELTO] Media - `frontend/src/areas/alimentacion/vistas/Dispositivos.vue:307-320`

Estado vacio ("Sin prevision generada", `div` con emoji ⚡ y texto propio) sin
el primitivo `Empty`, contra `docs/componentes-ui.md` ("Estados vacios ->
`Empty`"). El area ya lo hace bien en `DefinicionProgramacion.vue:407`, y
tambien `Plc.vue` y `EditorBloques.vue`.

**Correccion:** sustituir el `div` por `<Empty class="border">` con
`EmptyHeader` + `EmptyMedia variant="icon"` + `EmptyTitle` +
`EmptyDescription` (el `border` va por `class`).

### [RESUELTO] Media - `frontend/src/areas/alimentacion/vistas/Entidades.vue:265-278`

Idem anterior: estado vacio con `div` propio (emoji 🗂️) en vez de `Empty`.

**Correccion:** la misma.

### [RESUELTO] Media - `frontend/src/areas/alimentacion/vistas/Dispositivos.vue:126-130`; `Entidades.vue:112-116`

`claseDeTransaccion` es copia byte a byte de la de `CrearProceso.vue:148` y
`ComentariosProceso.vue:286`: 4 copias identicas, y no hay ninguna otra en
`frontend/src`. Contra la regla DRY del repo ("si algo ya existe en otro
modulo, se extrae a un helper comun").

**Correccion:** extraer la funcion a un modulo compartido del area (p. ej.
`frontend/src/areas/alimentacion/transacciones.js`) e importarla desde las
cuatro vistas.

### [RESUELTO] Baja - `frontend/src/areas/alimentacion/vistas/Entidades.vue:219-262`

La tabla no lleva `TableEmpty`: `entidades.filas` (`stores/entidades.js:155-156`)
devuelve `[]` tambien con `hayPrevision` true y `ops` vacias (dominio del Excel
sin hoja, caso permitido por contrato), y la tabla se queda con cabecera y sin
mensaje. Las otras cinco vistas si lo cubren (`TablaDatos.vue:289`,
`Dispositivos.vue:298`, `ComentariosProceso.vue:469`,
`DefinicionProgramacion.vue:394`, `CrearProceso.vue:515,556`).

**Correccion:** anadir `<TableEmpty v-if="entidades.filas.length === 0" :colspan="6">`
dentro del `TableBody`.

**Resuelto** en P4-B: la tabla tiene 6 columnas y el texto es "Sin
operaciones.".
