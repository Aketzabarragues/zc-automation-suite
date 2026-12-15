"""La cache del Excel maestro: el volcado que vive en memoria.

Ningun test toca TIA: el Excel se construye aqui mismo.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any

from zc_suite.areas.alimentacion.config import ConfigArea
from zc_suite.areas.alimentacion.excel.almacen import AlmacenExcel


def test_el_almacen_guarda_el_volcado(
    excel_completo: Path,
    modelo: ConfigArea,
    esperado_plcs: dict[str, Any],
    tabla: Callable[..., dict[str, Any]],
) -> None:
    almacen = AlmacenExcel()
    almacen.config = modelo

    almacen.volcar(excel_completo)

    assert almacen.cargado is True
    assert almacen.archivo == "completo.xlsx"
    assert almacen.cargado_en
    estado = almacen.estado()
    assert estado["cargado"] is True
    assert estado["plcs"] == esperado_plcs
    assert tabla(estado, "ed")["filas"][0]["plc_tag"] == "V_ED_001"


def test_el_almacen_vacio_sale_vacio() -> None:
    almacen = AlmacenExcel()

    estado = almacen.estado()

    assert estado["cargado"] is False
    assert estado["archivo"] is None
    assert estado["plcs"] == []
    assert estado["dispositivos"] == []
    assert estado["avisos"] == []
    assert estado["entidades"] == {"columnas": [], "filas": []}


def test_vaciar_deja_el_almacen_sin_excel(
    excel_completo: Path,
    modelo: ConfigArea,
) -> None:
    almacen = AlmacenExcel()
    almacen.config = modelo
    almacen.volcar(excel_completo)

    almacen.vaciar()

    assert almacen.cargado is False
    assert almacen.archivo is None
    assert almacen.cargado_en is None
    assert almacen.estado()["plcs"] == []


# ── Concurrencia y referencias ──────────────────────────────────────────────


def _lanzar(
    operacion: Callable[[], None], terminado: threading.Event
) -> Callable[[], None]:
    """Ejecuta ``operacion`` y marca ``terminado`` al acabar."""

    def lanzar() -> None:
        operacion()
        terminado.set()

    return lanzar


def test_volcar_y_vaciar_no_tocan_el_estado_a_medias(
    excel_completo: Path,
    modelo: ConfigArea,
) -> None:
    """Las asignaciones del volcado y del vaciado van bajo un lock.

    Flask sirve con ``threaded=True``: un worker HTTP lee ``estado()``
    mientras el hilo de TIA vuelca o vacia. Sin lock, un lector
    concurrente podia ver filas nuevas con archivo o fecha viejos (o al
    reves con ``vaciar``).
    """
    almacen = AlmacenExcel()
    almacen.config = modelo
    almacen.volcar(excel_completo)

    operaciones = (
        ("vaciar", almacen.vaciar),
        ("volcar", lambda: almacen.volcar(excel_completo)),
    )
    for nombre, operacion in operaciones:
        terminado = threading.Event()
        hilo = threading.Thread(target=_lanzar(operacion, terminado))
        with almacen._lock:
            hilo.start()
            # Con el lock tomado, la operacion no puede asignar nada.
            assert terminado.wait(0.2) is False, f"{nombre} no respeta el lock"
        hilo.join(timeout=5)
        assert terminado.wait(5), f"{nombre} no termino al liberar el lock"


def test_estado_no_comparte_las_referencias_de_dominio(
    excel_completo: Path,
    modelo: ConfigArea,
) -> None:
    """``configuracion`` y ``entidades`` no salen como el dict interno.

    El resto de dominios recibian ``list()``/``dict()`` y estos dos el
    dict interno en si: un llamante que mutara la clave de arriba
    corrompia el almacen.
    """
    almacen = AlmacenExcel()
    almacen.config = modelo
    almacen.volcar(excel_completo)

    estado = almacen.estado()
    estado["configuracion"]["columnas"] = ["roto"]
    estado["entidades"]["filas"] = ["roto"]

    despues = almacen.estado()
    assert despues["configuracion"]["columnas"] != ["roto"]
    assert despues["entidades"]["filas"] != ["roto"]
