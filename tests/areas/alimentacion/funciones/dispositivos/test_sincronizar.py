"""El FB que sincroniza los dispositivos contra TIA.

Las tres transacciones van en su orden, cada una se comprueba, y el resultado
dice cual se confirmo, cual se revirtio y cual no se ejecuto.
"""
from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pytest

from zc_suite.areas.alimentacion.funciones.dispositivos import (
    sincronizar as modulo_sync,
)
from zc_suite.areas.alimentacion.sincronizacion_comun import (
    ESTADO_CONFIRMADA,
    ESTADO_NO_EJECUTADA,
)
from zc_suite.nucleo.sesion import Sesion
from zc_suite.nucleo.tia.errores import CanceladoError


def _transaccion_por_nombre(resultado: dict[str, Any], nombre: str) -> dict[str, Any]:
    """La transaccion del resultado que tiene ese nombre."""
    for transaccion in resultado["transacciones"]:
        if transaccion["nombre"] == nombre:
            return transaccion
    raise AssertionError(f"No hay ninguna transaccion llamada '{nombre}'.")


def test_el_sync_aplica_los_n_max_los_renombres_y_los_dispositivos(
    entorno_sync: Any,
) -> None:
    """Lo que dice el Excel llega a TIA: los N_MAX, el renombrado y el alta."""
    evento = entorno_sync.sincronizar()

    assert evento["estado"] == "ok", evento.get("error")
    resultado = evento["resultado"]

    assert resultado["n_max"]["actualizados"] == 3
    assert resultado["n_max"]["renombres"] == 1
    assert resultado["dispositivos"]["pedidos"]["agregados"] == 1
    assert resultado["dispositivos"]["pedidos"]["eliminados"] == 1
    assert resultado["dispositivos"]["escritos"]["agregados"] == 1
    assert resultado["dispositivos"]["escritos"]["eliminados"] == 1
    assert resultado["dispositivos"]["parciales"] == []

    # El N_MAX del Excel (10) gana al de TIA (5).
    constantes = {
        constante.get_property("Name"): constante.get_property("Value")
        for tabla in entorno_sync.plc.get_plc_tag_tables()
        for constante in tabla.get_user_constants()
    }
    assert constantes["N_MAX_DISP_ED"] == "10"
    assert constantes["N_MAX_DISP_TQ"] == "90"
    assert constantes["N_MAX_DISP_PID"] == "120"
    # Un N_MAX que no existe en TIA no se toca: no se puede cambiar su valor.
    assert "N_MAX_DISP_SA" not in constantes
    # El renombrado: el numero 2 ahora se llama ED_002_NUEVO.
    assert constantes["ED_002_NUEVO"] == "2"
    assert "ED_002" not in constantes
    # El alta: ED_004 con el valor 4.
    assert constantes["ED_004"] == "4"
    # La baja: ED_099 ya no esta.
    assert "ED_099" not in constantes


def test_si_una_tabla_escribe_parcial_el_resultado_lo_dice(
    entorno_sync: Any,
    monkeypatch: pytest.MonkeyPatch,
    xml_tabla: Callable[[str, tuple[tuple[str, int], ...]], str],
) -> None:
    """Si el XML de una tabla no trae plantilla ``PlcUserConstant`` se escriben
    0 de N: el resultado dice lo que se escribio, senala la tabla parcial y el
    paso de edicion lo cuenta. El aviso no puede quedarse solo en el log."""
    tabla_ed = next(
        tabla
        for tabla in entorno_sync.plc.get_plc_tag_tables()
        if tabla.get_name() == "2000_Disp_ED"
    )
    # Un XML sin plantilla: el diff pide los 4 del Excel y la edicion escribe 0.
    monkeypatch.setattr(
        tabla_ed, "_xml", lambda nombre, _constantes: xml_tabla(nombre, ())
    )

    evento = entorno_sync.sincronizar()

    assert evento["estado"] == "ok", evento.get("error")
    dispositivos = evento["resultado"]["dispositivos"]
    assert dispositivos["pedidos"]["agregados"] == 4, "lo que pidio el diff"
    assert dispositivos["escritos"]["agregados"] == 0, "lo que se escribio de verdad"
    assert any("2000_Disp_ED" in parcial for parcial in dispositivos["parciales"])
    # El detalle del paso de edicion tambien senala la tabla parcial.
    # El ultimo progreso es el que lleva los detalles finales.
    editar = next(
        etapa
        for tipo, carga in reversed(entorno_sync.eventos)
        if tipo == "progress"
        for etapa in carga["stages"]
        if etapa["id"] == "editar"
    )
    assert "2000_Disp_ED" in (editar["detail"] or "")


