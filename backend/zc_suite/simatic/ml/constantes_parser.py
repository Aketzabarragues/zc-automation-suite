"""Parser SimaticML para extraer ``PlcUserConstant`` de un .xml exportado.

Recorre el arbol XML buscando los nodos ``SW.Tags.PlcUserConstant``
mediante la sintaxis de comodin ``{*}`` de Python 3.8+, que evita
hardcodear el namespace de Siemens.

Restriccion arquitectonica: este parser es OFFLINE; no importa
``siemens_tia_scripting``. La unica libreria usada es
``xml.etree.ElementTree`` (stdlib).
"""
from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

from zc_suite.errores import OperacionError
from zc_suite.simatic.ml.rutas_xml import (
    NAME_TAG,
    USER_CONSTANT_TAG,
    VALUE_TAG,
)


class ParserConstantesUsuario:
    """Lee un .xml SimaticML y devuelve ``{nombre_constante: valor_int}``.

    Usa el nombre como clave (no el valor) para evitar colisiones:
    si dos PlcUserConstant tienen el mismo valor entero (p.ej. dos
    dimension con value=25), la version basada en ``{valor: nombre}``
    perderia una entrada al iterar el dict. Aqui el nombre es el
    identificador estable y unico dentro de la tabla.

    Ignora entradas cuyo valor no sea casteable a ``int`` (constantes
    Real, String, Bool, etc.).
    """

    @staticmethod
    def leer_constantes(ruta_xml: str | Path) -> dict[str, int]:
        """Lee un .xml SimaticML y devuelve ``{nombre: valor_int}``.

        Args:
            ruta_xml: ruta al archivo .xml exportado por TIA
                Portal (formato SimaticML) sobre una PlcTagTable.

        Returns:
            ``dict[str, int]`` con pares ``{nombre: valor}``. El valor
            es SIEMPRE un entero (las constantes no enteras se
            descartan).

        Raises:
            OperacionError: si el archivo no existe o el XML no es valido
                (fallo esperado: warning sin traceback).
        """
        ruta = Path(ruta_xml)
        if not ruta.is_file():
            raise OperacionError(f"No se encontro el archivo XML: '{ruta}'")
        # Un export truncado o ilegible es fallo esperado (warning sin
        # traceback), no un error interno con traceback crudo.
        try:
            tree = ET.parse(str(ruta))
        except (OSError, ET.ParseError) as exc:
            raise OperacionError(f"XML ilegible '{ruta.name}': {exc}") from exc
        raiz = tree.getroot()
        return ParserConstantesUsuario._extraer_constantes(raiz)

    @classmethod
    def _extraer_constantes(cls, raiz: ET.Element) -> dict[str, int]:
        """Itera todos los nodos ``PlcUserConstant`` del arbol (recursivo).

        Retorna ``{nombre: valor_int}``. Si dos PlcUserConstant tienen
        el mismo nombre (no deberia pasar en TIA, pero por si acaso),
        gana la ultima ocurrencia.
        """
        resultado: dict[str, int] = {}
        # ``ET.iter`` NO soporta el wildcard ``{*}`` (limitacion Python 3.x).
        # Usamos ``findall(".//{*}...")`` que si acepta la sintaxis wildcard.
        for constant in raiz.findall(f".//{USER_CONSTANT_TAG}"):
            # ``.//`` (recursivo) porque ``<Name>`` y ``<Value>``
            # estan dentro de ``<AttributeList>``, NO como hijos directos
            # de ``<PlcUserConstant>``.
            name_el = constant.find(f".//{NAME_TAG}")
            value_el = constant.find(f".//{VALUE_TAG}")
            if name_el is None or value_el is None:
                continue
            name_text = (name_el.text or "").strip()
            value_text = (value_el.text or "").strip()
            if not name_text or not value_text:
                continue
            try:
                int_value = int(value_text)
            except ValueError:
                # Constantes Real / String / Bool: se descartan.
                continue
            resultado[name_text] = int_value
        return resultado
