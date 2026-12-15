"""zc_suite.simatic.ml._constantes — recorrido comun de las constantes de usuario.

El parseo de ``<SW.Tags.PlcUserConstant>`` (buscar ``<Name>`` y ``<Value>``,
normalizarlos y descartar las que no son enteras) lo comparten el parser y el
modificador de SimaticML. Aqui vive una sola vez.
"""
from __future__ import annotations

import xml.etree.ElementTree as ET
from collections.abc import Iterator

from zc_suite.simatic.ml.rutas_xml import (
    NAME_TAG,
    USER_CONSTANT_TAG,
    VALUE_TAG,
)


def constantes_leidas(raiz: ET.Element) -> Iterator[tuple[ET.Element, str, str]]:
    """Las constantes de usuario del arbol, con su nombre y su valor.

    Para cada ``<SW.Tags.PlcUserConstant>`` devuelve
    ``(elemento, nombre, valor)``, con nombre y valor ya normalizados
    (``strip``). Descarta las que no tienen ``<Name>`` o ``<Value>``, las que
    quedan vacias y las que no son casteables a ``int`` (constantes Real,
    String, Bool...).
    """
    for const in raiz.findall(f".//{USER_CONSTANT_TAG}"):
        name_el = const.find(f".//{NAME_TAG}")
        value_el = const.find(f".//{VALUE_TAG}")
        if name_el is None or value_el is None:
            continue
        nombre = (name_el.text or "").strip()
        valor = (value_el.text or "").strip()
        if not nombre or not valor:
            continue
        try:
            int(valor)
        except ValueError:
            continue
        yield const, nombre, valor