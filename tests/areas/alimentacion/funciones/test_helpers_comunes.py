"""Los helpers comunes de los FB del area: el paso y el recalculo.

Viven en ``funciones/`` porque reciben el ``job``: ``_pasos.py`` decide si el
trabajo declara pasos o no, y ``_recalcular.py`` recalcula la prevision tras
un sync ya confirmado sin tumbar el trabajo.
"""

from __future__ import annotations

from typing import Any

import pytest

from zc_suite.areas.alimentacion.funciones._pasos import _pasos
from zc_suite.areas.alimentacion.funciones._recalcular import _recalcular
from zc_suite.nucleo.tia.job import Job


class ServicioFalso:
    """El minimo que un ``Job`` necesita: publicar."""

    def __init__(self) -> None:
        self.publicado: list[tuple[str, dict[str, Any]]] = []

    def publicar(self, tipo: str, carga: dict[str, Any]) -> None:
        """Guarda lo publicado."""
        self.publicado.append((tipo, carga))


def _job() -> Job:
    """Un trabajo con un paso declarado."""
    job = Job(job_id="j1", operacion="prueba", servicio=ServicioFalso())
    job.empezar("Trabajo", ["uno"])
    return job


# ── _pasos ───────────────────────────────────────────────────────────────────


def test_el_paso_del_trabajo_es_el_paso_declarado() -> None:
    """Con pasos declarados, el helper devuelve el paso del trabajo."""
    job = _job()

    with _pasos(job, "uno", True) as paso:
        paso["detail"] = "lo que hace"

    etapas = job.snapshot()["stages"]
    assert etapas[0]["status"] == "done"
    assert etapas[0]["detail"] == "lo que hace"


def test_sin_pasos_declarados_el_contexto_es_vacio() -> None:
    """Sin pasos, el helper da un contexto vacio: se escribe el detalle, no
    se declara un paso que nadie declaro."""
    job = _job()

    with _pasos(job, "uno", False) as paso:
        paso["detail"] = "lo que hace"

    assert paso["detail"] == "lo que hace"
    # El paso declarado sigue en pie: el helper no lo ha tocado.
    etapas = job.snapshot()["stages"]
    assert etapas[0]["status"] == "pending"


# ── _recalcular ──────────────────────────────────────────────────────────────


def _prevision(total: int) -> dict[str, Any]:
    """Una prevision con el shape que el helper lee."""
    return {"summary": {"total": total}}


def test_el_recalculo_devuelve_la_prevision_y_anota_el_detalle() -> None:
    """La prevision recalculada se devuelve y el paso lleva el total."""
    job = _job()
    recibidos: dict[str, Any] = {}

    def prevision(job_: Job, *args: Any, con_pasos: bool) -> dict[str, Any]:
        recibidos["args"] = args
        recibidos["con_pasos"] = con_pasos
        return _prevision(7)

    paso: dict[str, Any] = {}
    resultado = _recalcular(
        job, prevision, "PLC1", 42, paso=paso, detalle="cambios en la vista"
    )

    assert resultado == _prevision(7)
    # El recalculo no declara pasos: los declara el trabajo que lo contiene.
    assert recibidos["con_pasos"] is False
    assert recibidos["args"] == ("PLC1", 42)
    assert paso["detail"] == "7 cambios en la vista"


def test_el_recalculo_avisa_y_no_tumba_el_trabajo_si_falla(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Si la prevision falla, se avisa y se devuelve ``None``.

    Lo anterior ya esta confirmado en TIA: tumbar el trabajo perderia la
    informacion de que los cambios si se aplicaron.

    ``RuntimeError`` es un fallo inesperado: se registra con ERROR y con
    su traza en el fichero de log; el evento SSE lleva un detalle corto.
    """
    import logging

    job = _job()

    def prevision(job_: Job, *args: Any, con_pasos: bool) -> dict[str, Any]:
        raise RuntimeError("boom")

    paso: dict[str, Any] = {}
    with caplog.at_level(logging.WARNING):
        resultado = _recalcular(job, prevision, paso=paso)

    assert resultado is None
    assert paso["detail"] == "no se pudo recalcular la prevision"
    avisos = [
        registro
        for registro in caplog.records
        if "No se pudo recalcular la prevision tras el sync" in registro.getMessage()
    ]
    assert avisos, "el operario tiene que ver el aviso del recalculo fallido"
    assert avisos[0].levelno == logging.ERROR
    assert avisos[0].exc_info is not None, "el fallo inesperado deja su traza"
    assert getattr(avisos[0], "detalle", None), "el evento SSE lleva detalle corto"


def test_el_recalculo_con_fallo_esperado_no_lleva_traza(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Un fallo esperado (``ZCError``/``TIAError``) se avisa en una linea:
    una traza de TIA cerrado no aporta nada al operario."""
    import logging

    from zc_suite.errores import ZCError

    job = _job()

    def prevision(job_: Job, *args: Any, con_pasos: bool) -> dict[str, Any]:
        raise ZCError("TIA cerrado")

    with caplog.at_level(logging.WARNING):
        resultado = _recalcular(job, prevision)

    assert resultado is None
    avisos = [
        registro
        for registro in caplog.records
        if "No se pudo recalcular la prevision tras el sync" in registro.getMessage()
    ]
    assert len(avisos) == 1
    assert avisos[0].levelno == logging.WARNING
    assert avisos[0].exc_info is None


def test_el_recalculo_sin_paso_no_falla_al_avisar() -> None:
    """El helper tambien se usa sin paso (el proceso no escribe el detalle)."""
    job = _job()

    def prevision(job_: Job, *args: Any, con_pasos: bool) -> dict[str, Any]:
        raise RuntimeError("boom")

    assert _recalcular(job, prevision) is None


def test_el_recalculo_avisa_si_la_prevision_no_tiene_el_shape_esperado() -> None:
    """Una prevision sin ``summary.total`` es un fallo, no una prevision."""
    job = _job()

    def prevision(job_: Job, *args: Any, con_pasos: bool) -> dict[str, Any]:
        return {"summary": {}}

    paso: dict[str, Any] = {}
    assert _recalcular(job, prevision, paso=paso) is None
    assert paso["detail"] == "no se pudo recalcular la prevision"


@pytest.mark.parametrize("detalle", [None, ""])
def test_el_recalculo_sin_texto_de_detalle_pone_el_total_solo(detalle: str | None) -> None:
    """Sin sufijo, el detalle es solo el total."""
    job = _job()

    def prevision(job_: Job, *args: Any, con_pasos: bool) -> dict[str, Any]:
        return _prevision(3)

    paso: dict[str, Any] = {}
    _recalcular(job, prevision, paso=paso, detalle=detalle)

    assert paso["detail"] == "3"
