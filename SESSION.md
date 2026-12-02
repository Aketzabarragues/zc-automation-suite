# SESSION

## Objetivo actual

Siguiente funcionalidad del area `alimentacion`: el **lote "programa completo"**,
un trabajo unico que sincroniza dispositivos, sincroniza entidades y luego, por
cada proceso del Excel maestro, crea el proceso desde su plantilla (si sus
bloques no existen aun) y sincroniza los comentarios de sus DB con el Excel.

Contrato completo en `docs/LOTE_PROGRAMA.md`.

## Decisiones del operario (2026-12-01)

1. **Emparejamiento proceso-plantilla: lo elige el operario** en la vista del
   lote (no hay relacion en el Excel, ni en el config, ni en el codigo). Viaja
   en el body de las dos rutas como `{proc_uid: dir_plantilla_nombre}`.
2. **Fallo a mitad: seguir con el resto y reportar.** El lote captura el fallo
   de cada unidad, lo registra como error en el log y lo anade a `fallos`. El
   trabajo termina `ok`.
3. **Alcance: disp + ent + por proceso** (crear si falta + sincronizar sus
   comentarios de DB). 2 + N pasos.

Ademas: `main` **no tenia** lote (los ocho flujos de `docs/FLUJOS_ALIMENTACION.md`
son de un dominio o de un proceso). Es funcionalidad nueva, no una replica.

## Cambios realizados

- `docs/LOTE_PROGRAMA.md`: contrato del lote (fases, emparejamiento, semantica
  de fallo, shapes de prevision y resultado, rutas, y el refactor de nucleos que
  lo habilita).
- Mapa de la capa de FB, del contrato del nucleo, del frontend del area y de la
  relacion proceso-plantilla, en `/root/proyectos/_informes/` (fuera del repo).

**Implementacion: NO empezada.** El operario pidio el plan antes de tocar
codigo. Se descarto un refactor a medias (extraccion de los nucleos, 5 ficheros
backend, sin commit) y una plantilla de vista con mock; esta ultima quedo en la
cuarentena `_borrar/ProgramaCompleto.vue` (ignorado por git, recuperable).

## Estado previo que sigue vigente

- Rama `rewrite/arquitectura-simple` pusheada, **sin merge a `main`**: pendiente
  de aprobacion del operario.
- Edicion de bloques (SimaticSD offline) cerrada: `Name`/`Number` en linea y
  `Title`/`Comment`/`Author`/`Version` por via offline, en dos fases y dos
  transacciones.

## Pendientes

- **Smokes en V21** (los lanza el operario, sobre copia PRUEBA): fases 4.4, 4.5
  y 4.6, y `scripts/smoke/bloques_editar.py` (la edicion offline no esta
  probada contra TIA de verdad).
- **Empaquetado del `.exe`**.
- Aprobacion del operario para el merge a `main`.
- `target_folder_path=""` en Dispositivos/Entidades: no tocar sin V21.
- Lotes H (hallazgos 4 y 9) y J (hallazgo 10): aplazados por decision del
  operario.
- 5 funciones siguen por encima de 100 lineas (`generar_prevision` de procesos
  202, `ent_calcular_diff_constantes` 188, `generar_prevision` de entidades 146,
  `generar_prevision` de dispositivos 119, `proc_construir_diccionarios` 102):
  por eso NO se anade `test_ninguna_funcion_supera_las_100_lineas`.

## Plan de trabajo del lote

1. **Extraccion de los nucleos** (4 FB de aplicacion): el cuerpo pasa a un
   nucleo de modulo con la fabrica `paso` inyectada; el FB conserva su
   comportamiento. Anadir `con_pasos` a `generar_prevision_crear`.
2. **FB del lote**: `funciones/programa/generar_prevision.py` y
   `funciones/programa/crear_programa.py`, mas las dos rutas.
3. **Frontend**: vista `ProgramaCompleto.vue` (plantilla del `designer`),
   store `programa.js` y entrada en el `menu` del area.
4. Tests de backend y frontend en cada paso.

## Siguiente paso inmediato

Esperar al operario. El plan esta en `docs/LOTE_PROGRAMA.md` y el arbol esta
limpio (solo `SESSION.md` y ese doc). Cuando digas adelante, la fase 1 es la
extraccion de los nucleos de aplicacion.
