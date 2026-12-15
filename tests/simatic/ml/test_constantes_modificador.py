"""Un XML ausente o ilegible sale tipado como OperacionError.

Un export de TIA truncado durante el sync llegaba al modificador como
``ET.ParseError`` crudo: el trabajo lo clasificaba como ERROR con traceback,
cuando es un fallo esperado (warning sin traceback), como ya lo tratan los
paths de diff.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from zc_suite.errores import OperacionError
from zc_suite.simatic.ml import ModificadorConstantesUsuario


def test_un_xml_ausente_falla_tipado(tmp_path: Path) -> None:
    with pytest.raises(OperacionError, match="No se encontro"):
        ModificadorConstantesUsuario(tmp_path / "no-existe.xml")


def test_un_xml_truncado_falla_tipado(tmp_path: Path) -> None:
    ruta = tmp_path / "2000_Disp_ED.xml"
    ruta.write_text('<Document><SW.Tags.PlcTagTable>', encoding="utf-8")

    with pytest.raises(OperacionError, match="XML ilegible"):
        ModificadorConstantesUsuario(ruta)


def test_un_xml_ilegible_conserva_el_causante(tmp_path: Path) -> None:
    ruta = tmp_path / "2000_Disp_ED.xml"
    ruta.write_bytes(b"\x00\x01\x02 no es xml")

    with pytest.raises(OperacionError) as excinfo:
        ModificadorConstantesUsuario(ruta)

    assert isinstance(excinfo.value.__cause__, Exception)