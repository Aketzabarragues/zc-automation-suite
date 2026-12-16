---
description: "Guia canonica de diseno y composicion de vistas del frontend: la anatomia estandar de una vista (contenedor raiz, tarjeta pura, accion en CardAction, estado vacio, error y exito), las reglas de tablas, desplegables y controles, la politica de data-testid durante el refactor, el checklist de aceptacion y el orden de migracion de las vistas del area de alimentacion."
read_if: "Antes de crear una vista nueva, de refactorizar o revisar una vista existente del frontend, de tocar el markup de una tarjeta, un boton de accion, un aviso, un estado vacio o una tabla, o de migrar una vista al patron puro de shadcn-vue."
---

# Guia de diseno y composicion de vistas

Como se compone una vista del frontend. La referencia son
`frontend/src/nucleo/vistas/Plc.vue` y `frontend/src/nucleo/vistas/Logs.vue`:
las dos vistas ya migradas al patron puro de `shadcn-vue` y el modelo que
toda vista nueva debe seguir.

Esta guia es la mitad "vista" de las reglas. La mitad "primitivo" esta en
[`componentes-ui.md`](componentes-ui.md): que primitivos hay, como se anaden
y que prohiben. El registro de lo que cambio en la migracion esta en
[`CAMBIOS_VISUALES.md`](CAMBIOS_VISUALES.md).

## 1. Anatomia de una vista

### 1.1 El contenedor raiz

```vue
<div class="mx-auto flex w-full max-w-6xl flex-col gap-5" data-testid="vista-...">
```

- Flujo vertical, `max-w-6xl`, `mx-auto`, `gap-5`. Es el contenedor de
  `Plc.vue:105` y `Logs.vue:133`.
- **NUNCA** `items-center justify-center p-8`: eso centra la vista en
  vertical y rompe el ritmo del resto de la app.
- **NUNCA** un scroll vertical propio. El scroll vertical UNICO de la
  aplicacion vive en el `main` de `frontend/src/App.vue`. Una vista no anade
  `overflow-y-auto` a su raiz.
- Entre tarjetas, la separacion la da el `gap` del contenedor. **NUNCA** un
  `Separator` estructural ni un `border-t`/`border-b` entre bandas: son
  superficies, no lineas. (Un `Separator` DENTRO de un bloque de contenido,
  como entre subsecciones de un formulario, si es legitimo.)
- Si la vista necesita crecer con su contenido, la cadena es
  `flex-1 min-h-0` en la raiz y `flex-1` en la `Card`, como en
  `frontend/src/nucleo/vistas/EditorBloques.vue:616`.

### 1.2 La cabecera de la vista

La miga del topbar ya dice en que vista esta el operario
(`frontend/src/nucleo/componentes/ShellTopbar.vue:60`): **una vista no
repite el nombre de la vista en una cabecera propia.** El titulo y el
subtitulo de la referencia (`Plc.vue:107-113`) son una excepcion
deliberada, para las vistas del shell.

Cuando la vista tenga varias tarjetas, cada una lleva su propio titulo en
el `CardTitle`. No hay `<h2>` ni `<h3>` sueltos por la vista: el titulo de
una tarjeta es el `CardTitle`.

### 1.3 La tarjeta pura

```vue
<Card>
  <CardHeader>
    <CardTitle class="flex items-center gap-2">
      <PlugIcon class="size-4" />
      Estado de TIA Portal
    </CardTitle>
    <CardDescription>Worker del backend y sesion con TIA Portal.</CardDescription>
    <CardAction class="flex flex-wrap items-center gap-2">
      <Button type="button" variant="outline" size="sm">Conectar</Button>
    </CardAction>
  </CardHeader>
  <CardContent>
    ...
  </CardContent>
</Card>
```

Lo que impone cada primitivo (leido de `frontend/src/components/ui/card/`):

