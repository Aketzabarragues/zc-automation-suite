"""Tests de las rutas del PLC: listar, escanear, seleccionar y editar bloques."""

from __future__ import annotations

import threading
from datetime import datetime, timedelta
from typing import Any

import pytest
from flask import Flask, jsonify
from tests._dobles import TsRutasFalso

from zc_suite.nucleo.sesion import CLAVE_SESION, Sesion
from zc_suite.nucleo.tia.eventos import BusEventos
from zc_suite.nucleo.tia.servicio import ServicioTIA
from zc_suite.nucleo.web.app import CLAVE_SERVICIO, crear_app
from zc_suite.nucleo.web.rutas import plc

BASE = "http://localhost:9484"


@pytest.fixture
def app() -> Flask:
    """App con el hilo de TIA, el bus y las rutas del PLC montadas."""
    bus_eventos = BusEventos()
    servicio_tia = ServicioTIA(
        publicador=bus_eventos.publicar,
        cargador=lambda: TsRutasFalso(),
    )
    aplicacion = crear_app(servicio_tia, bus_eventos)
    aplicacion.config["TESTING"] = True
    plc.registrar(aplicacion)
    return aplicacion


@pytest.fixture
def cliente(app: Flask) -> Any:
    return app.test_client()


# ── la lista de PLCs ───────────────────────────────────────────────────────


def test_listar_plcs_responde_202_con_el_job_id(cliente: Any) -> None:
    respuesta = cliente.post("/api/v1/tia/plcs/listar", base_url=BASE, headers={"Origin": BASE})

    assert respuesta.status_code == 202
    assert respuesta.get_json()["job_id"]


def test_listar_plcs_sin_origin_se_rechaza(cliente: Any) -> None:
    respuesta = cliente.post("/api/v1/tia/plcs/listar")

    assert respuesta.status_code == 403


# ── el escaneo ─────────────────────────────────────────────────────────────


def test_escanear_responde_202_con_el_job_id(cliente: Any) -> None:
    respuesta = cliente.post(
        "/api/v1/tia/plcs/ZC_PLC_STD/escanear",
        base_url=BASE,
        headers={"Origin": BASE},
    )

    assert respuesta.status_code == 202
    assert respuesta.get_json()["job_id"]


def test_escanear_plc_desconocido_responde_400_sin_encolar(
    app: Flask,
    cliente: Any,
    lanzador: _LanzadorDoble,
) -> None:
    """Un PLC que no esta en la lista de la sesion no se escanea.

    Sin esta validacion el 202 encolaba un trabajo que fallaba despues por
    el stream SSE, en vez de responder 400 inmediato.
    """
    _sesion_de(app).guardar_plcs([{"nombre": "ZC_PLC_A"}])

    respuesta = cliente.post(
        "/api/v1/tia/plcs/PLC-inventado/escanear",
        base_url=BASE,
        headers={"Origin": BASE},
    )

    assert respuesta.status_code == 400
    assert lanzador.trabajos == []


# ── seleccionar ────────────────────────────────────────────────────────────


class _LanzadorDoble:
    """Cuenta los trabajos que se encolan."""

    def __init__(self) -> None:
        self.trabajos: list[tuple[Any, dict[str, Any]]] = []

    def __call__(self, funcion: Any, **params: Any) -> tuple[Any, int]:
        self.trabajos.append((funcion, params))
        return jsonify({"job_id": "job-de-prueba"}), 202


@pytest.fixture
def lanzador(monkeypatch: pytest.MonkeyPatch) -> _LanzadorDoble:
    """El encolado de trabajos, sin encolar de verdad."""
    doble = _LanzadorDoble()
    monkeypatch.setattr(plc, "lanzar", doble)
    return doble


def _sesion_de(app: Flask) -> Sesion:
    """La sesion que tiene la app."""
    return app.config[CLAVE_SESION]