def test_la_importacion_de_las_tablas_va_desde_la_raiz_sin_carpeta_destino(
    entorno_sync: Any,
) -> None:
    """El import va desde la raiz de ``modified/`` y sin carpeta destino."""
    entorno_sync.sincronizar()

    assert len(entorno_sync.plc.importaciones_tablas) == 1
    importacion = entorno_sync.plc.importaciones_tablas[0]
    assert importacion["directorio"].replace("\\", "/").endswith(
        "sincronizar/variables/modified"
    )
    assert importacion["carpeta_destino"] is None


def test_las_tres_transacciones_se_confirman(entorno_sync: Any) -> None:
    """Cuando todo va bien, las tres transacciones quedan confirmadas."""
    evento = entorno_sync.sincronizar()

    resultado = evento["resultado"]
    for transaccion in resultado["transacciones"]:
        assert transaccion["estado"] == ESTADO_CONFIRMADA, transaccion
    assert resultado["prevision"] is not None


def test_la_prevision_se_recalcula_y_se_guarda_en_la_sesion(entorno_sync: Any) -> None:
    """Al terminar, la prevision se vuelve a calcular y queda en la sesion."""
    sesion = Sesion()

    evento = entorno_sync.sincronizar(sesion=sesion)

    assert evento["estado"] == "ok", evento.get("error")
    guardada = sesion.datos_area("alimentacion")["prevision_dispositivos"]
    assert guardada["plc"] == "ZC_PLC_STD"
    assert guardada["resultado"]["summary"]["total"] > 0


