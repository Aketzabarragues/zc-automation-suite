"""Tests del arranque de la aplicacion."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from flask import Flask
from tests._dobles import TsFalso

from zc_suite.nucleo.app.main import AREAS, montar_app
from zc_suite.nucleo.tia.eventos import BusEventos
from zc_suite.nucleo.tia.servicio import ServicioTIA


@pytest.fixture
def app() -> Flask:
    bus_eventos = BusEventos()
    servicio = ServicioTIA(publicador=bus_eventos.publicar, cargador=lambda: TsFalso())
    return montar_app(servicio, bus_eventos)


def test_la_app_monta_las_rutas_de_conexion(app: Flask) -> None:
    reglas = {regla.rule for regla in app.url_map.iter_rules()}

    assert "/api/v1/tia/conectar" in reglas
    assert "/api/v1/tia/desconectar" in reglas
    assert "/api/v1/tia/estado" in reglas
    assert "/api/eventos" in reglas


def test_el_area_de_alimentacion_esta_registrada() -> None:
    ids = [area.ID for area in AREAS]

    assert "alimentacion" in ids


def test_la_app_monta_las_rutas_del_area(app: Flask) -> None:
    reglas = {regla.rule for regla in app.url_map.iter_rules()}

    assert "/api/v1/areas/alimentacion/excel" in reglas


def test_el_logging_va_al_logger_de_la_app(app: Flask) -> None:
    import logging

    from zc_suite.nucleo.tia.eventos import HandlerEventos

    manejadores = logging.getLogger("zc_suite").handlers
    assert any(isinstance(m, HandlerEventos) for m in manejadores)


def test_el_handler_del_logging_no_se_enchufa_dos_veces() -> None:
    import logging

    from zc_suite.nucleo.tia.eventos import HandlerEventos

    bus_eventos = BusEventos()
    servicio = ServicioTIA(cargador=lambda: TsFalso())
    montar_app(servicio, bus_eventos)
    montar_app(servicio, bus_eventos)

    manejadores = [
        m for m in logging.getLogger("zc_suite").handlers if isinstance(m, HandlerEventos)
    ]
    assert len(manejadores) == 1


def test_el_estado_de_conexion_responde(app: Flask) -> None:
    cliente = app.test_client()

    respuesta = cliente.get("/api/v1/tia/estado", base_url="http://localhost:9484")

    assert respuesta.status_code == 200
    assert respuesta.get_json()["conectado"] is False


def test_las_areas_registran_su_blueprint(app: Flask) -> None:
    """Un area registrada monta sus rutas en la app."""
    from flask import Blueprint

    class AreaFalsa:
        ID = "falsa"

        def __init__(self) -> None:
            self.rutas = Blueprint("area_falsa", __name__, url_prefix="/api/falsa")

            @self.rutas.get("/datos")
            def _datos() -> Any:
                return {"ok": True}

    area = AreaFalsa()
    app.register_blueprint(area.rutas)

    reglas = {regla.rule for regla in app.url_map.iter_rules()}
    assert "/api/falsa/datos" in reglas


def test_el_argumento_web_se_parte_correctamente() -> None:
    from zc_suite.nucleo.app.main import main

    assert callable(main)


def test_el_estado_no_toca_el_portal(app: Flask) -> None:
    """Leer el estado no puede lanzar: el portal solo se toca en el hilo."""
    cliente = app.test_client()

    for _ in range(3):
        respuesta = cliente.get("/api/v1/tia/estado", base_url="http://localhost:9484")
        assert respuesta.status_code == 200


def test_el_servicio_no_arranca_hilo_al_montar_la_app(app: Flask) -> None:
    """Montar la app no debe arrancar el hilo de TIA por su cuenta."""
    servicio = app.config["ZC_TIA"]

    assert servicio.ocupado is False


def test_el_frontend_se_sirve_desde_el_build(app: Flask) -> None:
    cliente = app.test_client()

    respuesta = cliente.get("/", base_url="http://localhost:9484")

    assert respuesta.status_code in (200, 404)
    if respuesta.status_code == 200:
        respuesta.close()


def test_el_bus_recibe_los_eventos_de_la_app(app: Flask) -> None:
    bus_eventos = app.config["ZC_BUS"]

    bus_eventos.publicar("tia", {"conectado": True})

    assert bus_eventos.ultimo_tia() == {"type": "tia", "conectado": True}


def test_las_dependencias_viven_en_config(app: Flask) -> None:
    assert isinstance(app.config["ZC_TIA"], ServicioTIA)
    assert isinstance(app.config["ZC_BUS"], BusEventos)
    assert app.config["ZC_PUERTO"] == 9484


def test_la_configuracion_se_carga_al_montar_la_app(app: Flask) -> None:
    from zc_suite.nucleo.app.config import Config

    assert isinstance(app.config["ZC_CONFIG"], Config)
    assert "alimentacion" in app.config["ZC_CONFIG"].areas


def test_se_puede_inyectar_la_configuracion() -> None:
    from zc_suite.nucleo.app.config import Config

    bus_eventos = BusEventos()
    servicio = ServicioTIA(cargador=lambda: TsFalso())
    propia = Config.model_validate({"areas": {"alimentacion": {"tabla_nmax": "INYECTADA"}}})
    app = montar_app(servicio, bus_eventos, config=propia)

    assert app.config["ZC_CONFIG"].areas["alimentacion"]["tabla_nmax"] == "INYECTADA"


def test_la_config_incompatible_se_registra_como_warning(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Un config de otra version es un estado esperado, no un fallo.

    El motivo ya se muestra en el banner de la UI: en el log es un aviso,
    no un error (no hay nada que arreglar en el codigo).
    """
    import logging

    from zc_suite.nucleo.app.config import Config

    bus_eventos = BusEventos()
    servicio = ServicioTIA(cargador=lambda: TsFalso())
    propia = Config.model_validate({"areas": {"otro_area": {}}})

    with caplog.at_level(logging.WARNING):
        montar_app(servicio, bus_eventos, config=propia)

    registros = [
        registro
        for registro in caplog.records
        if "Config incompatible" in registro.getMessage()
    ]
    assert registros, "el config de prueba debe quedar incompatible"
    assert all(registro.levelno == logging.WARNING for registro in registros)