def test_seleccionar_sin_escaneo_encola_el_escaneo(
    app: Flask,
    cliente: Any,
    lanzador: _LanzadorDoble,
) -> None:
    """Sin escaneo, seleccionar escanea: una sola vez."""
    respuesta = cliente.post(
        "/api/v1/tia/plcs/seleccionar",
        json={"plc": "ZC_PLC_STD"},
        base_url=BASE,
        headers={"Origin": BASE},
    )

    assert respuesta.status_code == 202
    assert len(lanzador.trabajos) == 1
    assert lanzador.trabajos[0][1]["plc"] == "ZC_PLC_STD"


def test_seleccionar_con_escaneo_fresco_no_escanea(
    app: Flask,
    cliente: Any,
    lanzador: _LanzadorDoble,
) -> None:
    """Con un escaneo de menos de 5 minutos no hace falta escanear otra vez."""
    _sesion_de(app).guardar_escaneo("ZC_PLC_STD", [{"nombre": "DB2000_ED"}], [], [])

    respuesta = cliente.post(
        "/api/v1/tia/plcs/seleccionar",
        json={"plc": "ZC_PLC_STD"},
        base_url=BASE,
        headers={"Origin": BASE},
    )

    assert respuesta.status_code == 200
    assert lanzador.trabajos == []
    # Sin trabajo que encolar no puede haber 409: la seleccion se aplica.
    assert _sesion_de(app).seleccionado == "ZC_PLC_STD"
    cuerpo = respuesta.get_json()
    assert cuerpo["plc"] == "ZC_PLC_STD"
    assert cuerpo["escaneo"]["bloques"] == [{"nombre": "DB2000_ED"}]


def test_seleccionar_con_escaneo_caducado_escanea_una_sola_vez(
    app: Flask,
    cliente: Any,
    lanzador: _LanzadorDoble,
) -> None:
    """Un escaneo caducado no sirve: hay que rehacerlo, pero una vez."""
    sesion = _sesion_de(app)
    sesion.guardar_escaneo("ZC_PLC_STD", [], [], [])
    escaneo = sesion.escaneo("ZC_PLC_STD")
    assert escaneo is not None
    escaneo.momento = datetime.now() - timedelta(seconds=301)

    respuesta = cliente.post(
        "/api/v1/tia/plcs/seleccionar",
        json={"plc": "ZC_PLC_STD"},
        base_url=BASE,
        headers={"Origin": BASE},
    )

    assert respuesta.status_code == 202
    assert len(lanzador.trabajos) == 1


def test_seleccionar_una_sola_vez_no_escanea_dos_veces(
    app: Flask,
    cliente: Any,
    lanzador: _LanzadorDoble,
) -> None:
    """Seleccionar dos veces el mismo PLC no encadena dos escaneos.

    En la app anterior, seleccionar un PLC disparaba el escaneo dos veces:
    mantienia TIA ocupado y hacia fallar el primer commit.
    """
    sesion = _sesion_de(app)
    sesion.guardar_escaneo("ZC_PLC_STD", [], [], [])

    for _ in range(2):
        respuesta = cliente.post(
            "/api/v1/tia/plcs/seleccionar",
            json={"plc": "ZC_PLC_STD"},
            base_url=BASE,
            headers={"Origin": BASE},
        )
        assert respuesta.status_code == 200

    assert lanzador.trabajos == []


def test_seleccionar_guarda_la_seleccion_en_el_servidor(
    app: Flask,
    cliente: Any,
    lanzador: _LanzadorDoble,
) -> None:
    """La seleccion vive en el backend: un F5 no la pierde."""
    cliente.post(
        "/api/v1/tia/plcs/seleccionar",
        json={"plc": "ZC_PLC_STD"},
        base_url=BASE,
        headers={"Origin": BASE},
    )

    assert _sesion_de(app).seleccionado == "ZC_PLC_STD"


def test_seleccionar_sin_plc_responde_400(cliente: Any) -> None:
    respuesta = cliente.post(
        "/api/v1/tia/plcs/seleccionar",
        json={},
        base_url=BASE,
        headers={"Origin": BASE},
    )

    assert respuesta.status_code == 400


