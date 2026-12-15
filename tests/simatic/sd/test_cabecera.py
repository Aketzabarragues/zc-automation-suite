"""Tests del parser de cabeceras SimaticSD."""

from __future__ import annotations

from pathlib import Path

from zc_suite.simatic.sd import cabecera

CABECERA_SD = """DATA_BLOCK "DB10"
{ S7_BlockTitle := "MLC_t1"
  S7_BlockComment := "MLC_c1"
  S7_BlockVersion := "1.0" }
"""

RES_S7 = """MultiLingualTexts:
  - id: MLC_t1
    es-ES: "El titulo"
    en-US: "The title"
  - id: MLC_c1
    es-ES: "El comentario"
"""


def test_la_version_principal_se_saca_del_texto() -> None:
    assert cabecera.version_principal("V21.0") == 21
    assert cabecera.version_principal("V18.0") == 18
    assert cabecera.version_principal("") == 0


def test_simaticsd_solo_desde_v21() -> None:
    assert cabecera.soporta_simaticsd("V21.0") is True
    assert cabecera.soporta_simaticsd("V18.0") is False
    assert cabecera.soporta_simaticsd("") is False


def test_la_cabecera_se_lee_del_s7dcl(tmp_path: Path) -> None:
    ruta = tmp_path / "DB10.s7dcl"
    ruta.write_text(CABECERA_SD, encoding="utf-8")

    resultado = cabecera.leer_cabecera(ruta)

    assert resultado["S7_BlockTitle"] == "MLC_t1"
    assert resultado["S7_BlockComment"] == "MLC_c1"


def test_la_cabecera_de_un_fichero_que_no_existe_vacia() -> None:
    assert cabecera.leer_cabecera(Path("no-existe.s7dcl")) == {}


def test_los_textos_mlc_se_leen_del_s7res(tmp_path: Path) -> None:
    ruta = tmp_path / "DB10.s7res"
    ruta.write_text(RES_S7, encoding="utf-8")

    resultado = cabecera.textos_mlc(ruta)

    assert resultado["MLC_t1"] == "El titulo"
    assert resultado["MLC_c1"] == "El comentario"


def test_el_titulo_y_el_comentario_resuelven_el_mlc(tmp_path: Path) -> None:
    (tmp_path / "DB10.s7dcl").write_text(CABECERA_SD, encoding="utf-8")
    (tmp_path / "DB10.s7res").write_text(RES_S7, encoding="utf-8")

    resultado = cabecera.titulo_y_comentario(tmp_path, "DB10")

    assert resultado == {"title": "El titulo", "comment": "El comentario"}


def test_un_mlc_sin_texto_se_devuelve_tal_cual(tmp_path: Path) -> None:
    (tmp_path / "DB10.s7dcl").write_text(CABECERA_SD, encoding="utf-8")

    resultado = cabecera.titulo_y_comentario(tmp_path, "DB10")

    assert resultado["title"] == "MLC_t1"
    assert resultado["comment"] == "MLC_c1"


def test_un_bloque_sin_cabecera_no_tiene_titulo_ni_comentario(tmp_path: Path) -> None:
    (tmp_path / "DB10.s7dcl").write_text("DATA_BLOCK \"DB10\"\n", encoding="utf-8")

    resultado = cabecera.titulo_y_comentario(tmp_path, "DB10")

    assert resultado == {"title": "", "comment": ""}


# ── Robustez de lectura ───────────────────────────────────────────


def test_un_s7dcl_no_utf8_da_cabecera_vacia(tmp_path: Path) -> None:
    """Un .s7dcl con bytes no UTF-8 (latin-1) no tumba el trabajo: {}.

    ``read_text`` lanza ``UnicodeDecodeError`` (no ``OSError``) y el
    docstring promete ``{}`` si no se puede leer.
    """
    ruta = tmp_path / "DB10.s7dcl"
    ruta.write_bytes('DATA_BLOCK "DB10"\n{ S7_BlockTitle := "Título" }\n'.encode("latin-1"))

    assert cabecera.leer_cabecera(ruta) == {}


def test_un_s7res_no_utf8_da_mapping_vacio(tmp_path: Path) -> None:
    """Un .s7res con bytes no UTF-8 degrada a ``{}``, como promete el modulo."""
    ruta = tmp_path / "DB10.s7res"
    ruta.write_bytes("MultiLingualTexts:\n  - id: MLC_t1\n    es-ES:acción\n".encode("latin-1"))

    assert cabecera.textos_mlc(ruta) == {}


def test_una_llave_de_cierre_delante_de_la_cabecera_no_desalinea_la_busqueda(
    tmp_path: Path,
) -> None:
    """``inicio`` se calcula y se usa sobre el mismo texto.

    La ventana de busqueda era un re-join de ``splitlines()`` que
    elimina cada ``\r``: con CRLF, el indice de la llave de apertura
    desalineaba y un ``}`` en una linea anterior hacia que ``fin``
    apuntara antes de la llave real (la cabecera salia vacia en un
    fichero valido).
    """
    ruta = tmp_path / "DB10.s7dcl"
    ruta.write_bytes(
        b"L1\r\n"
        b"L2\r\n"
        b"L3 }\r\n"
        b"{\r\n"
        b'    S7_BlockTitle := "MLC_t1"\r\n'
        b"}\r\n"
        b'DATA_BLOCK "DB10"\r\n'
    )

    assert cabecera.leer_cabecera(ruta) == {"S7_BlockTitle": "MLC_t1"}
