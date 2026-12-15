"""Un XML ausente o ilegible sale tipado como OperacionError.

El parser se usa desde los paths de diff y de sync: un export truncado no
puede escapar como ``ET.ParseError`` crudo (ERROR con traceback), sino como
fallo esperado (warning sin traceback).
"""
from __future__ import annotations

from pathlib import Path

import pytest

from zc_suite.errores import OperacionError
from zc_suite.simatic.ml import ParserConstantesUsuario


def test_un_xml_ausente_falla_tipado(tmp_path: Path) -> None:
    with pytest.raises(OperacionError, match="No se encontro"):
        ParserConstantesUsuario.leer_constantes(tmp_path / "no-existe.xml")


def test_un_xml_truncado_falla_tipado(tmp_path: Path) -> None:
    ruta = tmp_path / "0_Config.xml"
    ruta.write_text("<Document><ObjectList>", encoding="utf-8")

    with pytest.raises(OperacionError, match="XML ilegible"):
        ParserConstantesUsuario.leer_constantes(ruta)


def test_una_tabla_valida_se_lee(tmp_path: Path) -> None:
    ruta = tmp_path / "0_Config.xml"
    ruta.write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n'
        "<Document>\n"
        '  <SW.Tags.PlcTagTable ID="0">\n'
        "    <ObjectList>\n"
        '      <SW.Tags.PlcUserConstant ID="1">\n'
        "        <AttributeList>"
        "<Name>N_MAX_DISP_ED</Name><DataTypeName>Int</DataTypeName><Value>25</Value>"
        "</AttributeList>\n"
        "      </SW.Tags.PlcUserConstant>\n"
        "    </ObjectList>\n"
        "  </SW.Tags.PlcTagTable>\n"
        "</Document>\n",
        encoding="utf-8",
    )

    assert ParserConstantesUsuario.leer_constantes(ruta) == {"N_MAX_DISP_ED": 25}