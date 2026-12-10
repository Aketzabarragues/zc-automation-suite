# Componentes de shadcn-vue

## Que es

La UI usa los primitivos de shadcn-vue instalados con el CLI en
`frontend/src/components/ui/`, con el tema neutro por defecto del CLI. Los
tokens de marca (navy Siemens, acento, estados) llegan en una fase
posterior; hasta entonces la app se ve con el tema neutral de shadcn y los
colores de dominio siguen en las vistas.

## Como anadir un componente

```
cd frontend && npx shadcn-vue@latest add <componente>
```

El CLI detecta `frontend/src/style.css` y escribe el primitivo en
`frontend/src/components/ui/<componente>/`. `frontend/components.json` ya
existe: JavaScript (`"typescript": false`), Tailwind v4 (config vacia, CSS en
`src/style.css`), `baseColor: "neutral"`, alias `@/components/ui` y `cn` en
`@/lib/utils`.

`cn` sale de `frontend/src/lib/utils.js` (clsx + tailwind-merge) y es lo que
usan **todos** los primitivos: es lo que hace que el `class` que se pasa por
prop pise las clases del primitivo. No se usa ningun otro helper de clases.

Si el CLI no tiene red y no puede descargar el primitivo, **no se escriben
componentes a mano**: se para la tarea y se avisa. Un primitivo a mano no es
el mismo que el del CLI y rompe la regla de que `frontend/src/components/ui/**`
esta tal cual lo genero el CLI.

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

Al subir la version del paquete, regenerar despues de `npm install`:

```
cd frontend
cp node_modules/shadcn-vue/dist/tailwind.css src/assets/shadcn-vue.css
cp node_modules/tw-animate-css/dist/tw-animate.css src/assets/tw-animate.css
```

`shadcn-vue` esta fijado a `2.9.0` (version exacta) en `devDependencies`:
ya no hace falta en el runtime de la app (los primitivos estan copiados en
`src/components/ui/`), solo para el CLI y para regenerar el CSS. El guard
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
- **sidebar**: `SidebarProvider`, `Sidebar`, `SidebarInset`,
  `SidebarHeader`, `SidebarGroup`, `SidebarGroupLabel`, `SidebarGroupContent`,
  `SidebarMenu`, `SidebarMenuButton`, `SidebarTrigger` de
  `@/components/ui/sidebar`.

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
- Clases de paleta cruda (`bg-red-500`, `text-green-600`, ...): no en nada
  nuevo; los usos de dominio existentes quedan inventariados en
  `docs/CAMBIOS_VISUALES.md` para la fase de tokens.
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
  color de dominio del tipo de bloque, con los valores en pixeles de TIA
  Portal, pendiente de tokens. Lleva excepcion documentada en el guard de
  medidas.
- `text-green-500` y `text-amber-500`: son tokens del proyecto definidos en
  `frontend/src/style.css` (`--color-green-500`, `--color-amber-500`), no
  clases de paleta cruda. shadcn no trae color de exito ni de aviso; se usan
  en la consola de logs y el faceplate de progreso.

## Los dos guards

`frontend/src/__tests__/controles_guard.spec.js` y
`frontend/src/__tests__/medidas_guard.spec.js` vigilan todo `src/` excepto
`src/components/ui/` y los tests.

- **controles_guard**: parsea cada `.vue` y falla ante `<button>`,
  `<select>`, `<textarea>`, `<table>` (cualquier aparicion; la tabla va por
  el primitivo `Table` de `@/components/ui/table`) y ante cualquier `<input>`
  nativo (se usa el primitivo `Input`). Tambien falla si una excepcion
  declarada apunta a un elemento que ya no existe (excepcion obsoleta).
- **medidas_guard**: falla ante cualquier clase con valor arbitrario con
  unidad (`[..]` con `px`, `rem`, `em`, `vh`, `vw`, `ch`, `%` o `%`) en un
  atributo `class`/`:class` y ante un `style` inline con valores en `px`. La
  unica excepcion documentada es el chip de tipo de bloque de
  `EditorBloques.vue` (color de dominio en pixeles, pendiente de tokens); si
  la excepcion apunta a un fragmento que ya no existe, el guard falla
  (excepcion obsoleta).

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

## Notas

- Los primitivos de `ui/` conservan las clases `dark:` que genera el CLI; la
  app no tiene modo oscuro y no se han quitado, por fidelidad al CLI.
- El CLI importa `cn` del paquete npm `cn` en los primitivos;
  `frontend/src/lib/utils.js` es el helper `cn()` propio (clsx +
  tailwind-merge) que declara el alias `utils` de `components.json`.
