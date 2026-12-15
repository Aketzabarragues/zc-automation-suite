"""Tests de las rutas de control de los trabajos en curso."""

from __future__ import annotations

import threading
from typing import Any

import pytest
from flask import Flask
from tests._dobles import TsRutasFalso

from zc_suite.nucleo.tia.eventos import BusEventos
from zc_suite.nucleo.tia.servicio import ServicioTIA
from zc_suite.nucleo.web.app import CLAVE_SERVICIO, crear_app
from zc_suite.nucleo.web.rutas import trabajos

BASE = "http://localhost:9484"


@pytest.fixture
def app() -> Flask:
    """App con el hilo de TIA, el bus y las rutas de trabajos montadas."""
    bus_eventos = BusEventos()
    servicio_tia = ServicioTIA(
        publicador=bus_eventos.publicar,
        cargador=lambda: TsRutasFalso(),
    )
    aplicacion = crear_app(servicio_tia, bus_eventos)
    aplicacion.config["TESTING"] = True
    trabajos.registrar(aplicacion)
    return aplicacion


@pytest.fixture
def cliente(app: Flask) -> Any:
    return app.test_client()


def test_cancelar_un_trabajo_inexistente_responde_404(cliente: Any) -> None:
    """Sin trabajo con ese id no hay nada que cancelar."""
    respuesta = cliente.post(
        "/api/v1/trabajos/no-existe/cancelar",
        base_url=BASE,
        headers={"Origin": BASE},
    )

    assert respuesta.status_code == 404
    assert "no-existe" in respuesta.get_json()["error"]


def test_cancelar_un_trabajo_en_curso_responde_200(app: Flask, cliente: Any) -> None:
    """El trabajo existe: se marca para cancelar y la ruta lo dice."""
    servicio: ServicioTIA = app.config[CLAVE_SERVICIO]
    arranque = threading.Event()
    seguir = threading.Event()

    def trabajo_lento(job: Any) -> dict[str, Any]:
        arranque.set()
        seguir.wait(5.0)
        return {}

    job_id = servicio.lanzar(trabajo_lento)
    assert arranque.wait(5.0)
    try:
        respuesta = cliente.post(
            f"/api/v1/trabajos/{job_id}/cancelar",
            base_url=BASE,
            headers={"Origin": BASE},
        )
    finally:
        seguir.set()

    assert respuesta.status_code == 200
    assert respuesta.get_json() == {"job_id": job_id, "cancelado": True}