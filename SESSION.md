# SESSION

## Objetivo actual

Fase **shadcn-vue puro** en la rama `feature/ui-shadcn-puro` (base: `main`
`8a03217`, HEAD `9a79e1d`, 17 commits propios, sin merge ni push): la SPA usa
los primitivos de shadcn-vue tal cual los genera el CLI, con el tema neutro
por defecto. Los tokens de marca llegan en la fase siguiente.

## Cambios realizados (resumen por commits)

- `3f23784` base shadcn-vue: `components.json`, alias `@` en Vite y helper
  `cn()` en `frontend/src/lib/utils.js` (clsx + tailwind-merge).
- `65d6528` tema neutral y componentes: tokens shadcn en
  `frontend/src/style.css` y los primitivos instalados en
  `frontend/src/components/ui/`.
- `ef7da05` shell migrado al `Sidebar` de shadcn (claro, colapsable a
  icono).
- `77c5930` la fuente Geist remota sale de `style.css` (la app funciona
  offline).
- `0d24bc1` registro del indice de cambios visuales.
- `2998f86` el dialogo de confirmacion pasa a `AlertDialog` (misma API y
  testids; el panel se teletransporta al `body` y el fondo cancela por un
  `div` oculto).
- `312b604` consola de logs, banner de config y bienvenida migrados.
- `c444175` y `bf36ea4` vista de PLC y editor de bloques migrados.
- `04227d7`, `09e703c`, `22236e5`, `0db4524`, `3592e0b`, `f7aa940` las
  vistas del area `alimentacion`: inicio, dispositivos, entidades, procesos,
  crear proceso y definicion de programacion.
- `afd3ca8` los dos guards de `src/__tests__/`: controles nativos y medidas
  en `px`.
- `9a79e1d` limpieza del import muerto de `CardContent`.

Documentacion: `docs/componentes-ui.md` (uso, tablas, prohibido,
excepciones, guards, diferencias de reka-ui) y `docs/CAMBIOS_VISUALES.md`
(actualizado: aspecto, comportamiento, primitivos, pendientes de tokens,
anomalias).

## Decisiones tecnicas (operario)

- **Tablas con sub-primitivos**: no se usa el componente `Table` (su wrapper
  `overflow-x-auto` no es estilizable desde fuera y rompe el `thead sticky`);
  se usan `TableHeader`, `TableBody`, `TableRow`, `TableHead`, `TableCell`,
  `TableEmpty` dentro del `div.overflow-auto` propio de la vista, con el
  `<table>` desnudo.
- **`frontend/src/components/ui/**` no se toca**: los primitivos van tal
  cual los genera el CLI (`npx shadcn-vue@latest add <componente>`); sin red
  no se escriben a mano, se para y se avisa.
- **Colores de dominio intactos**: los `bg-/text-/border-/ring-` crudos de
  dominio (estados del diff, PLC seleccionado, avisos) no se han tocado;
  `docs/CAMBIOS_VISUALES.md` los inventaria por fichero para la fase de
  tokens. `text-green-500` y `text-amber-500` son tokens del proyecto en
  `style.css`, no paleta cruda.
- **Geist fuera**: la app funciona offline; `--font-sans` sigue declarando
  `'Geist Variable'` pero resuelve a la sans del sistema.
- **Dos guards** en `frontend/src/__tests__/` (controles nativos y medidas
  en `px`), con excepciones por marcador estable de elemento + motivo, nunca
  por numero de linea.
- **Excepciones vivas**: `<input type="file">` de `DefinicionProgramacion.vue`
  (el primitivo `Input` no reenvia `files` ni `accept`), el `<table>`
  desnudo, `min-h-[14rem]` de `CrearProceso.vue` y
  `ComentariosProceso.vue` (alto minimo de tabla, en `rem`).
- Lo demas (sidebar, faceplate, dialogo, banner, aspecto general) esta en
  `docs/CAMBIOS_VISUALES.md`.

## Pendientes / siguiente paso inmediato

- **Fase de tokens de marca**: los colores de dominio de
  `docs/CAMBIOS_VISUALES.md` (seccion "Pendiente de tokens") se sustituyen
  por tokens semanticos de la marca; ahi se resuelve tambien la etiqueta
  AGREGAR blanca sobre blanco (`text-accent`).
- **Anomalias de `docs/CAMBIOS_VISUALES.md`**: colision de `sidebar-plc`
  (decidir si separar testids), el `div` de `sidebar-menu`, las clases
  legacy de los stores `dispositivos`/`entidades`/`procesos` y el chip de
  tipo de bloque inline de `EditorBloques.vue`.
- **La rama no esta fusionada**: 17 commits ahead de `main`; no merge ni push
  hasta la decision del operario.
