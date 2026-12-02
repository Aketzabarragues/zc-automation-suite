---
description: "Contrato del lote 'programa completo': fases, emparejamiento proceso-plantilla, semantica de fallo a mitad, shapes de prevision y resultado, y el refactor de nucleos que lo habilita."
read_if: "Implementar o revisar el lote del area alimentacion, sus rutas, su vista, o el refactor de los FB de aplicacion que el lote reutiliza."
---

# Lote: programa completo

Trabajo unico que construye el programa del PLC en una pasada. Es funcionalidad
**nueva**: `main` no tenia lote (los ocho flujos de `docs/FLUJOS_ALIMENTACION.md`
son de un dominio o de un proceso, nunca de un lote).

## Fases

| fase | nucleo que ejecuta | transacciones |
|---|---|---|
| `dispositivos` | `disp_sincronizar` | 3 (n_max, dispositivos, comentarios) |
| `entidades` | `ent_sincronizar` | 3 (n_max, constantes, comentarios) |
| `proceso_<uid>` | `proc_crear` (1) + `proc_sincronizar` (2) | 3 |

Por proceso: se **crea** desde su plantilla si sus bloques no existen aun, y se
sincronizan los **comentarios de sus DB** con el Excel maestro. Los dominios son
independientes en datos: el orden es el de la tabla, no una dependencia.

Pasos del trabajo (fijos, se declaran en `job.empezar`): `dispositivos`,
`entidades`, y uno `proceso_<uid>` por proceso del Excel. El lote calcula la
lista **antes** de `empezar` (leer el Excel no toca TIA).

Los pasos internos de cada nucleo (11, 11, 11 y 13) no son pasos del trabajo:
se reportan al log. Por eso los nucleos reciben la fabrica `paso` inyectada.

## Emparejamiento proceso-plantilla

No hay relacion en el Excel (`Procesos` = `uid, nombre, codigo, preal,
index_preal, pint, index_pint, alarmas, alm_hmi, plc_name`), ni en el config
(solo la carpeta raiz `plantillas_procesos`), ni en el codigo. La elige el
operario en la vista del lote y viaja en el body de las dos rutas como
`{proc_uid: dir_plantilla_nombre}`. Sin pareja, el proceso no se crea: sale en
`fallos` de la prevision.

## Fallo a mitad

El lote **sigue con el resto y reporta**. Cada unidad (fase o proceso) captura
su fallo, lo registra como `error` en el log y lo anade a `fallos`. El trabajo
termina `ok`; el resultado dice cuantas unidades quedaron confirmadas y cuantas
fallaron. El lote nunca propaga la excepcion de una unidad al trabajo.

## Prevision

`funciones/programa/generar_prevision.py` reutiliza las 5 previsiones
existentes (`con_pasos=False`) y agrega por fase. No escribe en TIA ni en el
disco de salida.

Los dos FB del lote van en `funciones/programa/`: `generar_prevision.py` y
`crear.py` (la funcion se llama como el fichero; el fichero no repite el nombre
de su carpeta). En el router se importan con alias: `prog_generar_prevision` y
`prog_crear`.

```python
{
  "plc": str,
  "candidatos": [{"proc_uid": int, "nombre": str, "codigo": str}],
  "plantillas": [{"carpeta": str, "base": int, "codigo": str, "descripcion": str}],
  "emparejamiento": {int: str},
  "fases": [{"clave": str, "titulo": str, "resumen": dict, "detalle": str}],
  "procesos": [{"proc_uid": int, "nombre": str, "plantilla": str|None,
                "creacion": dict|None, "comentarios": dict|None}],
  "fallos": [{"clave": str, "error": str}],
  "resumen": dict,
}
```

## Resultado

```python
{
  "plc": str,
  "exito": bool,                       # False si hubo fallos
  "fases": [{"clave": str, "titulo": str, "estado": "ok"|"error"|"parcial",
             "detalle": str, "resumen": dict}],
  "procesos": [{"proc_uid": int, "nombre": str, "plantilla": str|None,
                "estado": "ok"|"error"|"parcial", "detalle": str,
                "creacion": dict|None, "comentarios": dict|None}],
  "transacciones": [dict],             # todas, en orden, con su estado
  "fallos": [{"clave": str, "error": str}],
  "compilacion": str,
  "resumen": {"unidades": int, "ok": int, "fallidas": int,
              "transacciones_confirmadas": int},
}
```

El shape de cada transaccion es el de `sincronizacion_comun.resumen_transacciones`
(`confirmada` / `revertida` / `no ejecutada`).

## Rutas

- `POST /api/v1/areas/alimentacion/programa/preview` -> 202 + `job_id`.
- `POST /api/v1/areas/alimentacion/programa/aplicar` -> 202 + `job_id`.

Params: `plc`, `almacen`, `config`, `sesion`, `emparejamiento`.

## Refactor que lo habilita: nucleos de aplicacion

Los 4 FB de aplicacion (`dispositivos/sincronizar.py`, `entidades/sincronizar.py`,
`procesos/sincronizar.py`, `procesos/crear.py`) entregar su cuerpo a un nucleo
de modulo que recibe la fabrica `paso`:

| FB | nucleo | firma |
|---|---|---|
| `sincronizar` (disp) | `disp_sincronizar` | `(job, paso, plc, almacen, config, sesion)` |
| `sincronizar` (ent) | `ent_sincronizar` | `(job, paso, plc, almacen, config, sesion)` |
| `sincronizar` (proc) | `proc_sincronizar` | `(job, paso, plc, proc_uid, almacen, config, sesion)` |
| `crear` | `proc_crear` | `(job, paso, plc, proc_uid, dir_plantilla_nombre, almacen, config, sesion, plantillas_dir)` |

`paso` es `Callable[[str], AbstractContextManager]`: el FB suelto pasa
`job.paso`; el lote pasa un reporter que escribe al log. El contexto admite
`p["detail"] = ...`. Es el mismo idiom que ya usan las 4 previsiones con
`con_pasos=False` y `nullcontext({})`.

Comportamiento **sin cambios**: el FB sigue declarando sus pasos y su titulo.

## Precedente

`generar_prevision_crear` (procesos) declara sus pasos siempre: para que el
lote lo reutilice necesita el flag `con_pasos` que ya tienen las otras 4
previsiones.
