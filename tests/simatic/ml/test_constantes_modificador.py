"""Robustez del modificador: XML ilegible tipado y escritura de guardar.

Un export de TIA truncado durante el sync llegaba al modificador como
``ET.ParseError`` crudo: el trabajo lo clasificaba como ERROR con traceback,
cuando es un fallo esperado (warning sin traceback), como ya lo tratan los
paths de diff. Y ``guardar`` escribia con namespaces inventados y sin
atomicidad: un proceso muerto a mitad dejaba un XML truncado en ``modified/``.
"""
from __future__ import annotations

from pathlib import Path

import pytest

import zc_suite.simatic.ml.constantes_modificador as modulo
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


# ── guardar: namespaces y atomicidad ────────────────────────────────────────

#: Un XML de tabla con namespace declarado (hoy TIA exporta plano; el
#: formato lo admite y la lectura es namespace-agnostica).
XML_CON_NAMESPACE = (
    '<?xml version="1.0" encoding="utf-8"?>\n'
    '<Document xmlns="http://siemens.example.test">\n'
    '  <SW.Tags.PlcTagTable ID="0">\n'
    "    <ObjectList>\n"
    '      <SW.Tags.PlcUserConstant ID="1">\n'
    "        <AttributeList><Name>ENT_001</Name><Value>1</Value></AttributeList>\n"
    "      </SW.Tags.PlcUserConstant>\n"
    "    </ObjectList>\n"
    "  </SW.Tags.PlcTagTable>\n"
    "</Document>\n"
)


def test_guardar_preserva_el_namespace_original(tmp_path: Path) -> None:
    """El namespace del root no se reescribe con el prefijo inventado ``ns0:``.

    La lectura es namespace-agnostica; la escritura no registraba el
    namespace del root y ElementTree escribia todos los tags con
    ``ns0:``. No se deja el temporal detras.
    """
    ruta = tmp_path / "tabla.xml"
    ruta.write_text(XML_CON_NAMESPACE, encoding="utf-8")
    destino = tmp_path / "modified" / "tabla.xml"

    ModificadorConstantesUsuario(ruta).guardar(destino)

    salida = destino.read_text(encoding="utf-8")
    assert "ns0:" not in salida
    assert 'xmlns="http://siemens.example.test"' in salida
    assert list(destino.parent.glob("*.tmp")) == []


def test_guardar_si_falla_el_replace_conserva_el_anterior(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """La escritura es atomica: el destino solo cambia al confirmarse el temporal.

    Un fallo al hacer ``os.replace`` no puede dejar el fichero anterior a
    medias: el contenido viejo sigue intacto.
    """
    ruta = tmp_path / "tabla.xml"
    ruta.write_text(XML_CON_NAMESPACE, encoding="utf-8")
    destino = tmp_path / "modified" / "tabla.xml"
    destino.parent.mkdir(parents=True)
    anterior = "<fichero anterior />\n"
    destino.write_text(anterior, encoding="utf-8")

    def replace_fallando(*args: object, **kwargs: object) -> None:
        raise OSError("disco lleno")

    monkeypatch.setattr(modulo.os, "replace", replace_fallando)

    with pytest.raises(OSError, match="disco lleno"):
        ModificadorConstantesUsuario(ruta).guardar(destino)

    assert destino.read_text(encoding="utf-8") == anterior