| Primitivo | Clases que impone | Lo que significa para la vista |
|---|---|---|
| `Card` | `bg-card text-card-foreground gap-4 overflow-hidden rounded-xl py-4 ring-1 flex flex-col` | No lleva `px-4`: el padding horizontal lo dan `CardHeader` y `CardContent`. El `overflow-hidden` es lo que recorta el pie de la tarjeta si la vista no deja espacio. |
| `CardHeader` | `px-4 grid auto-rows-min items-start has-data-[slot=card-action]:grid-cols-[1fr_auto] has-data-[slot=card-description]:grid-rows-[auto_auto]` | Es una GRID. Con `CardAction` presente, el titulo y la descripcion se estrechan en la primera columna. |
| `CardTitle` | `text-base leading-snug font-medium` | El tamano sale del primitivo. No se pisa con `text-lg` ni `font-bold`. |
| `CardDescription` | `text-muted-foreground text-sm` | Es la unica jerarquia de subtitulo de la tarjeta. |
| `CardContent` | `px-4` | Sin padding vertical: el ritmo lo da el `gap-4` de la `Card`. |
| `CardAction` | `col-start-2 row-span-2 row-start-1 self-start justify-self-end` | Va DENTRO del `CardHeader`, como hermano del `CardTitle` y del `CardDescription`. |
| `CardFooter` | `bg-muted/50 rounded-b-xl border-t p-4 flex items-center` + la `Card` hace `has-data-[slot=card-footer]:pb-0` | Es el sitio de la ACCION PRIMARIA de la tarjeta: aplicar un lote, editar, cerrar. Con `class="justify-between"` lleva la nota a la izquierda y el boton a la derecha (`frontend/src/nucleo/vistas/EditorBloques.vue:835-847`). |

Reglas que se cumplen en la referencia y no se negocian:

- **El padding lo da el primitivo.** La `Card` raiz NO lleva `p-4`, ni `p-0`;
  el `CardHeader` y el `CardContent` NO llevan `p-0`. Anularlo es markup
  propio.
- **`Card` es una superficie VERTICAL.** No se estira en `flex-row` para
  hacer una fila: eso obliga a anular el `p-0` del `CardHeader` y a
  reinventar la rejilla. Una fila de icono + texto + accion es un `Item`.
- **Todo `Button` lleva `type="button"` explicito.** El primitivo no pone
  `type`.
- **`variant="default"` es el boton de marca** (el azul que escribe en TIA).
  `variant="destructive"` NO se usa: su `--color-destructive` esta mapeado a
  un rojo palido inservible como boton.
- Los iconos van de `@lucide/vue`, con `data-icon="inline-start"` cuando
  preceden al texto.
- Las clases de color de dominio (`bg-red-500`, `text-green-600`, ...)
  estan PROHIBIDAS: los estados salen de los tokens semanticos
  (`text-primary-texto`, `text-warning`, `text-destructive`,
  `text-destructive-texto`, `text-success`, `text-muted-foreground`).

### 1.4 La regla de `CardAction`

`CardAction` es para **botones de accion cortos y contadores**:

- un boton ("Generar Prevision", "Conectar"),
- un grupo de botones short (`Plc.vue:123-154`),
- un contador o una insignia (`Plc.vue:221-223`, `Logs.vue:142-144`).

Cuando el control **estreche en exceso el `CardDescription`**, se saca de la
cabecera y se pone **dentro del `CardContent`, encima de la tabla o de la
lista**. Es el patron de `Logs.vue:159-177`: el filtro por nivel son cinco
opciones, y en la `CardAction` aprieta el titulo a 1024px, asi que va en
una fila de herramientas sobre la lista.

Aplica igual a un **resumen extenso de diff**: el resumen de dispositivos
(`dispositivos-resumen`) es un `CardDescription` largo con el boton al lado;
si se aprieta, pasa a una linea propia en el `CardContent`.

### 1.5 Estado vacio

El estado vacio va en **su propia `Card`**, con `Empty` dentro:

```vue
<Card v-else-if="tia.conectado">
  <CardContent>
    <Empty data-testid="plc-vacio">
      <EmptyHeader>
        <EmptyMedia variant="icon">
          <PackageOpenIcon />
        </EmptyMedia>
        <EmptyTitle>Selecciona un PLC primero.</EmptyTitle>
        <EmptyDescription>Pulsa "Actualizar" para escanear el PLC seleccionado.</EmptyDescription>
      </EmptyHeader>
    </Empty>
  </CardContent>
</Card>
```