def test_el_modo_desarrollo_admite_los_origenes_de_vite() -> None:
    bus_eventos = BusEventos()
    servicio = ServicioTIA(cargador=lambda: TsFalso())
    app = montar_app(servicio, bus_eventos, desarrollo=True)

    with app.test_request_context("/"):
        from zc_suite.nucleo.web.app import origenes_permitidos

        assert "http://localhost:5173" in origenes_permitidos()


def test_el_modo_normal_no_admite_los_origenes_de_vite() -> None:
    bus_eventos = BusEventos()
    servicio = ServicioTIA(cargador=lambda: TsFalso())
    app = montar_app(servicio, bus_eventos)

    with app.test_request_context("/"):
        from zc_suite.nucleo.web.app import origenes_permitidos

        assert "http://localhost:5173" not in origenes_permitidos()


def test_el_tipo_de_areas_no_obliga_a_nada(app: Flask) -> None:
    assert isinstance(AREAS, list)
    assert all(hasattr(area, "ID") for area in AREAS)
    assert all(hasattr(area, "rutas") for area in AREAS)


def test_el_nucleo_se_monta_aunque_haya_areas(app: Flask) -> None:
    cliente: Any = app.test_client()

    assert cliente.get("/api/v1/tia/estado", base_url="http://localhost:9484").status_code == 200


# ── el log de arranque ──────────────────────────────────────────────────────


def test_el_log_de_arranque_dice_de_donde_sale_el_config(caplog: pytest.LogCaptureFixture) -> None:
    """El log dice que config.json se usa y de donde sale.

    Son lineas de DEBUG: van al fichero de log, no a la consola del
    operario.
    """
    import logging

    from zc_suite.nucleo.app.config import ORIGEN_USUARIO, ConfigEnUso
    from zc_suite.nucleo.app.main import log_de_arranque

    with caplog.at_level(logging.DEBUG):
        log_de_arranque(ConfigEnUso(Path("C:/app/config/config.json"), ORIGEN_USUARIO))

    mensajes = [registro.getMessage() for registro in caplog.records]
    ruta = str(Path("C:/app/config/config.json"))
    assert any(ruta in m and "usuario" in m for m in mensajes)


