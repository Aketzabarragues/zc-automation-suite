# Componentes de UI (shadcn-vue)

Base instalada de shadcn-vue sobre Tailwind CSS 4 y los tokens semanticos de
`frontend/src/assets/tokens.css`, mas los primitivos de la tabla.

## Que hay instalado

Primitivos, en `frontend/src/components/ui/`:

| Primitivo | Fichero |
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

Base:

| Cosa | Donde |
|---|---|
| `reka-ui` | dependencia de `frontend/package.json` (primitivos accesibles) |
| `class-variance-authority` | ibidem (variantes de los componentes) |
| `clsx` + `tailwind-merge` | ibidem (la combinacion de clases `cn()`) |
| `lucide-vue-next` | ibidem (iconos) |
| `@vueuse/core` | ibidem (`reactiveOmit`, `useVModel` en los primitivos) |
| `tw-animate-css` | importado en `frontend/src/style.css` (animaciones) |
| alias `@` | `frontend/vite.config.js` (apunta a `frontend/src/`) |
| `components.json` | raiz de `frontend/`, estilo `new-york`, JavaScript, alias `@/components/ui` |
| `src/lib/utils.js` | `cn()`: `twMerge(clsx(...))` |

## La regla del acento

En zc, `accent` es el **azul de marca** (`text-accent`, `bg-accent`,
`--color-accent: #003466` en `tokens.css`). En shadcn, `accent` es el **fondo
suave de hover**. Chocan, y no se redefinen tokens del uno para el otro.

Por eso, al instalar componentes con el CLI:

- En `components/ui/` se sustituye `bg-accent` por **`bg-accent-subtle`**
  (el fondo suave de zc, `--color-accent-subtle`).
- Y `text-accent-foreground` por **`text-ink`**.
- **No se redefinen** `--color-accent` ni `--color-accent-foreground` en el
  mapeo de `@theme inline`: se deja el de `tokens.css` intacto.

La sustitucion se hace en los ficheros generados por el CLI, no en el mapeo:
`--color-accent` no existe en el bloque de shadcn a proposito.

Caso por caso por el **rol** de la clase, no por el nombre: hover suave ->
`bg-accent-subtle` (con `text-ink`); foco y anillo -> se dejan en
`ring-accent`/`border-ring`, que en zc son el azul de marca
(`--color-ring: var(--color-accent)`), y es lo que se quiere.

Tambien se ajustan, al instalar, las clases de paleta cruda que traen los
ficheros generados: `bg-white`/`text-white`/`bg-black` y similares por el
token equivalente (`text-destructive-foreground`, `bg-scrim`...), y el guard
de tokens (`frontend/src/__tests__/tokens_guard.spec.js`) sigue en verde.

## Donde estan los tokens y el mapeo

| Cosa | Donde |
|---|---|
| Tokens semanticos (superficies, texto, bordes, velo, marca, shell, estados, bloques) | `frontend/src/assets/tokens.css` |
| Mapeo de shadcn a tokens (`@theme inline`: `--color-background` -> `var(--color-surface)`, ...) | `frontend/src/style.css` |
| Base del radio `--radius: 0.625rem` y la escala `sm/md/lg/xl` (0.375/0.5/0.625/0.875rem) | `frontend/src/style.css` |

El mapeo usa la forma `var(--color-...)` con `@theme inline`, la que shadcn
espera: las utilidades generadas (`bg-background`, `text-foreground`,
`ring-ring`...) apuntan a los tokens, no a un color copiado.

## El guard de tokens

`frontend/src/__tests__/tokens_guard.spec.js` falla si un color suelto
(palabras de paleta cruda de Tailwind, hex, `rgb(`, `oklch(`...) aparece fuera
de `src/assets/tokens.css`, la unica fuente de verdad. `npm test` lo ejecuta
con el resto de la suite.

## DialogoConfirmacion sobre `alert-dialog`

`nucleo/componentes/DialogoConfirmacion.vue` es un envoltorio fino del
primitivo `alert-dialog` (reka-ui): el primitivo aporta el portal, la trampa
de foco, el foco inicial en Cancelar y la devolucion del foco. Las clases de
la caja y de los botones son las literales de antes (cambio visual cero).
Contrato publico sin cambios: props `abierto`/`texto`/`prefijo`, emites
`confirmar` y `cancelar` (sin payload), testids `${prefijo}-confirmar-{dialogo,texto,no,si,fondo}`.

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
- "Sí, aplicar" es un `<button>` plano que emite solo `confirmar`: si fuera
  `DialogClose`, su click emitiria `update:open(false)` y saldria un
  `cancelar` mas, duplicando. Cerrar lo hace el padre con `abierto=false`.
- `AlertDialogTitle` con `class="sr-only"`: reka exige un Title en el
  contenido; el texto visible es el bloque `-texto`.
- El foco inicial lo pone reka en Cancelar (`cancelElement`), como se quiere.

## Anadir un componente

```
cd frontend && npx shadcn-vue@latest add <componente> --yes
```

El CLI lo escribe en `src/components/ui/` con el alias `@/` de
`components.json`. Tras cada `add`:

1. Revisar el `git diff` de `frontend/package.json`: solo deben entrar
   dependencias que usen los ficheros generados (el CLI escribe imports de
   `"cn"` y `"@lucide/vue"`; se normalizan a `@/lib/utils` y
   `lucide-vue-next`, que ya estaban en la base, y se quitan los paquetes de
   mas).
2. Aplicar la regla del acento y las clases crudas en los ficheros generados.
3. `npm test` y `npm run build` en `frontend/`.