- **CERO emojis.** Solo iconos de `@lucide/vue` en `EmptyMedia variant="icon"`.
  Un emoji a `text-5xl opacity-40` es la marca de la deuda visual.
- El `Empty` va con su `Card` propia (`Plc.vue:267-281` y `368-389`), no
  mezclado con la tabla: si hay tabla, la tabla manda; si no hay, la tarjeta
  del vacio la sustituye.
- El `data-testid` del vacio se conserva.

### 1.6 Errores

Los errores son el primitivo `Alert`, nunca un `div`:

```vue
<Alert variant="destructive" data-testid="...">
  <CircleXIcon />
  <AlertTitle>No se pudo generar la prevision</AlertTitle>
  <AlertDescription>{{ error }}</AlertDescription>
</Alert>
```

- La variante `destructive` pinta `text-destructive` sobre `bg-card`; el
  `AlertTitle` hereda ese color y el `AlertDescription` lo recibe al 90%
  (`*:data-[slot=alert-description]:text-destructive/90`).
- **El icono no lleva clase de color**: el `Alert` impone
  `*:[svg]:text-current` a sus hijos SVG, asi que hereda el color del
  `Alert`. Solo hay que envolverlo si el color es distinto del del
  `Alert` (ver 1.7).
- Si el aviso lleva superficie tintada, se pisan las clases: `cn` deja que
  la clase que pase por `class` gane.
- Si el error tiene un boton de cierre o una accion, va en `AlertAction`
  (posicionado en la esquina por el primitivo).
- El `Alert` lleva `role="alert"` implicito: el lector de pantalla lo
  anuncia sin trabajo extra.
- **NUNCA** `div.bg-card.border.border-border.rounded.p-3`.

### 1.7 Feedback de exito

El patron unico para las siete vistas. **`Alert` neutro con icono de
exito en `text-success`**:

```vue
<Alert data-testid="...">
  <span class="text-success">
    <CircleCheckIcon />
  </span>
  <AlertTitle>Aplicado correctamente</AlertTitle>
  <AlertDescription>{{ detalle }}</AlertDescription>
</Alert>
```

- **El color va en el envoltorio, no en el icono.** El `Alert` impone
  `*:[svg]:text-current` a sus hijos SVG: una clase de color puesta en el
  propio icono se pierde. Se envuelve en un `<span>` con la clase. El
  precedente de esa forma esta en
  `frontend/src/nucleo/componentes/FaceplateProgreso.vue:148-155`, que
  envuelve el icono del estado en un `<span>` con la clase; ahi la clase es
  `text-green-500`, que el guard `tokens_semanticos` deja pasar por ser un
  token del proyecto. En las vistas del area la clase es `text-success`,
  para que el estado se pinte con el token semantico.
- El icono sin clase `size-` la recibe del primitivo
  (`*[svg:not([class*=size-])]:size-4`): no hay que darle tamano.
- `Alert` neutro = variante `default` = `bg-card text-card-foreground`.
- Cuando el exito es un bloque con contenido denso (el resultado de crear
  un proceso, con sus transacciones y su compilacion), se usa
  **`Card` + `CardContent`** y el texto en `text-success`. Las dos formas
  son validas; lo que NO es valido es el `div` cocido de antes.
- `Alert` NO tiene variante de exito: no existe `variant="success"`.

## 2. Tablas, desplegables y controles

### 2.1 Tablas

