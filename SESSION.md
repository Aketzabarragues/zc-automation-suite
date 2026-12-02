# SESSION

## Objetivo actual

Fase de migracion de controles nativos a primitivos shadcn-vue
(`frontend/src/components/ui/`) con cambio visual minimo. Rama
`feature/ui-shadcn-tokens`, solo `frontend/`.

Diseno aprobado: `/root/proyectos/_informes/06_variantes.md`.
Inventario: `/root/proyectos/_informes/02_controles.md`.

## Cambios realizados (tandas cerradas)

- Botones de Plc y ConsolaLogs: `59ee311`.
- Botones de EditorBloques y FaceplateProgreso: `5ae08e8`.
- Botones de Dispositivos, Entidades e Inicio: `b7aae5b`.
- Botones de CrearProceso y ComentariosProceso: `a820fc6`.
- DefinicionProgramacion y Procesos (botones + Label): `2405f7f`.
  Verificacion antes del commit: `npm test` 21/21 ficheros, 262/262 tests;
  `npm run build` verde (742 modulos).

## Decisiones tecnicas

- Alto igualado con `h-N` segun tabla de tamanos: `sm` -> `h-7` (28px),
  `lg` -> `h-11 px-6` (44px); el primitivo trae `h-9` fijo.
- El par de anillos de foco se porta solo a botones que ya lo traian;
  el resto conserva `focus-visible:ring-3` del primitivo.
- `type="button"` explicito SIEMPRE en botones.
- Se conserva `data-testid`, `@click`, `:disabled`, texto, `v-if`/`v-for`,
  slots y posicion DOM.
- Tablas y pestanas NO se tocan.
- Quedados nativos a proposito: `input type="file"`
  (DefinicionProgramacion, E9), las 3 pestanas de DefinicionProgramacion,
  el `select` de Procesos (seccion 5.2, cambia el contrato
  `@change`/`$event.target.value`) y las tarjetas de modo de Procesos
  (E1, contenido multilinea apilado).

## Pendientes (fuera de la tanda 5; no tocar)

1. Labels restantes (seccion 5.4): `EditorBloques.vue:525` y
   `CrearProceso.vue:267,332`. El de `:267` lleva
   `for="crear-ruta-input"`: conservarlo al migrar.
2. El unico `Input` migrable (5.1): `CrearProceso.vue` (input ruta,
   `v-model="rutaEdicion"`, lineas ~270-280), con class de correccion
   `bg-surface-raised border border-line rounded px-2 py-1 text-xs
   font-mono h-auto focus:border-accent focus-visible:ring-0`
   (R26: anular el `ring-3` del primitivo).

## Siguiente paso inmediato

Abrir la tanda 6 con los items 1 y 2 de Pendientes (mismos criterios que
la tanda 5). La rama queda en `2405f7f` con arbol limpio salvo
`docs/_prueba_modelo/` y `docs/analisis.md` (preexistentes, no versionar).
