# Componentes de UI (shadcn-vue)

Base instalada de shadcn-vue sobre Tailwind CSS 4 y los tokens semanticos de
`frontend/src/assets/tokens.css`. Todavia no hay componentes instalados:
solo la base que necesitan.

## Que hay instalado

| Cosa | Donde |
|---|---|
| `reka-ui` | dependencia de `frontend/package.json` (primitivos accesibles) |
| `class-variance-authority` | ibidem (variantes de los componentes) |
| `clsx` + `tailwind-merge` | ibidem (la combinacion de clases `cn()`) |
| `lucide-vue-next` | ibidem (iconos) |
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

## Donde estan los tokens y el mapeo

| Cosa | Donde |
|---|---|
| Tokens semanticos (superficies, texto, bordes, marca, shell, estados, bloques) | `frontend/src/assets/tokens.css` |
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

## Anadir un componente

```
cd frontend && npx shadcn@latest add <componente>
```

El CLI lo escribe en `src/components/ui/` con el alias `@/` de
`components.json`. Tras cada `add`:

1. Aplicar la regla del acento en los ficheros generados (`bg-accent` ->
   `bg-accent-subtle`, `text-accent-foreground` -> `text-ink`).
2. `npm test` y `npm run build` en `frontend/`.
