"""zc_suite.areas.alimentacion.procesos.diferencias — el diff de procesos.

Lo que hay en TIA frente a lo que dice el Excel, para un proceso: los
comentarios de los slots de los tres arrays (``PReal``, ``PInt``, ``ALM``) y
los N_MAX de la tabla del proceso.

Es logica pura: no habla con el portal de TIA y no abre transacciones. El FB
que la usa es ``../funciones/procesos/generar_prevision.py``.

El port de ``main`` (``helpers/proc/proc_db_generar_preview.py``) con los
mismos criterios:

- El slot ``0`` es el placeholder ``"NO USAR"``: existe en el mapa (y en TIA)
  pero **no** aparece en el diff: lo gestiona el sync, no la vista.
- Un slot del Excel que no esta en TIA (``current is None``) es un
  ``agregar`` (como ``main``: el apply lo crea, con o sin comentario).
- Un slot con ``current != desired`` es un ``renombrar``; con
  ``current == desired``, ``sin_cambios``.
- Un slot de TIA que no esta en el Excel es un ``eliminar``: su comentario se
  resetea a ``"."``. Si su comentario actual ya es ``""`` (vacio), no hay nada
  que borrar y sale como ``sin_cambios``. Un slot cuyo comentario en TIA ya
  es ``"."`` sigue saliendo como ``eliminar`` (no como ``sin_cambios``),
  como ``main``.
- Si el DB no se pudo leer (estado actual ``None``), la accion se infiere del
  deseado (``"."`` -> ``agregar``, otro -> ``renombrar``).
- El ``db_name`` de cada array es el del DB al que pertenece: ``PReal`` y
  ``PInt`` viven en el DB_PARAM y ``ALM`` en el DB_ALM. Cada array lleva sus
  ``satellite_arrays`` (los arrays satelites que se aplican con el mismo
  mapa).
- Los N_MAX se comparan por nombre canonico TIA (los ``values`` de
  ``nmax_names``): el valor actual sale del XML exportado de la tabla del
  proceso y el deseado, de la columna del proceso del Excel.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from zc_suite.areas.alimentacion.diferencias import DiffNMax, disp_calcular_diff_n_max
from zc_suite.areas.alimentacion.procesos.mapa import MapaProceso
from zc_suite.areas.alimentacion.procesos.sincronizacion import (
    SATELITES_POR_ARRAY,
    proc_tipo_array,
)
from zc_suite.simatic.sd import comentarios_actuales, indices_de_array

# ── el estado actual de los arrays ──────────────────────────────────────────


def proc_slots_actuales(
    dcl_text: str,
    res_text: str,
    array: str,
    slot_map: dict[int, str],
    array_type: str,
) -> dict[int, str | None] | None:
    """Los comentarios ``es-ES`` actuales de un array, o ``None`` si el DB
    no se pudo leer (el par ``.s7dcl``/``.s7res`` esta vacio).

    Se leen los slots de la union de los slots del Excel y los que TIA tiene
    en el ``.s7dcl``: los que estan en TIA y no en el Excel son los que se
    marcan como ``eliminar``.
    """
    if not dcl_text or not res_text:
        return None
    slots = set(slot_map) | indices_de_array(dcl_text, array, array_type)
    return comentarios_actuales(
        texto_res=res_text,
        nombre_array=array,
        indices=sorted(slots),
        texto_dcl=dcl_text,
        tipo_array=array_type,
    )


# ── el diff de los comentarios ───────────────────────────────────────────────


def _slot_entry(
    slot: int,
    desired: str,
    actual: dict[int, str | None] | None,
) -> dict[str, Any]:
    """La entrada ``{current, desired, action}`` de un slot del Excel.

    Si ``actual`` es ``None`` (DB no leido) la accion se infiere del deseado.
    """
    if actual is None:
        return {
            "current": None,
            "desired": desired,
            "action": "agregar" if desired == "." else "renombrar",
        }
    current = actual.get(slot)
    if current is None:
        action = "agregar"
    elif current == desired:
        action = "sin_cambios"
    else:
        action = "renombrar"
    return {"current": current, "desired": desired, "action": action}


def _slots_a_eliminar(
    slot_map: dict[int, str],
    actual: dict[int, str | None],
) -> dict[int, dict[str, Any]]:
    """Los slots de TIA que no estan en el Excel: se eliminan.

    Un slot cuyo comentario actual ya esta vacio no se toca (``sin_cambios``).
    """
    excel_slots = set(slot_map)
    eliminados: dict[int, dict[str, Any]] = {}
    for slot in sorted(set(actual) - excel_slots):
        current = actual[slot]
        action = "sin_cambios" if current is None or current == "" else "eliminar"
        eliminados[slot] = {"current": current, "desired": None, "action": action}
    return eliminados


def _current_count(dcl: str, array: str, actual: dict[int, str | None] | None) -> int:
    """Los slots que tiene el array en TIA ahora mismo.

    ``actual`` es el mapa de comentarios: trae una entrada (aunque valga
    ``None``) para toda la union de los slots del Excel y los indices de
    TIA, asi que su tamano no dice cuantos slots tiene TIA. Para eso esta
    el ``.s7dcl``: sus indices son los del array.
    """
    if actual is None:
        return 0
    return len(indices_de_array(dcl, array, proc_tipo_array(array)))


#: La clave de cada accion en el resumen (singular -> plural).
_ACCION_A_CLAVE: dict[str, str] = {
    "agregar": "agregados",
    "renombrar": "renombrados",
    "eliminar": "eliminados",
    "sin_cambios": "sin_cambios",
}


def proc_resumen_array(slot_map: dict[str, dict[str, Any]]) -> dict[str, int]:
    """El resumen de un array: cuenta de slots por accion.

    Args:
        slot_map: el ``slot_map`` de un array (claves de slot como ``str``).

    Returns:
        ``{total, agregados, renombrados, eliminados, sin_cambios}``.
    """
    resumen: dict[str, int] = {
        "total": 0,
        "agregados": 0,
        "renombrados": 0,
        "eliminados": 0,
        "sin_cambios": 0,
    }
    for entry in slot_map.values():
        resumen["total"] += 1
        clave = _ACCION_A_CLAVE.get(entry.get("action") or "")
        if clave:
            resumen[clave] += 1
    return resumen


def proc_calcular_arrays(
    mapa: MapaProceso,
    dcl_param: str,
    res_param: str,
    dcl_alm: str,
    res_alm: str,
) -> dict[str, Any]:
    """El dict ``arrays`` con los tres arrays del proceso.

    Para cada slot, una entrada ``{current, desired, action}`` con
    ``action in {"sin_cambios", "renombrar", "agregar", "eliminar"}``.

    Args:
        mapa: el mapa del proceso (slot maps del Excel y nombres de DB).
        dcl_param: texto del ``.s7dcl`` del DB_PARAM (vacio si no se exporto).
        res_param: texto del ``.s7res`` del DB_PARAM.
        dcl_alm: texto del ``.s7dcl`` del DB_ALM.
        res_alm: texto del ``.s7res`` del DB_ALM.

    Returns:
        ``{"PReal": {...}, "PInt": {...}, "ALM": {...}}`` con ``db_name``,
        ``array_name``, ``satellite_arrays``, ``current_count``,
        ``desired_count``, ``slot_map`` (claves de slot como ``str``) y
        ``summary`` (resumen del array, de su ``slot_map``).
    """
    arrays: dict[str, Any] = {}
    configuracion = (
        ("PReal", mapa.preal, mapa.db_param_name, dcl_param, res_param),
        ("PInt", mapa.pint, mapa.db_param_name, dcl_param, res_param),
        ("ALM", mapa.alm, mapa.db_alm_name, dcl_alm, res_alm),
    )
    for array, slot_map, db_name, dcl, res in configuracion:
        actual = proc_slots_actuales(dcl, res, array, slot_map, proc_tipo_array(array))
        slot_map_serializado: dict[str, dict[str, Any]] = {}
        for slot, desired in slot_map.items():
            if slot == 0:
                continue
            entry = _slot_entry(slot, desired, actual)
            slot_map_serializado[str(slot)] = entry
        if actual is not None:
            slot_map_serializado.update(
                {
                    str(slot): entry
                    for slot, entry in _slots_a_eliminar(slot_map, actual).items()
                }
            )
        arrays[array] = {
            "db_name": db_name,
            "array_name": array,
            "satellite_arrays": list(SATELITES_POR_ARRAY.get(array, ())),
            "current_count": _current_count(dcl, array, actual),
            "desired_count": len(slot_map),
            "slot_map": slot_map_serializado,
            "summary": proc_resumen_array(slot_map_serializado),
        }
    return arrays


def proc_arrays_vacios(mapa: MapaProceso) -> dict[str, Any]:
    """Los tres arrays del proceso sin datos: TIA anterior a V21.

    Misma forma que ``proc_calcular_arrays``, pero con el ``slot_map`` vacio:
    sin SimaticSD no hay comentarios que comparar ni que aplicar, asi que la
    vista no ensena ningun slot.

    Args:
        mapa: el mapa del proceso (slot maps del Excel y nombres de DB).

    Returns:
        ``{"PReal": {...}, "PInt": {...}, "ALM": {...}}`` con la misma forma
        que ``proc_calcular_arrays`` y los ``slot_map`` vacios.
    """
    configuracion = (
        ("PReal", mapa.preal, mapa.db_param_name),
        ("PInt", mapa.pint, mapa.db_param_name),
        ("ALM", mapa.alm, mapa.db_alm_name),
    )
    return {
        nombre: {
            "db_name": db,
            "array_name": nombre,
            "satellite_arrays": list(SATELITES_POR_ARRAY.get(nombre, ())),
            "current_count": 0,
            "desired_count": len(slot_map),
            "slot_map": {},
            "summary": proc_resumen_array({}),
        }
        for nombre, slot_map, db in configuracion
    }


def proc_resumen(arrays: dict[str, Any]) -> dict[str, int]:
    """El resumen agregado de los arrays: suma de sus ``summary``.

    Returns:
        ``{total, agregados, renombrados, eliminados, sin_cambios}``.
    """
    resumen = {
        "total": 0,
        "agregados": 0,
        "renombrados": 0,
        "eliminados": 0,
        "sin_cambios": 0,
    }
    for arr in arrays.values():
        for clave, valor in (arr.get("summary") or {}).items():
            if clave in resumen:
                resumen[clave] += valor
    return resumen


# ── el diff del N_MAX ────────────────────────────────────────────────────────


def _nmax_deseado(
    nmax_names: dict[str, str],
    nmax_deseado: dict[str, int],
) -> dict[str, int]:
    """Los N_MAX deseados en nombres TIA: ``{nombre_TIA: valor}``.

    Los N_MAX de un proceso son constantes de la tabla del proceso: el
    nombre canonico es ``<uid>_N_MAX_<SUFIXO>`` (los ``values`` de
    ``nmax_names``) y el valor es la columna del proceso del Excel
    (``nmax_deseado``).
    """
    return {
        nmax_names[k]: int(nmax_deseado[k])
        for k in nmax_names
        if k in nmax_deseado
    }


def proc_calcular_diff_n_max(
    tabla: str,
    nmax_names: dict[str, str],
    nmax_deseado: dict[str, int],
    ruta_xml: Path,
) -> DiffNMax:
    """El diff de los N_MAX de un proceso, entre el Excel y el XML de TIA.

    Reutiliza ``disp_calcular_diff_n_max`` para leer el XML y comparar
    (mismo lector y mismo resumen que dispositivos y entidades). Sobre el
    resultado se anade el ``kind`` a cada fila de ``todos`` (main lo lleva)
    y se filtra ``actual`` por los NOMBRES TIA del proceso: la tabla del
    proceso solo contiene sus propias constantes, pero el XML exportado
    puede traer otras.

    Args:
        tabla: nombre de la tabla del proceso (``"100_CPR"``).
        nmax_names: ``{sufijo: nombre_TIA}`` del proceso (de ``mapa.py``).
        nmax_deseado: ``{sufijo: valor}`` del Excel (de ``mapa.py``).
        ruta_xml: ruta al XML plano exportado de TIA.

    Returns:
        El ``DiffNMax`` con ``actual``, ``deseado``, ``todos`` y ``resumen``.
    """
    deseado = _nmax_deseado(nmax_names, nmax_deseado)
    diff = disp_calcular_diff_n_max(tabla, deseado, ruta_xml)
    nombres_tia = set(nmax_names.values())
    actual = {
        nombre: valor
        for nombre, valor in diff.actual.items()
        if nombre in nombres_tia
    }
    kind_por_nombre = {nombre: sufijo for sufijo, nombre in nmax_names.items()}
    todos = [
        {"kind": kind_por_nombre.get(fila["name"]), **fila}
        for fila in diff.todos
    ]
    return DiffNMax(
        tabla=diff.tabla,
        actual=actual,
        deseado=diff.deseado,
        todos=todos,
        resumen=diff.resumen,
        xml_ausente=diff.xml_ausente,
    )
