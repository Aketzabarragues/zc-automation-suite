"""zc_suite.areas.alimentacion.funciones.dispositivos.generar_prevision — la prevision.

Es un **FB**: recibe el ``job``, declara sus pasos y se ejecuta entero
dentro del hilo de TIA.

Es el port de ``function_disp_generar_preview`` de ``main`` con los mismos
pasos y el mismo shape de resultado. No abre transacciones, no compila y no
importa nada en TIA: solo exporta las tablas de tags y las compara con el
Excel.

Los ayudantes de este modulo (``workdir_dispositivos``,
``tablas_de_dispositivos``, ``componer_respuesta``) son privados del FB:
solo los usa el.
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from zc_suite.areas.alimentacion.config import ConfigArea
from zc_suite.areas.alimentacion.diferencias import (
    DiffNMax,
    DiffTabla,
    disp_calcular_diff_n_max,
)
from zc_suite.areas.alimentacion.dispositivos import CLAVE_PREVISION
from zc_suite.areas.alimentacion.dispositivos.diferencias import disp_calcular_diff_tabla
from zc_suite.areas.alimentacion.excel.almacen import AlmacenExcel
from zc_suite.areas.alimentacion.funciones._pasos import _pasos
from zc_suite.nucleo.sesion import Sesion
from zc_suite.nucleo.tia.job import Job
from zc_suite.nucleo.tia.workdir import workdir
from zc_suite.tia_ops.exportar import exportar_tablas

logger = logging.getLogger(__name__)

#: El area y el contexto del workdir de los dispositivos.
AREA = "alimentacion"
CONTEXTO = "disp"


def workdir_dispositivos() -> Any:
    """El workdir de los dispositivos: ``preview/config`` y ``preview/disp``."""
    return workdir(AREA, CONTEXTO, preview=("config", "disp"))


def tablas_de_dispositivos(config: ConfigArea) -> list[tuple[str, str]]:
    """Las tablas de tags de los dispositivos.

    Returns:
        La lista de ``(tipo, tabla_de_tags)``, en el orden del ``config.json``.
    """
    return [
        (tipo, dispositivo.tabla_tags) for tipo, dispositivo in config.dispositivos.items()
    ]


def generar_prevision(
    job: Job,
    plc: str,
    almacen: AlmacenExcel,
    config: ConfigArea,
    sesion: Sesion | None = None,
    *,
    con_pasos: bool = True,
) -> dict[str, Any]:
    """Exporta del PLC y calcula el diff de los dispositivos contra el Excel.

    Args:
        job: el trabajo en curso.
        plc: el PLC cuyos dispositivos se comparan.
        almacen: la cache del Excel maestro.
        config: el modelo del area.
        sesion: la sesion del backend. La prevision se guarda en ella para
            que sobreviva a un F5 (como ``preview_disp`` en main).
        con_pasos: si el trabajo declara sus propios pasos. ``False`` cuando
            la prevision se recalcula **dentro** de otro trabajo (el sync):
            entonces el paso lo declara el otro trabajo y esta funcion solo
            calcula.

    Returns:
        El shape que consume la SPA: ``agregados``, ``eliminados``,
        ``renombrados``, ``todos``, ``nmax`` y ``summary``.
    """
    if con_pasos:
        job.empezar(
            "Prevision de dispositivos",
            [
                ("exportar", "Exportar etiquetas"),
                ("dispositivos", "Calcular diferencias de dispositivos"),
                ("n_max", "Calcular diferencias de N_MAX"),
                ("componer", "Componer respuesta"),
            ],
        )

    carpeta = workdir_dispositivos()
    carpeta.limpiar_preview()
    destino_config = carpeta.preview_de("config")
    destino_disp = carpeta.preview_de("disp")

    tablas = tablas_de_dispositivos(config)
    tabla_n_max = config.tabla_nmax

    with _pasos(job, "exportar", con_pasos) as paso:
        if not tablas:
            aviso = (
                "No hay tablas de dispositivos que exportar: el catalogo del area "
                "esta vacio. Revisa el config.json en uso."
            )
            logger.warning(aviso)
            job.log(aviso, nivel="warning")
        if tabla_n_max:
            exportar_tablas(
                job.tia.portal,
                plc,
                destino_config,
                [tabla_n_max],
                mantener_estructura=False,
            )
        # Sin tablas no se exporta nada: una lista vacia es fallo de
        # ``exportar_tablas``, y aqui el catalogo vacio ya es un aviso.
        if tablas:
            exportar_tablas(
                job.tia.portal,
                plc,
                destino_disp,
                [tabla for _tipo, tabla in tablas],
                mantener_estructura=False,
            )
        paso["detail"] = f"{len(tablas)} tablas exportadas"

    diffs: dict[tuple[str, str], DiffTabla] = {}
    with _pasos(job, "dispositivos", con_pasos) as paso:
        for tipo, tabla in tablas:
            diff = disp_calcular_diff_tabla(
                tabla,
                almacen.dispositivos_de(tipo, plc),
                destino_disp / f"{tabla}.xml",
            )
            if diff.xml_ausente:
                aviso = (
                    f"La tabla '{tabla}' no existe en TIA (o no se pudo exportar): "
                    "sus dispositivos salen como altas."
                )
                logger.warning(aviso)
                job.log(aviso, nivel="warning")
            # La clave es (tipo, tabla): dos tipos pueden compartir tabla y
            # cada diff es de su tipo.
            diffs[(tipo, tabla)] = diff
        agregados = sum(len(d.agregados) for d in diffs.values())
        eliminados = sum(len(d.eliminados) for d in diffs.values())
        renombrados = sum(len(d.renombrados) for d in diffs.values())
        paso["detail"] = (
            f"{agregados} agregados, {eliminados} eliminados, {renombrados} renombrados"
        )

    diff_n_max: DiffNMax | None = None
    with _pasos(job, "n_max", con_pasos) as paso:
        diff_n_max = disp_calcular_diff_n_max(
            tabla_n_max,
            almacen.valores_n_max_de(plc),
            destino_config / f"{tabla_n_max}.xml",
        )
        if diff_n_max.xml_ausente:
            aviso = (
                f"La tabla de N_MAX '{tabla_n_max}' no existe en TIA (o no se pudo "
                "exportar): no se puede comparar, no se propone ningun cambio "
                "de N_MAX."
            )
            logger.warning(aviso)
            job.log(aviso, nivel="warning")
        elif diff_n_max.xml_corrupto:
            aviso = (
                f"La tabla de N_MAX '{tabla_n_max}' no se pudo leer (XML corrupto): "
                "no se puede comparar, no se propone ningun cambio de N_MAX."
            )
            logger.warning(aviso)
            job.log(aviso, nivel="warning")
        paso["detail"] = (
            f"{diff_n_max.resumen['actualizar']} a actualizar de {diff_n_max.resumen['total']}"
        )

    with _pasos(job, "componer", con_pasos) as paso:
        resultado = componer_respuesta(diffs, diff_n_max, tabla_n_max, destino_config)
        paso["detail"] = f"{resultado['summary']['total']} entradas en la vista unificada"

    if sesion is not None:
        sesion.guardar_dato_area(AREA, CLAVE_PREVISION, {"plc": plc, "resultado": resultado})
    return resultado


def componer_respuesta(
    diffs: dict[tuple[str, str], DiffTabla],
    diff_n_max: DiffNMax | None,
    tabla_n_max: str,
    destino_config: Path,
) -> dict[str, Any]:
    """Compone el shape final que consume la SPA."""
    agregados: list[dict[str, Any]] = []
    eliminados: list[dict[str, Any]] = []
    renombrados: list[dict[str, Any]] = []
    todos: list[dict[str, Any]] = []

    for (tipo, tabla), diff in diffs.items():
        for numero in diff.agregados:
            agregados.append(
                {"uid": numero, "table": tabla, "plc_tag": diff.deseado.get(numero, "")}
            )
        for numero in diff.eliminados:
            eliminados.append(
                {"uid": numero, "table": tabla, "plc_tag": diff.base.get(numero, "")}
            )
        for numero, (actual, nuevo) in diff.renombrados.items():
            renombrados.append(
                {"uid": numero, "table": tabla, "actual": actual, "nuevo": nuevo}
            )

        for numero, plc_tag in diff.base.items():
            if numero in diff.renombrados:
                estado = "renombrar"
                nuevo: str | None = diff.renombrados[numero][1]
            elif numero in diff.eliminados:
                estado = "eliminar"
                nuevo = None
            else:
                estado = "sin_cambios"
                nuevo = plc_tag
            todos.append(_fila_de_diff(tabla, tipo, numero, plc_tag, nuevo, estado))

        for numero in diff.agregados:
            todos.append(
                _fila_de_diff(
                    tabla,
                    tipo,
                    numero,
                    None,
                    diff.deseado.get(numero, ""),
                    "agregar",
                )
            )

    todos.sort(key=lambda fila: (fila["type"], fila["numero"]))

    return {
        "agregados": agregados,
        "eliminados": eliminados,
        "renombrados": renombrados,
        "todos": todos,
        "nmax": _shape_de_n_max(diff_n_max, tabla_n_max, destino_config),
        "summary": {
            "agregados": len(agregados),
            "eliminados": len(eliminados),
            "renombrados": len(renombrados),
            "sin_cambios": sum(1 for fila in todos if fila["status"] == "sin_cambios"),
            "total": len(todos),
        },
    }


def _fila_de_diff(
    tabla: str,
    tipo: str,
    numero: str,
    actual: str | None,
    nuevo: str | None,
    estado: str,
) -> dict[str, Any]:
    """Una fila de la vista unificada del diff."""
    try:
        numero_int = int(numero)
    except (TypeError, ValueError):
        numero_int = 0
    return {
        "table": tabla,
        "type": tipo,
        "uid": numero,
        "numero": numero_int,
        "actual": actual,
        "nuevo": nuevo,
        "status": estado,
    }


def _shape_de_n_max(
    diff_n_max: DiffNMax | None,
    tabla_n_max: str,
    destino_config: Path,
) -> dict[str, Any]:
    """El bloque de los N_MAX con el shape que espera la SPA."""
    if diff_n_max is None:
        return {
            "current": {},
            "desired": {},
            "todos": [],
            "summary": {"actualizar": 0, "sin_cambios": 0, "total": 0},
            "nmax_error": None,
        }
    if diff_n_max.xml_ausente:
        error = (
            f"XML de N_MAX no encontrado en TIA export: "
            f"{destino_config / f'{tabla_n_max}.xml'}"
        )
    elif diff_n_max.xml_corrupto:
        error = (
            f"XML de N_MAX corrupto en TIA export: "
            f"{destino_config / f'{tabla_n_max}.xml'}"
        )
    else:
        error = None
    return {
        "current": diff_n_max.actual,
        "desired": diff_n_max.deseado,
        "todos": diff_n_max.todos,
        "summary": diff_n_max.resumen,
        "nmax_error": error,
    }
