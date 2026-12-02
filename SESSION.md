# SESSION

## Objetivo actual

Fase de migracion de controles nativos a primitivos shadcn-vue
(`frontend/src/components/ui/`) con cambio visual minimo. Rama
`feature/ui-shadcn-tokens`, solo `frontend/`.

Diseno aprobado: `/root/proyectos/_informes/06_variantes.md`.
Inventario: `/root/proyectos/_informes/02_controles.md`.

La fase esta terminada: todos los controles migrables estan migrados y el
guard de controles nativos esta en la suite.

## Cambios realizados (tandas cerradas)

- Botones de Plc y ConsolaLogs: `59ee311`.
- Botones de EditorBloques y FaceplateProgreso: `5ae08e8`.
- Botones de Dispositivos, Entidades e Inicio: `b7aae5b`.
- Botones de CrearProceso y ComentariosProceso: `a820fc6`.
- DefinicionProgramacion y Procesos (botones + Label): `2405f7f`.
- Labels restantes (CrearProceso `:267`/`:332`, EditorBloques `:525`) y el
  input de ruta (CrearProceso, `v-model="rutaEdicion"`): `2d64ebc`. El
  primitivo `Input` expone `el`/`focus`/`blur` para el ref de la vista.
- Guard de controles nativos
  (`frontend/src/__tests__/controles_guard.spec.js`): `1999a96`. Dos tests:
  todo control nativo de `src/` (salvo `components/ui/`) esta en la lista de
  excepciones, y cada excepcion (40, con motivo escrito) sigue apuntando a un
  control que esta ahi.

Verificacion del cierre: `npm test` 22 ficheros / 264 tests verdes;
`npm run build` verde (744 modulos).

## Decisiones tecnicas

- Alto igualado con `h-N` segun tabla de tamanos: `sm` -> `h-7` (28px),
  `lg` -> `h-11 px-6` (44px); el primitivo trae `h-9` fijo.
- El par de anillos de foco se porta solo a botones que ya lo traian;
  el resto conserva `focus-visible:ring-3` del primitivo.
- `type="button"` explicito SIEMPRE en botones.
- Se conserva `data-testid`, `@click`, `:disabled`, texto, `v-if`/`v-for`,
  slots y posicion DOM.
- Tablas (11) y pestanas (12) NO se tocan.
- Quedados nativos a proposito, cubiertos por la lista de excepciones del
  guard: `input type="file"` (DefinicionProgramacion), los 2 `select`
  (cambiar el contrato `@change`/`$event.target.value`), las 3 checkboxes y
  los 6 campos de celda de EditorBloques (24px, estado por `clasesCampo()`),
  2 tarjetas de modo (Procesos), 3 items de nav del shell, 1 enlace punteado
  (ConsolaLogs), 1 tarjeta de area (Bienvenida), 1 tarjeta de PLC y el boton
  del dialogo (DialogoConfirmacion: emite `confirmar`, no un DialogClose).
- Alcance final (diseño seccion 5.5/7): 30 de 46 botones, 1 de 10 inputs y
  4 de 4 labels migrados; el resto en la lista de excepciones del guard.

## Pendientes

1. Revisar el diff completo de la rama contra `main` (el operario o el
   orquestador lo hacen antes del PR); suite completa antes de push.
2. Los smokes en V21 y el empaquetado del `.exe` quedan en
   `docs/REESCRITURA_ESTADO.md` (pendientes de la reescritura, no de esta
   fase).

## Siguiente paso inmediato

La rama queda en `1999a96` con arbol limpio salvo `docs/_prueba_modelo/` y
`docs/analisis.md` (preexistentes, no versionar). No hay mas trabajo de
codigo en esta fase: el siguiente paso es la revision del diff de la rama y
el PR.
