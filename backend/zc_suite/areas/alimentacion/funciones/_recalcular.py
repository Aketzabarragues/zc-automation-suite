"""zc_suite.areas.alimentacion.funciones._recalcular — el recálculo comun.

El helper que comparten los FB de sync del area: tras confirmar los cambios,
recalcula la prevision con la misma funcion que la genera. Vive en
``funciones/`` (mismo criterio que ``_transaccion.py``) porque recibe el
``job``.
"""
from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

from zc_suite.errores import ZCError
from zc_suite.nucleo.tia.errores import TIAError
from zc_suite.nucleo.tia.job import Job

logger = logging.getLogger(__name__)


def _recalcular(
    job: Job,
    fn: Callable[..., dict[str, Any]],
    *args: Any,
    paso: dict[str, Any] | None = None,
    detalle: str | None = None,
) -> dict[str, Any] | None:
    """Recalcula la prevision con la misma funcion que la genera.

    Lo anterior ya esta confirmado: si el recuento falla, se avisa pero no
    se tumba el trabajo (devuelve ``None``).

    Args:
        job: el trabajo en curso.
        fn: la funcion de prevision del dominio (``generar_prevision``).
        args: los argumentos de esa funcion; cada dominio pasa los suyos.
        paso: el paso del sync, si lo hay. Si se pasa, se escribe su
            detalle.
        detalle: el sufijo que acompana al total en el detalle del paso.

    Returns:
        La prevision recalculada, o ``None`` si el recuento fallo.
    """
    try:
        prevision = fn(job, *args, con_pasos=False)
        if paso is not None:
            total = prevision["summary"]["total"]
            paso["detail"] = f"{total} {detalle}" if detalle else f"{total}"
    except Exception as exc:
        # Lo anterior ya esta confirmado: el fallo se avisa, pero no
        # tumba el trabajo.
        aviso = (
            f"No se pudo recalcular la prevision tras el sync: {exc}. "
            "Los cambios ya estan aplicados en TIA."
        )
        if isinstance(exc, (ZCError, TIAError)):
            # Fallo esperado: una linea, sin traceback.
            logger.warning(aviso)
        else:
            # Fallo inesperado: la traza queda en el fichero de log; el
            # evento SSE lleva un detalle corto porque el bridge volcaria
            # el traceback crudo a la consola del operario.
            logger.error(
                aviso,
                exc_info=True,
                extra={"detalle": "el traceback completo queda en el log de la app"},
            )
        if paso is not None:
            paso["detail"] = "no se pudo recalcular la prevision"
        return None
    return prevision