def test_seleccionar_sin_origin_se_rechaza(cliente: Any) -> None:
    respuesta = cliente.post(
        "/api/v1/tia/plcs/seleccionar",
        json={"plc": "ZC_PLC_STD"},
    )

    assert respuesta.status_code == 403


def test_seleccionar_ocupado_no_muta_la_sesion(app: Flask, cliente: Any) -> None:
    """Si el trabajo no se encola (409), la sesion queda intacta.

    Seleccionar un PLC distinto borra los datos de area del PLC anterior.
    Si el escaneo no llega a encolarse (hilo de TIA ocupado), la sesion no
    debe haber cambiado de PLC ni perdido los datos de area. El 409 sale
    del camino real: el ``lanzar`` de la app captura el ``OcupadoError``
    del servicio, que se ocupa con un trabajo que bloquea.
    """
    sesion = _sesion_de(app)
    sesion.guardar_plcs([{"nombre": "ZC_PLC_A"}, {"nombre": "ZC_PLC_B"}])
    sesion.seleccionar("ZC_PLC_A")
    sesion.guardar_dato_area("alimentacion", "prevision", {"bloques": ["DB1"]})

    servicio: ServicioTIA = app.config[CLAVE_SERVICIO]
    arranque = threading.Event()
    seguir = threading.Event()

    def trabajo_lento(job: Any) -> dict[str, Any]:
        arranque.set()
        seguir.wait(5.0)
        return {}

    servicio.lanzar(trabajo_lento)
    assert arranque.wait(5.0)
    try:
        respuesta = cliente.post(
            "/api/v1/tia/plcs/seleccionar",
            json={"plc": "ZC_PLC_B"},
            base_url=BASE,
            headers={"Origin": BASE},
        )
    finally:
        seguir.set()

    assert respuesta.status_code == 409
    # La sesion no ha cambiado de PLC.
    assert sesion.seleccionado == "ZC_PLC_A"
    # Los datos de area del PLC anterior siguen intactos.
    assert sesion.datos_area("alimentacion") == {"prevision": {"bloques": ["DB1"]}}


def test_seleccionar_plc_desconocido_responde_400_sin_tocar_la_sesion(
    app: Flask,
    cliente: Any,
    lanzador: _LanzadorDoble,
) -> None:
    """Un PLC que no esta en la lista de la sesion no se puede seleccionar."""
    sesion = _sesion_de(app)
    sesion.guardar_plcs([{"nombre": "ZC_PLC_A"}])
    sesion.seleccionar("ZC_PLC_A")

    respuesta = cliente.post(
        "/api/v1/tia/plcs/seleccionar",
        json={"plc": "PLC-inventado"},
        base_url=BASE,
        headers={"Origin": BASE},
    )

    assert respuesta.status_code == 400
    # La sesion no se ha tocado: sigue en ZC_PLC_A.
    assert sesion.seleccionado == "ZC_PLC_A"
    assert lanzador.trabajos == []


# ── preparar y editar ──────────────────────────────────────────────────────

def test_preparar_responde_202_con_el_job_id(cliente: Any) -> None:
    respuesta = cliente.post(
        "/api/v1/tia/plcs/ZC_PLC_STD/bloques/preparar",
        json={"bloques": ["OB1_MAIN"]},
        base_url=BASE,
        headers={"Origin": BASE},
    )

    assert respuesta.status_code == 202
    assert respuesta.get_json()["job_id"]


def test_preparar_sin_bloques_responde_400(cliente: Any) -> None:
    respuesta = cliente.post(
        "/api/v1/tia/plcs/ZC_PLC_STD/bloques/preparar",
        json={"bloques": []},
        base_url=BASE,
        headers={"Origin": BASE},
    )

    assert respuesta.status_code == 400