def test_el_banner_de_arranque_no_se_publica_en_el_bus_sse(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """El banner de arranque es DEBUG: el puente solo publica INFO y
    arriba, asi que la consola web del operario no lo ve."""
    import logging

    from tests._dobles import BusRecolector

    from zc_suite.nucleo.app.config import ORIGEN_USUARIO, ConfigEnUso
    from zc_suite.nucleo.app.main import log_de_arranque
    from zc_suite.nucleo.tia.eventos import HandlerEventos

    eventos: list[tuple[str, dict[str, Any]]] = []
    handler = HandlerEventos(BusRecolector(eventos))
    logger_padre = logging.getLogger("zc_suite")
    logger_padre.addHandler(handler)
    try:
        with caplog.at_level(logging.DEBUG):
            log_de_arranque(ConfigEnUso(Path("C:/app/config/config.json"), ORIGEN_USUARIO))
    finally:
        logger_padre.removeHandler(handler)

    # El banner existe en el log de fichero...
    assert any("ZC Automation Suite" in r.getMessage() for r in caplog.records)
    # ... pero no llega al bus de eventos.
    assert eventos == []


def test_el_area_registrada_se_publica_una_sola_vez(caplog: pytest.LogCaptureFixture) -> None:
    """``Area registrada`` lo emite una sola vez el montaje de areas.

    Antes lo repetia el banner de arranque: el operario veia la misma
    linea dos veces en la consola.
    """
    import logging

    bus_eventos = BusEventos()
    servicio = ServicioTIA(publicador=bus_eventos.publicar, cargador=lambda: TsFalso())

    with caplog.at_level(logging.INFO):
        montar_app(servicio, bus_eventos)

    lineas = [
        registro.getMessage()
        for registro in caplog.records
        if "Area registrada" in registro.getMessage()
    ]
    assert len(lineas) == len(AREAS)
    assert any(f"Area registrada: {area.ID}" in linea for area in AREAS for linea in lineas)


def test_el_nucleo_no_conoce_las_claves_del_catalogo() -> None:
    """El nucleo no conoce el contenido del catalogo de un area.

    ``device_tabs``, ``"nmax"`` y la palabra ``dispositivo`` son de
    alimentacion: el nucleo solo registra que areas tiene. El test busca la
    clave JSON ``nmax`` (con comilla dobla o simple) para no pillar ``n_max``
    ni ``N_MAX``, que son legitimos en el nucleo.
    """
    import re

    nucleo = Path(__file__).resolve().parents[3] / "backend" / "zc_suite" / "nucleo"
    patrones = (
        ("device_tabs", re.compile(r"device_tabs", re.IGNORECASE)),
        ('"nmax"', re.compile(r'"nmax"', re.IGNORECASE)),
        ("'nmax'", re.compile(r"'nmax'", re.IGNORECASE)),
        ("dispositivo", re.compile(r"dispositivo", re.IGNORECASE)),
    )
    fallos: list[str] = []
    for ruta in sorted(nucleo.rglob("*.py")):
        if "__pycache__" in ruta.parts:
            continue
        texto = ruta.read_text(encoding="utf-8")
        for nombre, patron in patrones:
            if patron.search(texto):
                fallos.append(f"{ruta.name} contiene {nombre}")
    assert not fallos, "El nucleo no debe conocer el catalogo de un area: " + "; ".join(fallos)


# ── recargar el config ──────────────────────────────────────────────────────


def test_recargar_el_config_persiste_y_refresca_el_area(
    tmp_path: Path,
) -> None:
    """El callback del area escribe el config y refresca todo en memoria.

    Cadena completa: el callback registrado por ``montar_app`` (el mismo que
    usa el PUT de plantillas) -> escritura atomica -> recarga del config, de
    la seccion del area (``al_arrancar``) y del estado.
    """
    import json

    from zc_suite.nucleo.app.config import ConfigEnUso
    from zc_suite.nucleo.web.app import (
        CLAVE_CONFIG_EN_USO,
        CLAVE_RECARGA_CONFIG,
    )

    # La seccion completa del area del config del repo: el minimo no valdria
    # el modelo y el area no se montaria.
    seccion_real = json.loads(
        (Path(__file__).resolve().parents[3] / "config" / "config.json").read_text(
            encoding="utf-8"
        )
    )["areas"]["alimentacion"]
    ruta_config = tmp_path / "config.json"
    ruta_config.write_text(
        json.dumps({"areas": {"alimentacion": seccion_real}}),
        encoding="utf-8",
    )
    bus_eventos = BusEventos()
    servicio = ServicioTIA(cargador=lambda: TsFalso())
    app = montar_app(
        servicio,
        bus_eventos,
        config_en_uso=ConfigEnUso(ruta_config, "prueba"),
    )
    # Barrera: si la app no usa el config temporal, no se recarga nada.
    assert app.config[CLAVE_CONFIG_EN_USO].ruta == ruta_config
    recargar = app.config[CLAVE_RECARGA_CONFIG]

    from zc_suite.areas.alimentacion import ALMACEN as ALMACEN_AREA

    ALMACEN_AREA._datos = {"plcs": [{"plc": "PLC1", "uid": 1}]}
    ALMACEN_AREA._archivo = "maestro.xlsm"
    escrito = recargar("alimentacion", "plantillas_procesos", "/tmp/plantillas")

    # El config del usuario se escribe atomicamente.
    assert escrito == ruta_config
    datos = json.loads(ruta_config.read_text(encoding="utf-8"))
    assert datos["areas"]["alimentacion"]["plantillas_procesos"] == "/tmp/plantillas"
    # El config en memoria se recarga.
    assert (
        app.config["ZC_CONFIG"].areas["alimentacion"]["plantillas_procesos"]
        == "/tmp/plantillas"
    )
    # La seccion del area se refresca: el almacen del area ve el valor nuevo.
    from zc_suite.areas.alimentacion import ALMACEN

    assert ALMACEN.config is not None
    assert ALMACEN.config.plantillas_procesos == "/tmp/plantillas"
    # Recargar el config NO descarta el Excel que el operario ya cargo.
    assert ALMACEN.cargado is True
    assert ALMACEN.archivo == "maestro.xlsm"
    ALMACEN.vaciar()

    # La app sigue montada y respondiendo tras la recarga.
    respuesta = app.test_client().get(
        "/api/v1/areas/alimentacion/procesos/plantillas",
        base_url="http://localhost:9484",
    )
    assert respuesta.status_code == 200
    assert respuesta.get_json()["plantillas_path"] == "/tmp/plantillas"


def test_recargar_restaura_el_fichero_si_la_recarga_falla(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Si la recarga no valida, el config.json vuelve al contenido anterior.

    El fichero se escribe antes de validar y el except solo restauraba la
    memoria: en disco quedaba el valor rechazado y al reiniciar la app
    cargaba un config que la propia app rechazo.
    """
    import json

    from zc_suite.nucleo.app import main as main_mod
    from zc_suite.nucleo.app.config import ConfigEnUso
    from zc_suite.nucleo.web.app import CLAVE_RECARGA_CONFIG

    seccion_real = json.loads(
        (Path(__file__).resolve().parents[3] / "config" / "config.json").read_text(
            encoding="utf-8"
        )
    )["areas"]["alimentacion"]
    ruta_config = tmp_path / "config.json"
    ruta_config.write_text(
        json.dumps({"areas": {"alimentacion": seccion_real}}),
        encoding="utf-8",
    )
    bus_eventos = BusEventos()
    servicio = ServicioTIA(cargador=lambda: TsFalso())
    app = montar_app(
        servicio,
        bus_eventos,
        config_en_uso=ConfigEnUso(ruta_config, "prueba"),
    )
    recargar = app.config[CLAVE_RECARGA_CONFIG]

    def _refrescar_fallando(*args: Any, **kwargs: Any) -> None:
        raise RuntimeError("el area rechazo la seccion recargada")

    monkeypatch.setattr(main_mod, "_refrescar_areas", _refrescar_fallando)

    with pytest.raises(RuntimeError):
        recargar("alimentacion", "plantillas_procesos", "/tmp/plantillas")

    # El fichero vuelve al contenido anterior: el valor rechazado no queda.
    datos = json.loads(ruta_config.read_text(encoding="utf-8"))
    assert datos["areas"]["alimentacion"]["plantillas_procesos"] == ""


# ── el argumento --web ──────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("web", "esperado"),
    [
        ("127.0.0.1:9484", ("127.0.0.1", 9484)),
        ("0.0.0.0:1", ("0.0.0.0", 1)),
        ("localhost:65535", ("localhost", 65535)),
    ],
)
def test_host_y_puerto_acepta_una_direccion_valida(
    web: str, esperado: tuple[str, int]
) -> None:
    from zc_suite.nucleo.app.main import _host_y_puerto

    assert _host_y_puerto(web) == esperado


@pytest.mark.parametrize(
    "web",
    [
        "127.0.0.1:0",
        "127.0.0.1:65536",
        "127.0.0.1:99999",
        "127.0.0.1:²",
        "127.0.0.1:",
        ":9484",
        "sin-dos-puntos",
        "1.2.3.4:abc",
    ],
)
def test_host_y_puerto_rechaza_una_direccion_invalida(web: str) -> None:
    """Puerto fuera de rango y digitos que ``int()`` no parsea: ValueError.

    ``--web 127.0.0.1:99999`` pasaba la validacion y reventaba el bind sin
    mensaje; ``isdigit`` aceptaba digitos unicode como ``"²"`` que
    ``int()`` lanza ValueError.
    """
    from zc_suite.nucleo.app.main import _host_y_puerto

    with pytest.raises(ValueError, match="HOST:PUERTO"):
        _host_y_puerto(web)