def test_sin_cambios_no_se_abre_ninguna_transaccion(
    entorno_sync: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Si el Excel ya esta en TIA, ninguna transaccion se abre."""
    monkeypatch.setattr(
        entorno_sync.almacen,
        "dispositivos_de",
        lambda *args: [
            {"numero": 1, "plc_tag": "ED_001"},
            {"numero": 2, "plc_tag": "ED_002"},
            {"numero": 3, "plc_tag": "ED_003"},
            {"numero": 99, "plc_tag": "ED_099"},
        ],
    )
    monkeypatch.setattr(
        entorno_sync.almacen,
        "valores_n_max_de",
        lambda *args: {
            "N_MAX_DISP_ED": 5,
            "N_MAX_DISP_EA": 20,
            "N_MAX_DISP_M_VF": 70,
            "N_MAX_DISP_TQ": 80,
            "N_MAX_DISP_TOT": 110,
            "N_MAX_DISP_PID": 115,
        },
    )

    evento = entorno_sync.sincronizar()

    resultado = evento["resultado"]
    assert _transaccion_por_nombre(resultado, "N_MAX y renombres")["estado"] == ESTADO_NO_EJECUTADA
    assert _transaccion_por_nombre(resultado, "Dispositivos")["estado"] == ESTADO_NO_EJECUTADA
    assert entorno_sync.plc.importaciones_tablas == []


def test_el_fallo_de_una_transaccion_dice_lo_que_quedo_confirmado(
    entorno_sync: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Si la importacion falla, el error dice que se confirmo y que no."""

    def _falla(*_args: Any, **_kwargs: Any) -> None:
        raise RuntimeError("TIA no deja importar")

    monkeypatch.setattr(entorno_sync.plc, "import_plc_tags", _falla)

    evento = entorno_sync.sincronizar()

    assert evento["estado"] == "error"
    error = evento["error"]
    assert "N_MAX y renombres: confirmada" in error
    assert "Dispositivos: revertida" in error
    assert "Comentarios: no ejecutada" in error


def test_un_fallo_tras_el_n_max_confirmando_lleva_el_resumen(
    entorno_sync: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Un fallo **fuera** de transaccion tras el N_MAX tambien lleva el resumen.

    Sin el resumen, el error es el texto crudo del fallo y el operario no
    sabe que el N_MAX ya quedo confirmado en TIA.
    """
    import zc_suite.areas.alimentacion.funciones.dispositivos.sincronizar as mod

    def _falla(*_args: Any, **_kwargs: Any) -> None:
        raise RuntimeError("TIA no deja re-exportar")

    monkeypatch.setattr(mod, "_reexportar_etiquetas", _falla)

    evento = entorno_sync.sincronizar()

    assert evento["estado"] == "error"
    error = evento["error"]
    assert "TIA no deja re-exportar" in error
    assert "N_MAX y renombres: confirmada" in error
    assert "Dispositivos: no ejecutada" in error
    assert "Comentarios: no ejecutada" in error


def test_si_la_transaccion_no_se_abre_no_se_dice_que_se_revirtio(
    entorno_sync: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Si ``start_transaction`` falla, la transaccion no se ejecuto: no se revirtio.

    Decir "revertida" cuando la transaccion ni siquiera se abrio seria
    mentir: el mensaje dice que TIA no guardo nada cuando no se abrio nada.
    """

    def _falla(*_args: Any, **_kwargs: Any) -> None:
        raise RuntimeError("TIA no abre la transaccion")

    monkeypatch.setattr(entorno_sync.proyecto, "start_transaction", _falla)

    evento = entorno_sync.sincronizar()

    assert evento["estado"] == "error"
    error = evento["error"]
    assert "N_MAX y renombres: no ejecutada" in error
    assert "N_MAX y renombres: revertida" not in error


def test_la_tabla_de_n_max_ausente_avisa_que_no_se_puede_comparar(
    entorno_sync: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Sin la tabla de N_MAX en TIA se avisa, no se dice "no habia nada que aplicar".

    El operario tiene que saber que no se pudo comprobar nada: sin el aviso
    creeria que el sync no tenia nada que hacer.
    """
    tabla_nmax = entorno_sync.modelo.tabla_nmax
    for tabla in entorno_sync.plc.get_plc_tag_tables():
        if tabla._nombre == tabla_nmax:
            monkeypatch.setattr(tabla, "export", lambda *a, **k: None)
            break
    else:
        raise AssertionError(f"no hay tabla '{tabla_nmax}' en el PLC falso")

    evento = entorno_sync.sincronizar()

    assert evento["estado"] == "ok"
    avisos = [
        carga["mensaje"]
        for tipo, carga in entorno_sync.eventos
        if tipo == "log" and carga.get("nivel") == "warning"
    ]
    assert any(tabla_nmax in mensaje for mensaje in avisos), avisos
    assert any("no se puede comparar" in mensaje for mensaje in avisos), avisos


def test_la_cancelacion_no_se_confunde_con_un_error(
    entorno_sync: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Si el operario cancela, el trabajo termina como cancelado."""

    def _cancela(*_args: Any, **_kwargs: Any) -> None:
        raise CanceladoError("El trabajo fue cancelado.")

    monkeypatch.setattr(modulo_sync, "importar_tablas", _cancela)

    evento = entorno_sync.sincronizar()

    assert evento["estado"] == "cancelado"


def test_los_errores_de_compilacion_no_tumban_el_sync(
    entorno_sync: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """La compilacion se avisa, pero lo que ya esta aplicado se queda.

    Un bloque que sigue inconsistente tras compilar deja el aviso en el log;
    el resultado solo lleva el detalle.
    """
    for bloque in entorno_sync.plc.get_program_blocks():
        monkeypatch.setattr(bloque, "is_consistent", lambda: False)
        monkeypatch.setattr(bloque, "compile", lambda: True)

    evento = entorno_sync.sincronizar()

    assert evento["estado"] == "ok", evento.get("error")
    compilacion = evento["resultado"]["compilacion"]
    assert compilacion == "compile=WARN"


def test_el_aviso_trae_el_mensaje_de_tia(
    entorno_sync: Any,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """El aviso dice que bloque falla y por que, sin la ruta del bloque."""
    from tests.tia_ops.test_compilar import ResultadoFalso

    bloques = entorno_sync.plc.get_program_blocks()
    for bloque in bloques:
        nombre = bloque.get_name()
        monkeypatch.setattr(bloque, "is_consistent", lambda: False)
        monkeypatch.setattr(
            bloque, "compile", lambda nombre=nombre: ResultadoFalso(nombre, tiene_errores=True)
        )

    with caplog.at_level("WARNING"):
        evento = entorno_sync.sincronizar()

    assert evento["estado"] == "ok", evento.get("error")
    # Los errores de TIA se registran en error (la consola los pinta en rojo).
    aviso = "\n".join(
        record.getMessage() for record in caplog.records if record.levelname == "ERROR"
    )
    nombre = bloques[0].get_name()
    assert f"{nombre} (Interface > Data type Boo is unknown.)" in aviso
    assert "Revisa esos bloques en TIA Portal" in aviso


def test_compile_que_devuelve_true_y_deja_el_bloque_bien_no_es_un_error(
    entorno_sync: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Caso real de TIA V21: compile() devuelve un valor verdadero y el bloque
    queda consistente. main lo avisaba como "10 bloques con errores"."""
    for bloque in entorno_sync.plc.get_program_blocks():
        estado = {"consistente": False}

        def compilar(estado: dict[str, bool] = estado) -> bool:
            estado["consistente"] = True
            return True

        monkeypatch.setattr(bloque, "is_consistent", lambda estado=estado: estado["consistente"])
        monkeypatch.setattr(bloque, "compile", compilar)

    evento = entorno_sync.sincronizar()

    assert evento["estado"] == "ok", evento.get("error")
    compilacion = evento["resultado"]["compilacion"]
    assert compilacion.startswith("compile=OK")


def test_los_comentarios_no_se_ejecutan_en_tia_v18(entorno_sync_v18: Any) -> None:
    """La transaccion de comentarios necesita TIA V21: antes no se ejecuta."""
    evento = entorno_sync_v18.sincronizar()

    assert evento["estado"] == "ok", evento.get("error")
    resultado = evento["resultado"]
    comentarios = _transaccion_por_nombre(resultado, "Comentarios")
    assert comentarios["estado"] == ESTADO_NO_EJECUTADA
    assert "V21" in comentarios["detalle"]
    assert entorno_sync_v18.plc.importaciones_bloques == []


def test_el_dict_completo_fija_los_nombres_y_valores_de_cada_transaccion(
    entorno_sync: Any,
) -> None:
    """El resultado fija el texto exacto de cada transaccion y su contador.

    Los nombres publicos que el faceplate y el resultado de error comparten
    vienen de ``_transacciones_iniciales``: si cambian, cambia el contrato
    de la vista y del mensaje de fallo.
    """
    evento = entorno_sync.sincronizar()

    assert evento["estado"] == "ok", evento.get("error")
    resultado = evento["resultado"]
    transacciones = {t["nombre"]: t for t in resultado["transacciones"]}
    assert list(transacciones) == ["N_MAX y renombres", "Dispositivos", "Comentarios"]
    assert transacciones["N_MAX y renombres"]["estado"] == ESTADO_CONFIRMADA
    assert transacciones["N_MAX y renombres"]["detalle"] == "3 N_MAX y 1 renombres"
    assert transacciones["Dispositivos"]["estado"] == ESTADO_CONFIRMADA
    assert transacciones["Dispositivos"]["detalle"] == "1 tablas"
    assert transacciones["Comentarios"]["estado"] == ESTADO_CONFIRMADA
    assert transacciones["Comentarios"]["detalle"] == "1 DBs con comentarios"
    # Las claves de primer nivel del resultado, sin mas ni menos.
    assert set(resultado) == {
        "plc",
        "operaciones",
        "n_max",
        "dispositivos",
        "transacciones",
        "compilacion",
        "prevision",
    }
    assert resultado["operaciones"] == 6
    assert resultado["n_max"] == {"actualizados": 3, "renombres": 1}
    assert resultado["dispositivos"] == {
        "tablas": 1,
        "pedidos": {"agregados": 1, "eliminados": 1},
        "escritos": {"agregados": 1, "eliminados": 1},
        "parciales": [],
    }
    # La prevision se recalculo tras aplicar: todo queda sin cambios.
    assert resultado["prevision"]["summary"] == {
        "agregados": 0,
        "eliminados": 0,
        "renombrados": 0,
        "sin_cambios": 4,
        "total": 4,
    }


def test_la_compilacion_con_errores_no_tumba_y_fija_su_dict(
    entorno_sync: Any,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Un DB que sigue inconsistente deja ``compile=WARN``: el sync termina
    en ok, la tx de comentarios se ejecuta igual y el aviso lista el bloque
    con el mensaje de TIA recortado (sin la ruta del bloque)."""
    from tests.tia_ops.test_compilar import ResultadoFalso

    for bloque in entorno_sync.plc.get_program_blocks():
        nombre = bloque.get_name()
        monkeypatch.setattr(bloque, "is_consistent", lambda: False)
        monkeypatch.setattr(
            bloque, "compile", lambda nombre=nombre: ResultadoFalso(nombre, tiene_errores=True)
        )

    with caplog.at_level("WARNING"):
        evento = entorno_sync.sincronizar()

    assert evento["estado"] == "ok", evento.get("error")
    compilacion = evento["resultado"]["compilacion"]
    assert compilacion == "compile=WARN"
    aviso = "\n".join(
        record.getMessage() for record in caplog.records if record.levelname == "ERROR"
    )
    # Es un fallo, no un aviso: el error lleva el cuerpo exacto.
    errores_compilacion = [
        record.getMessage()
        for record in caplog.records
        if record.levelname == "ERROR"
        and record.getMessage().startswith("Compilacion con errores")
    ]
    assert len(errores_compilacion) == 1, errores_compilacion
    aviso = errores_compilacion[0]
    assert aviso.startswith(
        "Compilacion con errores (los cambios ya estan aplicados): "
        "TIA reporta errores de compilacion: "
    )
    assert "1 bloque(s) con errores: " in aviso
    nombre = entorno_sync.plc.get_program_blocks()[0].get_name()
    assert f"{nombre} (Interface > Data type Boo is unknown.)" in aviso
    assert aviso.endswith(
        " Revisa esos bloques en TIA Portal: pueden haber quedado con "
        "un tamano inconsistente tras el cambio de N_MAX."
    )
    # La tx de comentarios no se salta por el fallo de compilacion.
    comentarios = _transaccion_por_nombre(evento["resultado"], "Comentarios")
    assert comentarios["estado"] == ESTADO_CONFIRMADA
    assert entorno_sync.plc.importaciones_bloques


def test_si_la_compilacion_lanza_los_cambios_se_quedan(
    entorno_sync: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """``compilar_bloques`` lanza (el PLC no existe en TIA): el sync termina
    en ok con ``compile=WARN`` y el error de compilacion lleva la excepcion."""
    import zc_suite.areas.alimentacion.funciones.dispositivos.sincronizar as mod

    def _compilar_falla(*_args: Any, **_kwargs: Any) -> None:
        raise RuntimeError("TIA no deja compilar")

    monkeypatch.setattr(mod, "compilar_bloques", _compilar_falla)

    evento = entorno_sync.sincronizar()

    assert evento["estado"] == "ok", evento.get("error")
    compilacion = evento["resultado"]["compilacion"]
    assert compilacion == "compile=WARN"
    # El sync se quedo: las transacciones anteriores siguen confirmadas.
    for transaccion in evento["resultado"]["transacciones"]:
        assert transaccion["estado"] == ESTADO_CONFIRMADA, transaccion


def test_si_falla_la_importacion_de_comentarios_se_revierte(
    entorno_sync: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Si TIA no deja importar los bloques, la tx de comentarios se revierte,
    las anteriores se quedan confirmadas y el mensaje de error lo dice."""

    def _falla(*_args: Any, **_kwargs: Any) -> None:
        raise RuntimeError("TIA no deja importar")

    monkeypatch.setattr(modulo_sync, "importar_bloques", _falla)

    evento = entorno_sync.sincronizar()

    assert evento["estado"] == "error"
    error = evento["error"]
    assert "TIA no deja importar" in error
    assert "N_MAX y renombres: confirmada" in error
    assert "Dispositivos: confirmada" in error
    assert "Comentarios: revertida" in error
    # El mensaje termina con el resumen de transacciones, en su orden.
    assert error.endswith(
        "Transacciones: N_MAX y renombres: confirmada; "
        "Dispositivos: confirmada; "
        "Comentarios: revertida."
    )
    # Un trabajo en error no devuelve resultado.
    assert evento["resultado"] is None


def test_en_v18_el_dict_fija_el_estado_de_cada_transaccion(
    entorno_sync_v18: Any,
) -> None:
    """En V18 el dict completo fija: N_MAX y Dispositivos confirmadas,
    Comentarios no ejecutada por falta de SimaticSD, y el paso de compilacion
    (el DB del fixture esta consistente: no se recompila)."""
    evento = entorno_sync_v18.sincronizar()

    assert evento["estado"] == "ok", evento.get("error")
    resultado = evento["resultado"]
    transacciones = {t["nombre"]: t for t in resultado["transacciones"]}
    assert transacciones["N_MAX y renombres"]["estado"] == ESTADO_CONFIRMADA
    assert transacciones["N_MAX y renombres"]["detalle"] == "3 N_MAX y 1 renombres"
    assert transacciones["Dispositivos"]["estado"] == ESTADO_CONFIRMADA
    assert transacciones["Dispositivos"]["detalle"] == "1 tablas"
    assert transacciones["Comentarios"]["estado"] == ESTADO_NO_EJECUTADA
    assert transacciones["Comentarios"]["detalle"] == (
        "los comentarios por instancia necesitan TIA Portal V21 o superior"
    )
    assert resultado["compilacion"] == "compile=OK (0 compilados, 1 sin cambios)"
    # Sin SimaticSD no se exporta ni importa ningun bloque.
    assert entorno_sync_v18.plc.importaciones_bloques == []
    assert resultado["prevision"] is not None


def test_el_proyecto_no_se_guarda(entorno_sync: Any) -> None:
    """El sync no guarda el proyecto: el doble de TIA no tiene ese metodo.

    Si el FB lo llamara, el trabajo reventaria con un ``AttributeError``.
    """
    evento = entorno_sync.sincronizar()

    assert evento["estado"] == "ok", evento.get("error")


def test_las_transacciones_se_abren_y_se_cierran(entorno_sync: Any) -> None:
    """Cada transaccion abierta se cierra con commit."""
    entorno_sync.sincronizar()

    transacciones = entorno_sync.proyecto.transacciones
    inicios = [t for t in transacciones if "inicio" in t]
    cierres = [t for t in transacciones if "rollback" in t]
    assert len(inicios) == len(cierres)
    assert cierres
    assert all(t["rollback"] is False for t in cierres)