@pytest.mark.parametrize("bloques", ["OB1_MAIN", {"OB1": True}, 123])
def test_preparar_con_bloques_que_no_es_lista_responde_400(
    cliente: Any,
    lanzador: _LanzadorDoble,
    bloques: Any,
) -> None:
    """``bloques`` debe ser una lista de nombres.

    Antes una cadena se iteraba caracter a caracter y un dict iteraba sus
    claves: el trabajo se encolaba y terminaba OK con una lista inventada.
    """
    respuesta = cliente.post(
        "/api/v1/tia/plcs/ZC_PLC_STD/bloques/preparar",
        json={"bloques": bloques},
        base_url=BASE,
        headers={"Origin": BASE},
    )

    assert respuesta.status_code == 400
    assert lanzador.trabajos == []


def test_preparar_con_nombres_que_no_son_cadenas_responde_400(
    cliente: Any,
    lanzador: _LanzadorDoble,
) -> None:
    respuesta = cliente.post(
        "/api/v1/tia/plcs/ZC_PLC_STD/bloques/preparar",
        json={"bloques": ["OB1_MAIN", 123]},
        base_url=BASE,
        headers={"Origin": BASE},
    )

    assert respuesta.status_code == 400
    assert lanzador.trabajos == []


@pytest.mark.parametrize("cuerpo", [[1, 2, 3], "texto", 5])
def test_cuerpo_que_no_es_objeto_responde_400(
    cliente: Any,
    lanzador: _LanzadorDoble,
    cuerpo: Any,
) -> None:
    """Un cuerpo JSON que no es objeto da 400, no 500.

    Antes ``datos.get(...)`` lanzaba ``AttributeError`` sobre una lista y el
    handler 500 respondia "Error interno." en las tres rutas del PLC.
    """
    rutas = [
        "/api/v1/tia/plcs/seleccionar",
        "/api/v1/tia/plcs/ZC_PLC_STD/bloques/preparar",
        "/api/v1/tia/plcs/ZC_PLC_STD/bloques/editar",
    ]

    for ruta in rutas:
        respuesta = cliente.post(ruta, json=cuerpo, base_url=BASE, headers={"Origin": BASE})
        assert respuesta.status_code == 400, ruta

    assert lanzador.trabajos == []


def test_editar_responde_202_con_el_job_id(cliente: Any) -> None:
    respuesta = cliente.post(
        "/api/v1/tia/plcs/ZC_PLC_STD/bloques/editar",
        json={"cambios": {"OB1_MAIN": {"Name": "OB1_NUEVO"}}},
        base_url=BASE,
        headers={"Origin": BASE},
    )

    assert respuesta.status_code == 202
    assert respuesta.get_json()["job_id"]


def test_preparar_y_editar_con_plc_desconocido_responden_400(
    app: Flask,
    cliente: Any,
    lanzador: _LanzadorDoble,
) -> None:
    """El parametro de ruta ``<plc>`` se valida contra la lista de la sesion.

    Sin esta validacion el nombre viaja crudo hasta TIA y el fallo llega
    despues por el stream SSE, en vez de un 400 inmediato.
    """
    _sesion_de(app).guardar_plcs([{"nombre": "ZC_PLC_A"}])

    preparar = cliente.post(
        "/api/v1/tia/plcs/PLC-inventado/bloques/preparar",
        json={"bloques": ["OB1_MAIN"]},
        base_url=BASE,
        headers={"Origin": BASE},
    )
    editar = cliente.post(
        "/api/v1/tia/plcs/PLC-inventado/bloques/editar",
        json={"cambios": {"OB1_MAIN": {"Name": "OB1_NUEVO"}}},
        base_url=BASE,
        headers={"Origin": BASE},
    )

    assert preparar.status_code == 400
    assert editar.status_code == 400
    assert lanzador.trabajos == []


def test_editar_sin_cambios_responde_400(cliente: Any) -> None:
    respuesta = cliente.post(
        "/api/v1/tia/plcs/ZC_PLC_STD/bloques/editar",
        json={"cambios": {}},
        base_url=BASE,
        headers={"Origin": BASE},
    )

    assert respuesta.status_code == 400


def test_editar_con_cambios_vacios_responde_400(cliente: Any) -> None:
    respuesta = cliente.post(
        "/api/v1/tia/plcs/ZC_PLC_STD/bloques/editar",
        json={"cambios": "esto no es un diccionario"},
        base_url=BASE,
        headers={"Origin": BASE},
    )

    assert respuesta.status_code == 400


