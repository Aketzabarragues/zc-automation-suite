"""zc_suite.areas.alimentacion.funciones._transaccion — la transaccion comun.

El helper de transaccion de los FB de sync de las areas: ejecuta la
operacion dentro de ``transaccion`` y anota en el resumen del sync si se
confirmo o se revirtio. Vive en ``funciones/`` (no en
``sincronizacion_comun.py``) porque es lo unico comun que recibe el
``job`` y toca ``zc_suite.nucleo.tia``: el resto de ``sincronizacion_comun``
es puro respecto a TIA.
"""
from __future__ import annotations

from contextlib import ExitStack
from typing import Any

from zc_suite.areas.alimentacion.sincronizacion_comun import (
    estado_confirmada,
    estado_no_ejecutada,
    estado_revertida,
    resumen_transacciones,
)
from zc_suite.errores import OperacionError
from zc_suite.nucleo.tia.errores import CanceladoError
from zc_suite.nucleo.tia.job import Job
from zc_suite.nucleo.tia.transaccion import transaccion


def _transaccion(
    job: Job,
    transacciones: dict[str, dict[str, Any]],
    clave: str,
    texto: str,
    operacion: Any,
    resumen: str,
) -> None:
    """Ejecuta una transaccion y anota si se confirmo o se revirtio.

    Args:
        job: el trabajo en curso.
        transacciones: el estado de las transacciones del sync.
        clave: la clave de la transaccion dentro de ``transacciones``.
        texto: el texto de la transaccion en TIA.
        operacion: lo que se hace dentro de la transaccion.
        resumen: lo que se cuenta en el detalle del paso.

    Raises:
        Exception: lo que falle dentro de la transaccion, con el estado de
            las transacciones anadido al mensaje.
    """
    # La entrada al contexto y el cuerpo van por separado: si la
    # transaccion ni siquiera se abre (no hay proyecto, o ``start_transaction``
    # falla), no se revirtio nada. Marcarlo como revertida seria mentir:
    # el mensaje diria que TIA no guardo nada cuando no se abrio nada.
    pila = ExitStack()
    try:
        pila.enter_context(transaccion(job, texto))
    except Exception as exc:
        estado_no_ejecutada(transacciones, clave, f"no se pudo abrir: {exc}")
        raise OperacionError(
            f"{exc}. {resumen_transacciones(transacciones)}"
        ) from exc
    try:
        with pila:
            operacion()
    except CanceladoError:
        # La cancelacion del operario no es un fallo: sale tal cual para que
        # el trabajo termine como cancelado y no como error.
        estado_revertida(transacciones, clave, "el trabajo fue cancelado")
        raise
    except Exception as exc:
        estado_revertida(transacciones, clave, str(exc))
        raise OperacionError(
            f"{exc}. {resumen_transacciones(transacciones)}"
        ) from exc
    estado_confirmada(transacciones, clave, resumen)
