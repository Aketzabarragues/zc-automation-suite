# Componentes de shadcn-vue

## Que es

La UI usa los primitivos de shadcn-vue instalados con el CLI en
`frontend/src/components/ui/`, con el tema neutro por defecto del CLI. La
app esta 100% alineada con el registro actual `reka-nova` de shadcn-vue
(CLI `npx shadcn-vue@latest`): los primitivos son los que genera el
registro hoy y se regeneran con el CLI, no se editan a mano (la unica
excepcion deliberada es el contenedor de `Table.vue`, ver "Tablas: regla
obligatoria"). Las vistas y los componentes de la aplicacion siguen las
reglas de composicion de "Reglas de composicion". Los colores de dominio
salen de los tokens semanticos del tema (`frontend/src/style.css`): el
guard `tokens_semanticos` no deja clases de paleta cruda fuera de
`src/components/ui/` y los tests.

Este documento es la mitad "primitivo". La mitad "vista" (anatomia de una
vista, tarjetas, estados vacios, errores, tablas, politica de `data-testid`
y checklist de aceptacion) esta en
[`GUIA_DISENO_VISTAS.md`](GUIA_DISENO_VISTAS.md).

## Como anadir un componente

```
cd frontend && npx shadcn-vue@latest add <componente>
```

El CLI detecta `frontend/src/style.css` y escribe el primitivo en
`frontend/src/components/ui/<componente>/`. `frontend/components.json` ya
existe: JavaScript (`"typescript": false`), Tailwind v4 (config vacia, CSS en
`src/style.css`), `baseColor: "neutral"`, `font: "geist-sans"`, estilo
`reka-nova`, alias `@/components/ui` y `utils` apuntando al paquete `cn`.

`cn` es el paquete npm oficial `cn` (shadcn-ui/cn, v0.5.2), declarado en
`dependencies` de `frontend/package.json`: **todos** los primitivos y las
vistas importan `import { cn } from "cn"`. Es lo que hace que el `class` que
se pasa por prop pise las clases del primitivo: `cn` reimplementa
clsx + tailwind-merge con su propio engine. `clsx` y `tailwind-merge` ya no
son dependencias directas (`class-variance-authority` conserva clsx como
transitiva) y `frontend/src/lib/utils.js` ya no existe. No se usa ningun
otro helper de clases.

Si el CLI no tiene red y no puede descargar el primitivo, **no se escriben
componentes a mano**: se para la tarea y se avisa. Un primitivo a mano no es
el mismo que el del CLI y rompe la regla de que `frontend/src/components/ui/**`
esta tal cual lo genero el CLI.

Al anadir o regenerar un primitivo con `--overwrite`, reaplicar la
personalizacion de `table/Table.vue`: quitar `overflow-x-auto` del
`div[data-slot="table-container"]`, que el CLI vuelve a poner y rompe el
`thead sticky` (ver "Tablas: regla obligatoria").

## Ficheros vendorizados

El CSS de los paquetes NO va por `@import` desde `node_modules`: en Windows
rompia el arranque, porque `@tailwindcss/vite` resuelve los imports de CSS
con `enhanced-resolve` sin la condicion `style`, y `shadcn-vue` solo exporta
su CSS con esa condicion (`Can't resolve 'shadcn-vue/tailwind.css'`).

`frontend/src/assets/` lleva el CSS de los paquetes copiado byte a byte, con
una cabecera que indica el origen y el comando para regenerarlo. `style.css`
lo referencia por ruta local:

- `shadcn-vue.css` — `node_modules/shadcn-vue/dist/tailwind.css` de
  `shadcn-vue@2.9.0`.
- `tw-animate.css` — `node_modules/tw-animate-css/dist/tw-animate.css` de
  `tw-animate-css@1.4.0`.
- `vue-sonner.css` — `node_modules/vue-sonner/lib/index.css` de
  `vue-sonner@2.1.0`, que es lo que exporta `vue-sonner/style.css`.

Al subir la version del paquete, regenerar despues de `npm install`:

```
cd frontend
cp node_modules/shadcn-vue/dist/tailwind.css src/assets/shadcn-vue.css
cp node_modules/tw-animate-css/dist/tw-animate.css src/assets/tw-animate.css
cp node_modules/vue-sonner/lib/index.css src/assets/vue-sonner.css
```

OJO: `npx shadcn-vue@latest add` reescribe `src/style.css` y devuelve el
import de la fuente remota de Google y el de `tw-animate-css`, que el guard
prohibe (la app tiene que funcionar sin red). Hay que quitarlos despues de
cada `add`.

`shadcn-vue` esta en `devDependencies` (`^2.9.0`): ya no hace falta en el
runtime de la app (los primitivos estan copiados en `src/components/ui/`),
solo para el CLI y para regenerar el CSS. El guard
`frontend/src/__tests__/imports_guard.spec.js` impide que un `@import` de
CSS vuelva a apuntar a un paquete: solo `tailwindcss` se permite; el resto
se vendoriza en `src/assets/`.

## Como usarlos

Import desde `@/components/ui/<componente>`:

```vue
import Button from "@/components/ui/button";
import Input from "@/components/ui/input";
```

- **Button**: variantes `default`, `secondary`, `outline`, `destructive`,
  `ghost`, `link`; tamanos `default`, `xs`, `sm`, `lg`, `icon`,
  `icon-xs`, `icon-sm`, `icon-lg`.
- **Input** (`@/components/ui/input`).
- **Textarea** (`@/components/ui/textarea`).
- **Select**: `Select`, `SelectTrigger`, `SelectContent`, `SelectItem`,
  `SelectValue` de `@/components/ui/select`. No es un `<select>` nativo.
- **Checkbox** con **Label** (`@/components/ui/checkbox`,
  `@/components/ui/label`): fuera de un `<form>` el checkbox no renderiza un
  `input[type=checkbox]`, se busca `[role="checkbox"]`.
- **Card**: `Card`, `CardHeader`, `CardTitle`, `CardDescription`,
  `CardContent`, `CardFooter` de `@/components/ui/card`.
- **Tabs**: `Tabs`, `TabsList`, `TabsTrigger`, `TabsContent` de
  `@/components/ui/tabs`.
- **Badge** (`@/components/ui/badge`).
- **Progress** (`@/components/ui/progress`).
- **Tooltip**: `Tooltip`, `TooltipTrigger`, `TooltipContent` de
  `@/components/ui/tooltip`; lo usa el propio `sidebar`
  (`SidebarMenuButton.vue`).
- **AlertDialog** (`@/components/ui/alert-dialog`): el dialogo de
  confirmacion de la app lo usa (`DialogoConfirmacion.vue`).
- **Separator** (`@/components/ui/separator`).
- **ScrollArea** (`@/components/ui/scroll-area`).
- **Breadcrumb** (`@/components/ui/breadcrumb`): lo usa `ShellTopbar.vue`.
- **Sheet**: `Sheet`, `SheetContent`, `SheetHeader`, `SheetTitle`,
  `SheetClose` de `@/components/ui/sheet`; lo usa el propio `sidebar`
  (`Sidebar.vue`).
- **Table** (`@/components/ui/table`): ver la seccion "Tablas".
- **Alert**: `Alert`, `AlertTitle`, `AlertDescription`, `AlertAction` de
  `@/components/ui/alert`; variantes `default` y `destructive`.
- **Empty**: `Empty`, `EmptyHeader`, `EmptyMedia`, `EmptyTitle`,
  `EmptyDescription`, `EmptyContent` de `@/components/ui/empty`;
  `EmptyMedia` tiene variantes `default` e `icon`. Lleva `border-dashed` pero
  NO el ancho de borde: para ver la caja punteada hay que pasar `border` por
  `class`.
- **Item**: `Item`, `ItemGroup`, `ItemMedia`, `ItemContent`, `ItemTitle`,
  `ItemDescription`, `ItemActions` de `@/components/ui/item`; `Item` tiene
  variantes `default`, `outline`, `muted` y tamanos `default`, `sm`, `xs`;
  `ItemMedia` tiene variantes `default`, `icon`, `image`.
- **DropdownMenu**: `DropdownMenu`, `DropdownMenuTrigger`,
  `DropdownMenuContent`, `DropdownMenuItem`, `DropdownMenuCheckboxItem`,
  `DropdownMenuLabel`, `DropdownMenuSeparator` de
  `@/components/ui/dropdown-menu`. Los items no llevan `variant`.
- **sidebar**: `SidebarProvider`, `Sidebar`, `SidebarInset`,
  `SidebarHeader`, `SidebarGroup`, `SidebarGroupLabel`, `SidebarGroupContent`,
  `SidebarMenu`, `SidebarMenuButton`, `SidebarTrigger` de
  `@/components/ui/sidebar`.
- **Skeleton** (`@/components/ui/skeleton`): placeholder de carga
  (`bg-muted rounded-md animate-pulse`); lo compone el propio `sidebar` en
  `SidebarMenuSkeleton.vue` (estado de carga del menu). Lo usa tambien la
  definicion de programacion mientras sube el Excel maestro.
- **Pagination** (`@/components/ui/pagination`): `Pagination`,
  `PaginationContent`, `PaginationItem`, `PaginationEllipsis`,
  `PaginationFirst`, `PaginationPrevious`, `PaginationNext`, `PaginationLast`
  de `@/components/ui/pagination`. `Pagination` es la raiz: lleva `page`
  (1-based), `itemsPerPage` y `total` (numero total de items, no de
  paginas), y emite `update:page`. Los numeros de pagina salen del slot
  `items` de `PaginationContent`, que es el que los expone.
- **Spinner** (`@/components/ui/spinner`): indicador de carga puntual
  (`size-4 animate-spin`). Sustituye a los caracteres que giraban a mano.
- **sonner** (`@/components/ui/sonner`): `Toaster` de `@/components/ui/sonner`;
  los avisos se lanzan con `toast()` de `vue-sonner`.

## Reglas de composicion

Reglas de la skill oficial de shadcn-vue, adaptadas a este repo. Cada regla
lleva el par incorrecto/correcto; donde la regla se desvia del repo, la
adaptacion va marcada. Los guards `imports_guard`, `controles_guard`,
`medidas_guard` y `tokens_semanticos` ya traducen a codigo parte de estas
reglas (ver "Los guards"): la regla y el guard son la misma cosa.

### Estilos y Tailwind

- `class` solo para layout. Colores y tipografia de un primitivo: primero
  `variant`, despues tokens semanticos (`bg-primary`,
  `text-muted-foreground`), al ultimo variables CSS. Nunca pisar el color del
  primitivo con `class`.
- El `--primary` y el `--destructive` de shadcn estan hechos para relleno
  (`bg-primary` + `--primary-foreground`), no para texto: como texto no
  pasan AA (el `--primary` de fabrica en oscuro da 2.03:1 sobre el card
  oscuro; el `--destructive` de fabrica en claro da 3.99:1 sobre el fondo
  tintado `bg-destructive/10`). Para texto estan los tokens del tema
  `--primary-texto` (`text-primary-texto`) y `--destructive-texto`
  (`text-destructive-texto`), con su contraste medido en
  `frontend/src/style.css`.
- Sin `space-x-*` / `space-y-*`: `flex` + `gap-*`.
- `size-*` cuando ancho y alto son iguales: `size-10`, no `w-10 h-10`.
- `truncate` en vez de `overflow-hidden text-ellipsis whitespace-nowrap`.
- Sin `dark:` manuales en vistas: los tokens ya resuelven el modo oscuro.
  (Los primitivos conservan las `dark:` del CLI; ver "Notas".)
- Sin `z-index` manual en overlays (Dialog, Sheet, AlertDialog, DropdownMenu,
  Popover, Tooltip, HoverCard): el apilado lo llevan ellos.
- Clases condicionales con `cn()`, no ternarios dentro del `class`.

Incorrecto:

```vue
<div class="space-y-2">
  <Button class="text-white bg-blue-600 w-10 h-10">
    <Icon class="overflow-hidden text-ellipsis whitespace-nowrap" />
  </Button>
</div>
```

Correcto:

```vue
<div class="flex flex-col gap-2">
  <Button variant="secondary" size="icon">
    <Icon />
  </Button>
</div>
```

Adaptaciones de esta seccion:

- Paleta cruda prohibida (la vigila `tokens_semanticos`), con la excepcion
  del token del proyecto `--color-green-500` (ver "Excepciones vivas").
- El `overflow-x-auto` que el CLI anade al contenedor de `Table.vue` es la
  unica excepcion deliberada de un primitivo (ver "Tablas: regla obligatoria").
- El `cn` es el paquete npm oficial `cn` (shadcn-ui/cn), el mismo que usa el
  registro actual: no hay wrapper propio en el repo. La clase que pasa por
  prop sigue pisando a la del primitivo (`cn` reimplementa tailwind-merge con
  su propio engine). Motivo de la alineacion total con el registro: el `diff`
  contra upstream queda limpio y no hay que mantener un helper en paralelo.

### Composicion

- Los items van dentro de su grupo: `SelectItem`/`SelectLabel` van en
  `SelectGroup`; `DropdownMenuItem`, `DropdownMenuLabel` y `DropdownMenuSub`
  van en `DropdownMenuGroup`; `CommandItem` va en `CommandGroup`.
- `Dialog`, `Sheet` y `Drawer` necesitan SIEMPRE titulo (`DialogTitle`,
  `SheetTitle`). Si el titulo no se ve, va con `class="sr-only"`.
- `Card` completo: `CardHeader`/`CardTitle`/`CardDescription`/`CardContent`/
  `CardFooter`. No volcar todo en `CardContent`.
- `Button` no tiene `isPending` ni `isLoading`: se compone con `Spinner` +
  `disabled`.
- `TabsTrigger` va SIEMPRE dentro de `TabsList`.
- `Avatar` siempre con `AvatarFallback`.

Incorrecto:

```vue
<Select>
  <SelectTrigger />
  <SelectContent>
    <SelectItem value="a" />
  </SelectContent>
</Select>

<DialogContent>
  <p class="text-lg">Titulo del dialogo</p>
</DialogContent>
```

Correcto:

```vue
<Select>
  <SelectTrigger />
  <SelectContent>
    <SelectGroup>
      <SelectLabel>Opciones</SelectLabel>
      <SelectItem value="a" />
    </SelectGroup>
  </SelectContent>
</Select>

<DialogContent>
  <DialogTitle class="sr-only">Titulo del dialogo</DialogTitle>
</DialogContent>
```

Nota del repo: `Avatar` no esta instalado todavia; cuando haga falta se
anade con el CLI, no a mano. `Spinner` si esta instalado y es lo que
componen los botones en carga.

Estado real del repo: la composicion se respeta en las vistas y los
componentes de la aplicacion. Quedan estas adaptaciones al registro, todas
deliberadas:

- Los `SelectItem` de los selectores van en un `SelectGroup` sin
  `SelectLabel`: cada selector es una lista de un solo grupo logico y la
  etiqueta no aporta nada.
- La `Card` del area de `areas/alimentacion/vistas/Inicio.vue` lleva su
  `CardTitle` y `CardDescription` con `text-sm` y `text-xs` explicitos:
  el primitivo pone `text-base` y `text-sm`, y la tarjeta es una tira
  horizontal densa que debe mantener su ritmo.
- La franja de `BannerConfig.vue` fija `bg-destructive` y `text-white` con
  `class`: la variante `destructive` del primitivo `Alert` pinta el texto
  en rojo sobre la tarjeta, y el banner es una franja solida (ver
  `docs/CAMBIOS_VISUALES.md`).

### Componente, no markup propio

Es la parte que mas afecta al repo: avisos, estados vacios, notificaciones,
separadores, placeholders y chips no son `div` con clases propias, son
componentes.

- Avisos (`callout`) -> `Alert`.
- Estados vacios -> `Empty`.
- Notificaciones -> `vue-sonner` (`toast()`), con `<Toaster />` y
  `import "vue-sonner/style.css"` montados UNA vez en el layout raiz.
- Separadores -> `Separator`, nunca `<hr>` ni `div class="border-t"`.
- Placeholders de carga -> `Skeleton`, nunca `div` con `animate-pulse`.
- Chips y etiquetas -> `Badge`, nunca `span` con clases propias.
- Listas paginadas -> `Pagination`, nunca botones con estilo propio hecho a
  mano.

Incorrecto:

```vue
<div class="border-t my-4" />
<span class="rounded bg-red-100 px-2">Activo</span>
<div class="animate-pulse h-4 w-32 bg-muted" />
```

Correcto:

```vue
<Separator class="my-4" />
<Badge>Activo</Badge>
<Skeleton class="h-4 w-32" />
```

Adaptaciones:

- El CSS de `vue-sonner` no puede importarse desde `node_modules`: el guard
  de imports lo prohibe (ver "Ficheros vendorizados"). Va vendorizado en
  `src/assets/vue-sonner.css` con el mismo procedimiento que los demas CSS,
  y `style.css` lo referencia por ruta local.
- `Pagination` esta instalado (`@/components/ui/pagination`) y lo usa el pie
  de `nucleo/componentes/TablaDatos.vue`: los numeros de pagina son
  navegables y el texto de pagina actual se conserva al lado.
- `Skeleton` esta instalado (`@/components/ui/skeleton`) y lo usa la
  definicion de programacion mientras sube el Excel maestro.
- `Spinner` esta instalado (`@/components/ui/spinner`) y sustituye a los
  caracteres que giraban a mano. Los estados de paso que no son carga (los
  caracteres estaticos de "hecho" o "error") no se tocan.

### Iconos

- En `Button`, el icono lleva `data-icon="inline-start"` o
  `data-icon="inline-end"`.
- Sin clases de tamano en los iconos que van dentro de un componente: el
  componente los dimensiona.

Incorrecto:

```vue
<Button>
  <Icon class="size-4 mr-2" /> Guardar
</Button>
```

Correcto:

```vue
<Button>
  <Icon data-icon="inline-start" /> Guardar
</Button>
```

Estado real del repo: los iconos que van dentro de un primitivo ya no
llevan clase de tamano. La regla a seguir es no ponerla: los `cva` de los
primitivos aplican `size-4` al svg salvo que ya lleve clase de tamano
(`[svg:not([class*=size-])]`), asi que el `size-4` manual es innecesario
salvo que se quiera otro tamano, y ese debe ser de la escala, no
arbitrario (ver "Los guards").

Quedan dos iconos con clase de tamano, y los dos son correctos: viven
en un `div`, `p` o `span` propios, no dentro de un primitivo
(`LockIcon` en `Plc.vue` y `CpuIcon` en `ShellTopbar.vue`).

Excepcion: `CardTitle` no auto-dimensiona el svg (su `cva` no lleva
`[svg:not([class*=size-])]`), asi que el icono de su titulo necesita
`size-4` explicito (`PlugIcon` en `Plc.vue`).

En `Button` el icono lleva `data-icon="inline-start"` o
`data-icon="inline-end"`: el registro los usa para reservar el hueco del
icono. En este repo los botones con icono ya lo llevan.

### Formularios

El repo aun no usa estos componentes; la regla queda documentada para cuando
se usen.

- Formularios con `FieldGroup` + `Field`, nunca `div` con `space-y-*` o
  `grid gap-*`.
- `InputGroup` con `InputGroupInput`/`InputGroupTextarea`; los botones dentro
  de un input van en `InputGroupAddon`.
- Conjuntos de 2-7 opciones -> `ToggleGroup`.
- `FieldSet` + `FieldLegend` para agrupar checkboxes/radios relacionados.
- Validacion: `data-invalid` en el `Field`, `aria-invalid` en el control, el
  mensaje en `FieldError`.
- El estado del formulario viene de una libreria de formularios (vee-validate,
  TanStack Form o Formisch), no del `Form`/`FormField` legacy de shadcn.

Incorrecto:

```vue
<div class="space-y-4">
  <div>
    <Label>Email</Label>
    <Input v-model="email" />
    <p class="text-red-500">Email obligatorio</p>
  </div>
</div>
```

Correcto:

```vue
<FieldGroup>
  <Field data-invalid>
    <FieldLabel>Email</FieldLabel>
    <InputGroup>
      <InputGroupInput v-model="email" aria-invalid />
    </InputGroup>
    <FieldError>Email obligatorio</FieldError>
  </Field>
</FieldGroup>
```

### Datos del registro reka-nova

- Los primitivos del registro traen clases `cn-font-heading` y
  `cn-menu-translucent` que NO estan definidas en ningun sitio del tema: no
  hacen nada. No buscarlas en `style.css`.
- El registro `reka-nova` genera los primitivos en TypeScript; el repo es
  JavaScript (`"typescript": false` en `components.json`). El CLI lo resuelve,
  pero el `diff` compara TS contra JS y parece enorme.

## Animacion de overlays

El registro actual anima los overlays (select, sheet, tooltip, alert-dialog,
dropdown-menu) con la variante nativa de Tailwind v4
`data-[state=open]:` / `data-[state=closed]:`. Las custom-variant
`data-open:` / `data-closed:` ya no las usa ningun primitivo; no
reintroducirlas si se toca un overlay. Verificado en navegador: los overlays
siguen animando (animation-name `enter`) y exponen `data-state="open"`.

`src/assets/shadcn-vue.css` sigue haciendo falta: sus custom-variant
`data-checked`, `data-disabled`, `data-active`, `data-horizontal` y
`data-vertical` y la utilidad `no-scrollbar` se siguen usando en los
primitivos (`checkbox`, `dropdown-menu`, `tabs`, `sidebar`, `scroll-area`) y
en vistas (`data-active` en `ShellSidebar.vue`).

## Tablas: regla obligatoria

Se usa el componente `Table` de `@/components/ui/table` con los
sub-primitivos `TableHeader`, `TableBody`, `TableRow`, `TableHead`,
`TableCell` y `TableEmpty` dentro del `div.overflow-auto` propio de la
vista:

```vue
<div class="overflow-auto ...">
  <Table>
    <TableHeader class="sticky top-0 bg-muted">
      <TableRow>
        <TableHead>...</TableHead>
      </TableRow>
    </TableHeader>
    <TableBody>
      <TableRow>
        <TableCell>...</TableCell>
      </TableRow>
    </TableBody>
  </Table>
</div>
```

Adaptacion deliberada del primitivo (el unico): el wrapper
`div[data-slot="table-container"]` de `Table.vue` NO lleva
`overflow-x-auto` (el CLI lo anade), se quedo en `class="relative w-full"`.
Con `overflow-x-auto` el scroll horizontal vive en el `div` y rompe el
`thead sticky` (medido en Chromium: la cabecera se iba a -199px al hacer
scroll); sin ella el sticky funciona y el scroll horizontal lo resuelve el
`overflow-auto` de la vista (una tabla de 1600px en un contenedor de 800px
hace scroll en la vista: `scrollWidth 1600 > clientWidth 798`). El
`<table>` que el primitivo genera (con sus clases `w-full caption-bottom
text-sm`) vive en `src/components/ui/`, exento del guard de controles.

## Prohibido

- Medidas arbitrarias con unidad en vistas y componentes propios (fuera de
  `src/components/ui/`): cualquier clase con `[..]` y una unidad (`px`,
  `rem`, `em`, `vh`, `vw`, `ch`, `%`), por ejemplo `text-[10px]`,
  `min-h-[14rem]`, y un `style` inline con valores en `px`. Se usan las
  escalas de Tailwind (`p-2`, `w-64`, `text-xs`, `min-h-56`).
- `font-*` sobre un control para imitar el diseno anterior: los primitivos
  ya llevan su fuente y su peso.
- Clases de paleta cruda (`bg-red-500`, `text-green-600`, ...): las vigila
  el guard `tokens_semanticos` en todo `src/` fuera de `src/components/ui/`
  y los tests; los estados salen de los tokens semanticos de
  `frontend/src/style.css`.
- Tokens legacy del tema anterior: `bg-surface*`, `text-ink*`,
  `border-line*`, `bg-shell*`, `text-on-shell*`, `text-accent`,
  `bg-accent`.
- Controles nativos (`<button>`, `<select>`, `<input>`, `<textarea>`,
  `<table>`) fuera de `src/components/ui/`.

## Excepciones vivas

No queda ningun control nativo en `src/` fuera de `src/components/ui/`: el
selector de ficheros de `DefinicionProgramacion.vue` usa el primitivo
`Input` (`type` y `accept` caen al input nativo por fall-through; el nodo
nativo se alcanza en `ref.$el`), asi que `EXCEPCIONES_INPUT` del guard de
controles esta vacia. Las excepciones vivas son:

- El chip de tipo de bloque de
  `frontend/src/nucleo/vistas/EditorBloques.vue` (`estiloTipo` y `COLORES_TIPO`):
  color de dominio del tipo de bloque, con los colores de TIA Portal en
  linea. Lleva excepcion por marcador estable en el guard de medidas y en
  el guard `tokens_semanticos`.
- `green-500`: el token del proyecto `--color-green-500` definido en
  `frontend/src/style.css`, no una clase de paleta cruda. shadcn no trae
  color de exito; lo usan el punto de estado del PLC (`Plc.vue`) y el
  icono de paso hecho del faceplate (`FaceplateProgreso.vue`). El guard
  `tokens_semanticos` lo reconoce como token del proyecto.

## Los guards

`frontend/src/__tests__/` lleva cuatro guards que vigilan todo `src/`
excepto `src/components/ui/` y los tests:

- **imports_guard**: todo `@import` de un `.css` de `src/` es local o
  `tailwindcss` (los CSS de paquetes se vendorizan en `src/assets/`), y
  ningun `.vue` ni `.js` de `src/` importa de `lucide-vue-next`: la app
  tiene una sola libreria de iconos, `@lucide/vue`, la del registro
  `reka-nova` que usan los primitivos.
- **controles_guard**: parsea cada `.vue` y falla ante `<button>`,
  `<select>`, `<textarea>`, `<table>` (cualquier aparicion; la tabla va por
  el primitivo `Table` de `@/components/ui/table`) y ante cualquier `<input>`
  nativo (se usa el primitivo `Input`). Tambien falla si una excepcion
  declarada apunta a un elemento que ya no existe (excepcion obsoleta).
- **medidas_guard**: falla ante cualquier clase con valor arbitrario con
  unidad (`[..]` con `px`, `rem`, `em`, `vh`, `vw`, `ch`, `%`) en un
  atributo `class`/`:class` y ante un `style` inline con valores en `px`. La
  unica excepcion documentada es el chip de tipo de bloque de
  `EditorBloques.vue` (color de dominio en pixeles); si la excepcion apunta
  a un fragmento que ya no existe, el guard falla (excepcion obsoleta).
- **tokens_semanticos**: falla ante cualquier clase utilitaria de color de
  dominio con numero (`bg-`, `text-`, `border-`, `ring-` con
  red|green|amber|blue|yellow|orange|emerald|slate|gray|zinc y tono
  50..900). Excepciones documentadas por marcador estable: el token del
  proyecto `green-500` y el chip `COLORES_TIPO` de `EditorBloques.vue`.
  Ademas comprueba que los tres mapas de estado del diff
  (`DISP_STATUS`, `ENT_STATUS`, `PROC_STATUS`) y `claseDeTransaccion`
  pintan con tokens semanticos, y que `style.css` expone
  `--primary-texto` y `--destructive-texto` con su valor por modo.

Como se anade una excepcion al guard de controles: un objeto en
`EXCEPCIONES_INPUT` con `fichero` (ruta relativa a `src/`), `marcador`
(trozo de atributo unico y estable del elemento, por ejemplo
`data-testid="algo"`, **nunca** un numero de linea) y `motivo` (el por que,
una frase). Si el elemento desaparece, el guard falla hasta que se borre la
excepcion. Hoy la lista esta vacia.

## Diferencias reales de reka-ui

shadcn-vue usa reka-ui como base; estas diferencias importan para specs y
comportamiento:

- `AlertDialog` SI cierra con Escape (emite `update:open(false)`) y NO
  cierra con clic fuera.
- El contenido de `Dialog`/`AlertDialog` se teletransporta al `body`: los
  testids y los estilos de la vista no lo alcanzan; el click en el fondo se
  captura con un `div` oculto dentro del `DialogContent`
  (`DialogoConfirmacion.vue`).
- `TabsTrigger` activa en `mousedown`, no en `click`.
- `Checkbox` fuera de un `<form>` no renderiza un `input[type=checkbox]`: se
  busca `[role="checkbox"]`.
- reka reserva `data-active` para el roving focus: dentro de un
  `ToggleGroupItem` el atributo lo fija reka (vacio en quien lleva el
  `tabindex="0"`) y pisa cualquier bind de la vista. La seleccion se marca
  con `data-state="on"`; no usar `data-active` como marca de seleccion.

## Notas

- Los primitivos de `ui/` conservan las clases `dark:` que genera el CLI; la
  app no tiene modo oscuro y no se han quitado, por fidelidad al CLI.
- Los primitivos importan `cn` del paquete npm `cn`; el alias `utils` de
  `components.json` apunta a `"cn"` y no hay helper propio de clases en
  `src/`.
