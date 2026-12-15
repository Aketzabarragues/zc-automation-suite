"""zc_suite.nucleo.web.rutas.trabajos — el control de los trabajos en curso.

La cancelacion es cooperativa: ``servicio.cancelar(job_id)`` marca el
trabajo y el siguiente ``job.paso()`` aborta con ``CanceladoError``. Sin
esta ruta el operario no puede parar un trabajo largo (una sincronizacion
de varios minutos) desde la SPA.
"""
from __future__ import annotations

from typing import Any

from flask import Blueprint, Response, jsonify

from zc_suite.nucleo.web.app import servicio

rutas = Blueprint("trabajos", __name__, url_prefix="/api/v1")


@rutas.post("/trabajos/<job_id>/cancelar")
def cancelar_trabajo(job_id: str) -> tuple[Response, int]:
    """Pide la cancelacion de un trabajo.

    Returns:
        ``200`` si el trabajo existe y se ha marcado para cancelar, ``404``
        si no hay ningun trabajo con ese identificador.
    """
    if servicio().cancelar(job_id):
        return jsonify({"job_id": job_id, "cancelado": True}), 200
    return jsonify({"error": f"No hay ningun trabajo con el id '{job_id}'."}), 404


def registrar(app: Any) -> None:
    """Monta las rutas de los trabajos en la app."""
    app.register_blueprint(rutas)
