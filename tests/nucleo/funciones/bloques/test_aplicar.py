"""Tests del FB que aplica los cambios a los bloques."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from zc_suite.nucleo.funciones.bloques.aplicar import aplicar
from zc_suite.nucleo.sesion import Sesion


def test_editar_aplica_los_cambios_y_refresca(
    entorno: Any,
    esperar_job: Callable[[list[tuple[str, dict[str, Any]]], str], dict[str, Any]],
    pasos: Callable[[list[tuple[str, dict[str, Any]]]], list[str]],
) -> None:
    servicio, _ts, bloques, eventos = entorno

    job_id = servicio.lanzar(
        aplicar,
        plc="ZC_PLC_STD",
        cambios={"DB10": {"Name": "DB10_NUEVO"}},
        sesion=Sesion(),
    )
    evento = esperar_job(eventos, job_id)

    assert evento["estado"] == "ok"
    assert pasos(eventos) == [
        "validar",
        "diferencias",
        "aplicar",
        "verificar",
        "refrescar",
    ]
    assert bloques[0].get_name() == "DB10_NUEVO"
    refrescados = evento["resultado"]["bloques"]
    assert [bloque["nombre"] for bloque in refrescados] == ["DB10_NUEVO", "OB1_MAIN"]


def test_editar_sin_cambios_falla(
    entorno: Any,
    esperar_job: Callable[[list[tuple[str, dict[str, Any]]], str], dict[str, Any]],
) -> None:
    servicio, _ts, _bloques, eventos = entorno

    job_id = servicio.lanzar(aplicar, plc="ZC_PLC_STD", cambios={}, sesion=Sesion())
    evento = esperar_job(eventos, job_id)

    assert evento["estado"] == "error"
    assert "No hay cambios" in evento["error"]


def test_editar_con_props_vacias_falla(
    entorno: Any,
    esperar_job: Callable[[list[tuple[str, dict[str, Any]]], str], dict[str, Any]],
) -> None:
    """Props vacios no son un no-op con estado ok: el trabajo falla y no
    toca el portal."""
    servicio, ts, bloques, eventos = entorno

    job_id = servicio.lanzar(
        aplicar,
        plc="ZC_PLC_STD",
        cambios={"DB10": {}},
        sesion=Sesion(),
    )
    evento = esperar_job(eventos, job_id)

    assert evento["estado"] == "error"
    assert "No hay cambios" in evento["error"]
    assert "'DB10'" in evento["error"]
    assert ts.portal.proyecto.transacciones == []
    assert bloques[0].llamadas == []


@pytest.mark.parametrize("valor", ["", None, "abc"])
def test_editar_rechaza_un_numero_invalido_sin_tocar_el_portal(
    entorno: Any,
    esperar_job: Callable[[list[tuple[str, dict[str, Any]]], str], dict[str, Any]],
    valor: Any,
) -> None:
    """El numero invalido se rechaza en el paso 'validar'.

    No se abre transaccion ni se llama a set_property: ``str(None)`` es
    ``"None"`` y TIA se quedaria con ese texto como numero de bloque.
    """
    servicio, ts, bloques, eventos = entorno

    job_id = servicio.lanzar(
        aplicar,
        plc="ZC_PLC_STD",
        cambios={"DB10": {"Number": valor}},
        sesion=Sesion(),
    )
    evento = esperar_job(eventos, job_id)

    assert evento["estado"] == "error"
    assert "numero" in evento["error"].lower()
    assert ts.portal.proyecto.transacciones == []
    assert bloques[0].llamadas == []
    assert bloques[0].propiedades["Number"] == "10"


@pytest.mark.parametrize("valor", [None, "", "  ", 25, True, []])
def test_editar_rechaza_un_nombre_invalido_sin_tocar_el_portal(
    entorno: Any,
    esperar_job: Callable[[list[tuple[str, dict[str, Any]]], str], dict[str, Any]],
    valor: Any,
) -> None:
    """El nombre invalido se rechaza en el paso 'validar'.

    No se abre transaccion ni se llama a set_property: ``str(None)`` es
    ``"None"`` y TIA se quedaria con el bloque renombrado a ``"None"``.
    """
    servicio, ts, bloques, eventos = entorno

    job_id = servicio.lanzar(
        aplicar,
        plc="ZC_PLC_STD",
        cambios={"OB1_MAIN": {"Name": valor}},
        sesion=Sesion(),
    )
    evento = esperar_job(eventos, job_id)

    assert evento["estado"] == "error"
    assert "nombre" in evento["error"].lower()
    assert ts.portal.proyecto.transacciones == []
    assert bloques[0].llamadas == []


@pytest.mark.parametrize(
    ("valor", "esperado"),
    [(0, "0"), ("123", "123"), (25, "25")],
)
def test_editar_acepta_los_numeros_validos(
    entorno: Any,
    esperar_job: Callable[[list[tuple[str, dict[str, Any]]], str], dict[str, Any]],
    valor: Any,
    esperado: str,
) -> None:
    """0 es valido (no se rechaza por ser falsy) y las cadenas numericas
    se normalizan a entero antes de llegar a TIA."""
    servicio, _ts, bloques, eventos = entorno

    job_id = servicio.lanzar(
        aplicar,
        plc="ZC_PLC_STD",
        cambios={"DB10": {"Number": valor}},
        sesion=Sesion(),
    )
    evento = esperar_job(eventos, job_id)

    assert evento["estado"] == "ok"
    assert bloques[0].propiedades["Number"] == esperado


def test_editar_actualiza_el_escaneo_de_la_sesion(
    entorno: Any,
    esperar_job: Callable[[list[tuple[str, dict[str, Any]]], str], dict[str, Any]],
) -> None:
    """Tras aplicar, el escaneo del PLC refleja los nombres nuevos."""
    servicio, _ts, _bloques, eventos = entorno
    sesion = Sesion()
    sesion.guardar_escaneo(
        "ZC_PLC_STD",
        [{"nombre": "DB10"}, {"nombre": "OB1_MAIN"}],
        [{"nombre": "2000_Disp_ED"}],
        [],
    )

    job_id = servicio.lanzar(
        aplicar,
        plc="ZC_PLC_STD",
        cambios={"DB10": {"Name": "DB10_NUEVO"}},
        sesion=sesion,
    )
    esperar_job(eventos, job_id)

    escaneo = sesion.escaneo("ZC_PLC_STD")
    assert escaneo is not None
    assert [bloque["nombre"] for bloque in escaneo.bloques] == ["DB10_NUEVO", "OB1_MAIN"]
    # Las tablas de tags no cambian al renombrar un bloque: se conservan.
    assert escaneo.tablas == [{"nombre": "2000_Disp_ED"}]


def test_editar_sin_escaneo_previo_no_inventa_uno(
    entorno: Any,
    esperar_job: Callable[[list[tuple[str, dict[str, Any]]], str], dict[str, Any]],
) -> None:
    """Un escaneo con solo bloques no vale: no se crea."""
    servicio, _ts, _bloques, eventos = entorno
    sesion = Sesion()

    job_id = servicio.lanzar(
        aplicar,
        plc="ZC_PLC_STD",
        cambios={"DB10": {"Name": "DB10_NUEVO"}},
        sesion=sesion,
    )
    esperar_job(eventos, job_id)

    assert sesion.escaneo("ZC_PLC_STD") is None


# ── fase offline (SimaticSD) ────────────────────────────────────────────────


def test_aplicar_offline_por_simaticsd(
    entorno: Any,
    esperar_job: Callable[[list[tuple[str, dict[str, Any]]], str], dict[str, Any]],
    pasos: Callable[[list[tuple[str, dict[str, Any]]]], list[str]],
) -> None:
    """Title y Comment viajan offline: compilar, exportar, editar, importar, verificar."""
    servicio, ts, _bloques, eventos = entorno

    job_id = servicio.lanzar(
        aplicar,
        plc="ZC_PLC_STD",
        cambios={"DB10": {"Title": "El titulo", "Comment": "El comentario"}},
        sesion=Sesion(),
    )
    evento = esperar_job(eventos, job_id)

    assert evento["estado"] == "ok"
    assert pasos(eventos) == [
        "validar",
        "diferencias",
        "compilar",
        "exportar",
        "editar",
        "importar",
        "verificar",
        "refrescar",
    ]
    # Sin cambios online no hay paso "aplicar" ni aplicados.
    assert evento["resultado"]["aplicados"] == []
    assert evento["resultado"]["offline"] == ["DB10"]
    # El import hace match UPDATE por nombre: sin carpeta destino.
    importaciones = ts.portal.proyecto.plc.importaciones
    assert len(importaciones) == 1
    assert importaciones[0]["target_folder_path"] is None


def test_aplicar_mixto_exporta_solo_lo_que_cambia_offline(
    entorno: Any,
    esperar_job: Callable[[list[tuple[str, dict[str, Any]]], str], dict[str, Any]],
    pasos: Callable[[list[tuple[str, dict[str, Any]]]], list[str]],
    tmp_path: Path,
) -> None:
    """Un bloque que solo cambia de nombre no se exporta ni se lista offline."""
    servicio, _ts, _bloques, eventos = entorno

    job_id = servicio.lanzar(
        aplicar,
        plc="ZC_PLC_STD",
        cambios={
            "DB10": {"Name": "DB10_NUEVO"},
            "OB1_MAIN": {"Title": "El titulo"},
        },
        sesion=Sesion(),
    )
    evento = esperar_job(eventos, job_id)

    assert evento["estado"] == "ok"
    assert [a["bloque"] for a in evento["resultado"]["aplicados"]] == ["DB10"]
    assert evento["resultado"]["offline"] == ["OB1_MAIN"]
    # Solo el bloque con cambios offline se exporto.
    export = tmp_path / "editor_bloques" / "edicion"
    ficheros = sorted(fichero.name for fichero in export.rglob("*") if fichero.is_file())
    assert ficheros == ["OB1_MAIN.s7dcl", "OB1_MAIN.s7res"]


def test_aplicar_offline_con_renombrio(
    entorno: Any,
    esperar_job: Callable[[list[tuple[str, dict[str, Any]]], str], dict[str, Any]],
) -> None:
    """El offline se aplica con el nombre nuevo, despues de la transaccion online."""
    servicio, ts, bloques, eventos = entorno

    job_id = servicio.lanzar(
        aplicar,
        plc="ZC_PLC_STD",
        cambios={"DB10": {"Name": "DB10_NUEVO", "Title": "El titulo"}},
        sesion=Sesion(),
    )
    evento = esperar_job(eventos, job_id)

    assert evento["estado"] == "ok"
    assert evento["resultado"]["offline"] == ["DB10_NUEVO"]
    assert bloques[0].get_name() == "DB10_NUEVO"
    # El import llega con el nombre nuevo, en la carpeta de edicion.
    importaciones = ts.portal.proyecto.plc.importaciones
    assert len(importaciones) == 1
    assert importaciones[0]["import_root_directory"].endswith("edicion")


def test_aplicar_offline_exige_v21(
    entorno_v18: Any,
    esperar_job: Callable[[list[tuple[str, dict[str, Any]]], str], dict[str, Any]],
) -> None:
    servicio, _ts, _bloques, eventos = entorno_v18

    job_id = servicio.lanzar(
        aplicar,
        plc="ZC_PLC_STD",
        cambios={"DB10": {"Title": "El titulo"}},
        sesion=Sesion(),
    )
    evento = esperar_job(eventos, job_id)

    assert evento["estado"] == "error"
    assert "V21" in evento["error"]


def test_aplicar_offline_compilacion_fallida_aborta(
    entorno: Any,
    esperar_job: Callable[[list[tuple[str, dict[str, Any]]], str], dict[str, Any]],
) -> None:
    """Si un bloque no compila no se toca: se aborta antes del import."""
    servicio, ts, bloques, eventos = entorno
    bloques[0].is_consistent = lambda: False
    bloques[0].fallo_compilar = RuntimeError("boom")

    job_id = servicio.lanzar(
        aplicar,
        plc="ZC_PLC_STD",
        cambios={"DB10": {"Title": "El titulo"}},
        sesion=Sesion(),
    )
    evento = esperar_job(eventos, job_id)

    assert evento["estado"] == "error"
    assert "compilar" in evento["error"]
    assert "confirmados en TIA" in evento["error"]
    assert ts.portal.proyecto.plc.importaciones == []


def test_aplicar_offline_exporta_solo_lo_que_pide(
    entorno: Any,
    esperar_job: Callable[[list[tuple[str, dict[str, Any]]], str], dict[str, Any]],
) -> None:
    """Un bloque que no esta en el PLC no se exporta: se aborta."""
    servicio, ts, _bloques, eventos = entorno

    job_id = servicio.lanzar(
        aplicar,
        plc="ZC_PLC_STD",
        cambios={"DB404": {"Title": "El titulo"}},
        sesion=Sesion(),
    )
    evento = esperar_job(eventos, job_id)

    assert evento["estado"] == "error"
    assert "DB404" in evento["error"]
    assert "confirmados en TIA" in evento["error"]
    assert ts.portal.proyecto.plc.importaciones == []


def test_aplicar_offline_verifica_el_resultado(
    entorno: Any,
    esperar_job: Callable[[list[tuple[str, dict[str, Any]]], str], dict[str, Any]],
) -> None:
    """Si TIA no trae la propiedad pedida, el trabajo falla."""
    servicio, _ts, _bloques, eventos = entorno

    job_id = servicio.lanzar(
        aplicar,
        plc="ZC_PLC_STD",
        cambios={"DB10": {"Title": "No coincide"}},
        sesion=Sesion(),
    )
    evento = esperar_job(eventos, job_id)

    assert evento["estado"] == "error"
    assert "No coincide" in evento["error"]
    assert "El titulo" in evento["error"]
    # La verificacion va despues del import confirmado: el mensaje propio
    # dice que las propiedades si llegaron, con otro valor (no que el
    # offline no se aplico, como deciria _error_offline).
    assert "Fallo al verificar" in evento["error"]
    assert "si se importaron y se confirmaron" in evento["error"]
    assert "no se deshacen" not in evento["error"]


def test_si_falla_la_importacion_lleva_la_nota_de_lo_ya_confirmado(
    entorno: Any,
    esperar_job: Callable[[list[tuple[str, dict[str, Any]]], str], dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """El fallo del import online-offline dice que el rename no se deshace.

    Sin la nota, el operario cree que el trabajo no cambio nada en TIA,
    cuando el rename de la transaccion online si quedo confirmado.
    """
    from zc_suite.nucleo.funciones.bloques import aplicar as modulo_aplicar

    servicio, _ts, _bloques, eventos = entorno

    def _falla(*_args: Any, **_kwargs: Any) -> None:
        raise RuntimeError("TIA no deja importar")

    monkeypatch.setattr(modulo_aplicar, "importar_bloques", _falla)

    job_id = servicio.lanzar(
        aplicar,
        plc="ZC_PLC_STD",
        cambios={"DB10": {"Name": "DB10_NUEVO", "Title": "El titulo"}},
        sesion=Sesion(),
    )
    evento = esperar_job(eventos, job_id)

    assert evento["estado"] == "error"
    assert "TIA no deja importar" in evento["error"]
    assert "El nombre y el numero ya estan confirmados en TIA" in evento["error"]


def test_aplicar_offline_solo_importa_la_ultima_edicion(
    entorno: Any,
    esperar_job: Callable[[list[tuple[str, dict[str, Any]]], str], dict[str, Any]],
    tmp_path: Path,
) -> None:
    """Dos ejecuciones seguidas: la segunda no importa lo que dejo la primera."""
    servicio, ts, _bloques, eventos = entorno

    for nombre in ("DB10", "OB1_MAIN"):
        job_id = servicio.lanzar(
            aplicar,
            plc="ZC_PLC_STD",
            cambios={nombre: {"Title": "El titulo"}},
            sesion=Sesion(),
        )
        evento = esperar_job(eventos, job_id)
        assert evento["estado"] == "ok"

    importaciones = ts.portal.proyecto.plc.importaciones
    assert len(importaciones) == 2
    assert importaciones[1]["import_root_directory"].endswith("edicion")
    # En la segunda solo se exporta e importa el bloque de la segunda.
    edicion = tmp_path / "editor_bloques" / "edicion"
    ficheros = sorted(fichero.name for fichero in edicion.rglob("*") if fichero.is_file())
    assert ficheros == ["OB1_MAIN.s7dcl", "OB1_MAIN.s7res"]