def test_editar_con_propiedades_offline_responde_202(cliente: Any) -> None:
    """Title, Comment, Author y Version son propiedades validas."""
    respuesta = cliente.post(
        "/api/v1/tia/plcs/ZC_PLC_STD/bloques/editar",
        json={
            "cambios": {
                "OB1_MAIN": {
                    "Title": "El titulo",
                    "Comment": "El comentario",
                    "Author": "HCR",
                    "Version": "2.0",
                }
            }
        },
        base_url=BASE,
        headers={"Origin": BASE},
    )

    assert respuesta.status_code == 202


def test_editar_con_propiedad_desconocida_responde_400(cliente: Any) -> None:
    respuesta = cliente.post(
        "/api/v1/tia/plcs/ZC_PLC_STD/bloques/editar",
        json={"cambios": {"OB1_MAIN": {"Color": "azul"}}},
        base_url=BASE,
        headers={"Origin": BASE},
    )

    assert respuesta.status_code == 400
    assert "Color" in respuesta.get_json()["error"]


def test_editar_con_propiedades_que_no_son_dict_responde_400(cliente: Any) -> None:
    respuesta = cliente.post(
        "/api/v1/tia/plcs/ZC_PLC_STD/bloques/editar",
        json={"cambios": {"OB1_MAIN": "OB1_NUEVO"}},
        base_url=BASE,
        headers={"Origin": BASE},
    )

    assert respuesta.status_code == 400


@pytest.mark.parametrize("valor", ["", None, "abc", True])
def test_editar_con_numero_invalido_responde_400_sin_encolar(
    cliente: Any,
    lanzador: _LanzadorDoble,
    valor: Any,
) -> None:
    """El numero de bloque se valida ANTES de encolar el trabajo.

    Con un valor invalido el operario recibe un 400 accionable, no un 202
    cuyo trabajo termina en error por el stream SSE.
    """
    respuesta = cliente.post(
        "/api/v1/tia/plcs/ZC_PLC_STD/bloques/editar",
        json={"cambios": {"OB1_MAIN": {"Number": valor}}},
        base_url=BASE,
        headers={"Origin": BASE},
    )

    assert respuesta.status_code == 400
    assert "numero" in respuesta.get_json()["error"].lower()
    assert lanzador.trabajos == []


@pytest.mark.parametrize("valor", [None, "", "  ", 25, True, []])
def test_editar_con_nombre_invalido_responde_400_sin_encolar(
    cliente: Any,
    lanzador: _LanzadorDoble,
    valor: Any,
) -> None:
    """El nombre de bloque se valida ANTES de encolar el trabajo.

    Con un valor invalido el operario recibe un 400 accionable, no un 202
    cuyo trabajo termina en error por el stream SSE. Y sin tocar TIA: un
    ``None`` se convertiria en el nombre ``"None"``.
    """
    respuesta = cliente.post(
        "/api/v1/tia/plcs/ZC_PLC_STD/bloques/editar",
        json={"cambios": {"OB1_MAIN": {"Name": valor}}},
        base_url=BASE,
        headers={"Origin": BASE},
    )

    assert respuesta.status_code == 400
    assert "nombre" in respuesta.get_json()["error"].lower()
    assert lanzador.trabajos == []


@pytest.mark.parametrize("valor", [0, "123", 25])
def test_editar_con_numero_valido_responde_202(
    cliente: Any,
    lanzador: _LanzadorDoble,
    valor: Any,
) -> None:
    """0 es un numero valido y las cadenas numericas tambien."""
    respuesta = cliente.post(
        "/api/v1/tia/plcs/ZC_PLC_STD/bloques/editar",
        json={"cambios": {"OB1_MAIN": {"Number": valor}}},
        base_url=BASE,
        headers={"Origin": BASE},
    )

    assert respuesta.status_code == 202
    assert len(lanzador.trabajos) == 1