- Se usa `Table` con sus sub-primitivos (`TableHeader`, `TableBody`,
  `TableRow`, `TableHead`, `TableCell`, `TableEmpty`) dentro de un
  `div.overflow-auto` de la vista. La regla completa esta en
  [`componentes-ui.md`](componentes-ui.md#tablas-regla-obligatoria).
- El `TableHeader` lleva `class="sticky top-0 bg-muted"` (el `text-xs
  uppercase` era cocido: el `TableHead` del primitivo ya pone su color y su
  tamano).
- **El contenedor de la tabla lleva un minimo fijo de la escala de
  Tailwind** (`min-h-56` = 224px, `min-h-72` = 288px), NUNCA `min-h-0`: con
  `min-h-0` los hermanos de flex le quitan la altura y la tabla se queda en
  una franja de 52px con 150 filas. La referencia lo usa en
  `frontend/src/nucleo/vistas/EditorBloques.vue:742` (`min-h-72`, el arbol) y
  `:934` (`min-h-56`, la tabla).
- `min-h-[14rem]` esta PROHIBIDO: el guard de medidas veta cualquier `[..]`
  con unidad.
- El tope, si hace falta, va contra `100vh` con `calc`, nunca en `%` (el
  porcentaje se resuelve contra la `Card`, que crece con el contenido).
- **NUNCA** dos barras de scroll: si la tabla ya scrollea en su
  contenedor, el contenedor de la tabla no lleva `overflow-x-auto` extra.
- Para las tablas de solo lectura con filtro, orden y paginacion se REUSA
  `frontend/src/nucleo/componentes/TablaDatos.vue`, sin envoltorios
  redundantes ni alturas fijas.
- `TableEmpty` es el estado vacio de la tabla: `Sin operaciones.`, no un
  `Empty` a parte.

### 2.2 Desplegables

- `Select`, `DropdownMenu`, `Tooltip`, `Sheet` y `AlertDialog` van por
  portal al `body` con `z-50`, como los trae el primitivo (los cinco montan
  su contenido con `Portal`/`Teleport` de reka-ui). No se toca su `z-index`
  ni su mounting.
- `Collapsible` NO es un overlay: se despliega en sitio, dentro del flujo.
  Por eso puede tocar el `overflow` de su contenedor, y por eso no se usa
  para overlays.
- Un desplegable NUNCA rompe la `Card` con `overflow-visible`: la `Card`
  tiene `overflow-hidden` y es correcta. El problema aparece si se pone
  `overflow-visible` a la `Card` para que un menu se vea: eso recorta el pie.
  El menu sale por el portal, no por la tarjeta.
- El repo NO tiene primitivo `Combobox` ni `Popover`: los desplegables son
  `Select`, `DropdownMenu`, `Tooltip`, `Sheet`, `AlertDialog` y
  `Collapsible`. Un buscador con escritura va con `Input` +
  `DropdownMenu`, no con un primitivo inexistente.

### 2.3 Tarjetas pulsables

**NUNCA** se disfraza un `Button` de tarjeta:

```vue
<!-- PROHIBIDO: h-auto neutraliza el alto pero ni el radio ni la fuente -->
<Button class="h-auto justify-start rounded-lg p-3 text-left flex flex-col items-start">
  <span class="text-2xl">🏗️</span>
  <span class="text-sm font-semibold">Crear proceso completo</span>
</Button>
```

El `Button` del primitivo impone `text-sm font-medium` y su radio: con
`h-auto` el boton se ve mas grande y mas grueso de lo que deberia.

Las tres formas correctas de una superficie pulsable:

1. **`Item` con `as="button"`**, dentro de un `ItemGroup`. El primitivo
   `Item` acepta `as` (`frontend/src/components/ui/item/Item.vue`), asi que
   la fila puede ser el propio boton. Es la forma de una fila pulsable que
   no es una eleccion exclusiva. El arbol de bloques
   (`frontend/src/nucleo/vistas/EditorBloques.vue:745-763`) es el precedente
   de `Item` + `ItemGroup`, pero ahi el `Item` NO lleva `as`: envuelve un
   `Collapsible`, que ya aporta el boton del chevron. Para una fila que sea
   el boton, anadir `as="button"`.
2. **`Card` interactiva** con un `Button` (o un `Item`) dentro.
3. **`ToggleGroup` con `ToggleGroupItem`** cuando las filas son una
   eleccion exclusiva (la lista de PLCs,
   `frontend/src/nucleo/vistas/Plc.vue:227-263`). Es el precedente de
   `Plc.vue` para una superficie pulsable: el `ToggleGroupItem` es el boton,
   con `h-auto` y su contenido de varias lineas, y el estado activo se
   marca con `data-[state=on]:`, no con una clase cocida.

Al usar `Item` hay que compensate lo que el primitivo no trae:

- `Item` trae `rounded-lg` + `border` y NO trae `cursor-pointer`: se anade
  a mano. Tampoco trae barra de acento; si una fila la necesita, es un
  elemento propio de la vista (el arbol de bloques marca el estado con
  `data-[state=on]:`, no con una barra).
- **`divide-y` NO funciona sobre filas `Item`**: la regla generada vive en
  `:where(.divide-y > :not(:last-child))` (especificidad 0) y cualquier
  utility de borde propia de la fila la gana. El divisor se pinta con un
  borde inferior por fila con sufijo importante (`border-b! border-border`
  en todas salvo la ultima).
- `ItemGroup` trae `gap-4`, y `twMerge` NO fusiona `gap-0!` con `gap-4`:
  conviven y gana el importante (`ItemGroup class="gap-0!"`).
- `ItemMedia variant="icon"` no trae `size-8 rounded-lg bg-muted` (solo el
  tamano del svg): se anade a mano.

### 2.4 Medidas

El guard de medidas prohibe, fuera de `frontend/src/components/ui/`:

- cualquier clase con `[..]` y una unidad (`px`, `rem`, `em`, `vh`, `vw`,
  `ch`, `pt`) o un `%`: `text-[10px]`, `min-h-[14rem]`, `h-[46px]`.
- un `style` inline con valores en pixeles.

Se usan las escalas de Tailwind (`p-2`, `w-64`, `text-xs`, `min-h-56`).
Los valores arbitrarios SIN unidad (`data-[state=on]`) no son medidas y no
fallan.

## 3. Politica de tests y `data-testid`

### 3.1 Lo que se preserva

- **Todos los `data-testid`.** Son el contrato entre la vista y su spec.
- **Los `data-test` legacy.** `frontend/src/areas/alimentacion/vistas/CrearProceso.vue`
  los mantiene: `procesos-crear-configure-path` (el boton, L249),
  `procesos-crear-path-modal` (el panel, L270) y
  `procesos-crear-path-save` (el boton de guardar, L292). Son legado de
  `main`; el spec comprueba los dos primeros
  (`frontend/src/areas/alimentacion/__tests__/crear_proceso.spec.js:287`
  y `:295`). No se tocan.
- **El orden contractual de los elementos** donde el spec lo exija: las
  tarjetas de `frontend/src/areas/alimentacion/vistas/Inicio.vue` deben
  seguir en el orden `["def", "disp", "ent", "proc"]`, que es el del menu
  del area (`frontend/src/areas/alimentacion/index.js`) y lo comprueba
  `frontend/src/areas/alimentacion/__tests__/inicio.spec.js:29`.
- **Los testids que genera un componente, no la vista.**
  `frontend/src/nucleo/componentes/DialogoConfirmacion.vue:78-108` genera
  `${prefijo}-confirmar-fondo`, `-confirmar-dialogo`, `-confirmar-texto`,
  `-confirmar-no` y `-confirmar-si` a partir del `prefijo` que le pasa cada
  vista (`dispositivos`, `entidades`, `procesos`, `crear-proceso`).

### 3.2 Cuando el spec aserta markup pre-shadcn

Un spec puede estar asertando markup que ya no existe (el `<h2>` manual de
la cabecera, el `flex-none` de la raiz, el `min-h-56 overflow-auto` del
antiguo layout con scroll interno). Cuando la vista migra al patron puro,
**el selector del spec se actualiza junto con la vista**:

- se cambia el selector al markup nuevo (`CardTitle` en vez de `h2`),
- **las aserciones funcionales y de estado se mantienen intactas**: el texto
  que se comprueba, el `data-testid`, el numero de filas, el estado
  deshabilitado, la navegacion.

Ejemplos reales (specs del area de alimentacion):

| Asercion antigua | Que se comprueba | Al migrar |
|---|---|---|
| `wrapper.find('h2').text()` | el texto de la cabecera | pasa a `CardTitle` (o se mantiene el `h2` si el texto es parte del contrato) |
| `raiz.classes()` contiene `flex-none` y NO `min-h-0` | que la raiz crece con su contenido | se mantiene: el modelo de altura no cambia |
| `min-h-56` + `overflow-auto` en el contenedor de tabla | que la tabla no se aplasta | se mantiene: es la regla de la seccion 2.1 |
| `text()` con "Sin prevision generada." | el texto del estado vacio | se mantiene: el texto no es markup |

Lo que NO se hace: relajar la asercion para que pase sin cambiar el
markup, ni borrar el `data-testid` para que el spec deje de encontrarlo.

### 3.3 Los cuatro guards

`npm test` en `frontend/` los ejecuta. Todo cambio de vista tiene que
pasarlos:

| Guard | Que garantiza |
|---|---|
| `imports_guard` | ningun `@import` de CSS de `node_modules` (el CSS se vendoriza en `frontend/src/assets/`) y ningun icono de `lucide-vue-next` (los iconos van de `@lucide/vue`) |
| `controles_guard` | ningun `<button>`, `<select>`, `<textarea>`, `<table>` o `<input>` nativo fuera de los primitivos |
| `medidas_guard` | ninguna clase con medida arbitraria con unidad ni `style` inline en px |
| `tokens_semanticos` | ninguna clase de paleta cruda (`bg-`/`text-`/`border-`/`ring-` con red, green, amber, blue... y tono) fuera de `frontend/src/components/ui/` |

Los guards usan excepciones por MARCADOR estable (fichero + fragmento de
codigo, nunca un numero de linea). Si el marcador deja de existir, el guard
falla: hay que borrar la excepcion.

## 4. Checklist de aceptacion

### 4.1 Por vista

- [ ] El contenedor raiz es `mx-auto flex w-full max-w-6xl flex-col gap-5`
      (o el `flex-1 min-h-0` de la cadena de altura). Sin `items-center
      justify-center p-8` y sin scroll vertical propio.
- [ ] No hay `Separator` ni `border-t`/`border-b` estructurales entre
      bandas: la separacion la da el `gap`.
- [ ] La vista no repite el nombre de la vista en una cabecera propia (la
      miga del topbar ya lo dice).
- [ ] Cada tarjeta es `Card` > `CardHeader` > (`CardTitle` + `CardDescription`
      + `CardAction`) > `CardContent`, sin `p-4` en la `Card` ni `p-0` en el
      header o el content.
- [ ] Los botones de accion cortos y los contadores estan en `CardAction`.
- [ ] Los controles largos (filtros, buscadores, resumenes extensos) estan
      en el `CardContent`, encima de la tabla.
- [ ] La accion primaria de la tarjeta (aplicar, cerrar) esta en
      `CardFooter`, con `class="justify-between"` cuando lleva una nota a la
      izquierda (`frontend/src/nucleo/vistas/EditorBloques.vue:835-847` es
      la referencia).
- [ ] Todo `Button` lleva `type="button"`.
- [ ] No hay `div` con `bg-card border rounded p-3` donde deba ir un `Alert`.
- [ ] Todo error es un `Alert` con `AlertTitle`/`AlertDescription`, y con
      `AlertAction` si tiene cierre.
- [ ] Todo estado vacio es un `Empty` en su propia `Card`, con `EmptyMedia`
      de icono lucide y CERO emojis.
- [ ] Todo exito usa el patron de la seccion 1.7.
- [ ] Los iconos vienen de `@lucide/vue`; no hay emoji como icono de boton.
- [ ] Los colores de estado salen de los tokens semanticos.
- [ ] El contenedor de la tabla tiene minimo fijo de la escala (`min-h-56`),
      sin `[..]` con unidad y sin `%`.
- [ ] No hay dos barras de scroll donde sobra una.
- [ ] Los `data-testid` siguen intactos, y el orden contractual se mantiene.
- [ ] `npm test` pasa (los 4 guards y los specs de la vista).
- [ ] `npm run build` pasa.
- [ ] Comprobacion visual con el modo demo (`?demo=1`) y medicion del DOM
      (`getBoundingClientRect().height`, `getComputedStyle().borderRadius`),
      no de la captura.

### 4.2 Medicion visual

- El modo demo arranca la SPA sin backend Flask. Se entra por
  `[data-area-key="..."]` (la CLAVE, no la etiqueta) y los items del shell
  se localizan por `button[data-testid="sidebar-plc"]`.
- Lo que el demo **NO** puede pintar: las tablas de diff de dispositivos y
  entidades, y `CrearProceso` (necesitan una prevision del backend, que
  necesita TIA Portal real). Para esas, la verificacion es por codigo (el
  HTML es el mismo) y, en un entorno con TIA, en vivo.
- La medicion que vale es la del DOM, no la de las capturas: el antialiasing
  de los bordes mete 1-2px de falso positivo.
- El `main` que scrollea es el INTERNO (`document.querySelectorAll('main')[1]`),
  con `overflow-y: auto` computado. El externo da `overflow-y: hidden` y hace
  creer que el contenido es inalcanzable. En `frontend/src/App.vue` hay un
  solo `<main>` (L74), pero el `SidebarInset` de shadcn-vue envuelve el
  contenido en otro: por eso hay que contar.

## 5. Orden de migracion de las vistas del area de alimentacion

Las siete vistas de `frontend/src/areas/alimentacion/vistas/`. Se migran de
mas sencilla a mas compleja, en commits de 1-2 ficheros:

| # | Vista | Que hay que cambiar | Lo que el spec fija |
|---|---|---|---|
| 1 | `Inicio.vue` | contenedor raiz, `Card` horizontal, `CardAction`, iconos lucide, emojis fuera | el ORDEN de las tarjetas y el `data-testid` de cada boton |
| 2 | `Entidades.vue` | `Alert` del error, tarjetas de N_MAX, contenedor de tabla, transacciones, boton de aplicar | el texto del resumen y del estado vacio |
| 3 | `Dispositivos.vue` | lo mismo, mas las pestanas por tipo y el `Empty` en su propia `Card` | el texto del resumen y de las pestanas |
| 4 | `Procesos.vue` | `Alert` del banner, tarjetas de accion como `Item`/`Card`, scroll de la `Card` | los `:title` de los botones deshabilitados y la ausencia de `procesos-contenido` sin modo |
| 5 | `DefinicionProgramacion.vue` | `Alert` del error (con `AlertAction`) y de los avisos, contenedor de tabla, `Separator` (a medir antes de quitarlo), emojis de boton | el texto de cada `definicion-pestana-*` y del error |
| 6 | `ComentariosProceso.vue` | `CardHeader`/`CardTitle`/`CardAction`, tarjetas de N_MAX, tabla, `Empty`, transacciones | el texto de la cabecera y del `procesos-bloques-tia` |
| 7 | `CrearProceso.vue` | `CardHeader`/`CardAction`, panel de ruta, 3 contenedores de tabla, resultado, `h3` -> `CardTitle` | el `h2` y su texto, `flex-none` sin `min-h-0`, `min-h-56` + `overflow-auto`, y los `data-test` legacy |

Los pasos 2 y 3 fijan el ritmo de las superficies cocidas (el `Alert` de
error, el contenedor de tabla, el bloque de transacciones) que los pasos 6 y
7 reutilizan: conviene hacerlos antes.

Al final, un paso de barrido para lo que este repetido en varias vistas:

- el `TableHeader` con `sticky top-0 bg-muted text-xs uppercase` (en cinco
  vistas),
- el bloque de transacciones (en cuatro),
- la tarjeta de N_MAX (en tres),
- el contenedor de tabla cocido (en cinco).

Si de eso sale un componente compartido, va en
`frontend/src/nucleo/componentes/`: no existe `areas/alimentacion/componentes/`.

## 6. Lo que esta fuera de alcance

- El frontend **no tiene router**: la vista activa es estado
  (`frontend/src/nucleo/stores/areas.js`), no URL. Pedir rutas por URL es
  trabajo nuevo, no una migracion.
- `frontend/src/components/ui/**` esta tal cual lo genero el CLI de
  `shadcn-vue`. La unica personalizacion es `table/Table.vue`, sin
  `overflow-x-auto` en el contenedor. Regenerar primitivos con el CLI
  borra esa personalizacion: el procedimiento esta en
  [`componentes-ui.md`](componentes-ui.md).
- Los smokes contra TIA real los lanza el operario, en una maquina virtual
  con TIA y sobre una copia de PRUEBA del proyecto. El agente no toca TIA.
