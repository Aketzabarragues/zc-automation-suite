"""zc_suite.areas.alimentacion.funciones._pasos — el paso comun.

El helper que comparten los FB de prevision del area: el paso del trabajo,
o un contexto vacio cuando la prevision se recalcula dentro de otro trabajo
(el sync). Vive en ``funciones/`` (mismo criterio que ``_transaccion.py``)
porque recibe el ``job``.
"""
from __future__ import annotations

from contextlib import nullcontext
from typing import Any

from zc_suite.nucleo.tia.job import Job


def _pasos(job: Job, nombre: str, con_pasos: bool) -> Any:
    """El paso del trabajo, o un contexto vacio si el trabajo no declara pasos.

    Cuando la prevision se recalcula dentro de otro trabajo (el sync), los
    pasos los declara ese trabajo: aqui solo se escribe el detalle.
    """
    return job.paso(nombre) if con_pasos else nullcontext({})
