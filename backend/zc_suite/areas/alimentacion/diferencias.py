"""zc_suite.areas.alimentacion.diferencias — los tipos y calculos de diff compartidos.

Los tipos de diff que usan los dominios del area (dispositivos, entidades y
procesos) y el calculo comun del N_MAX:

- ``DiffTabla``: el diff de una tabla de tags entre el Excel y el XML de TIA.
- ``DiffNMax``: el diff de los N_MAX entre el Excel y el XML de TIA.
- :func:`disp_calcular_diff_n_max`: lee el XML de los N_MAX, compara lo
  actual con lo deseado y devuelve el ``DiffNMax``.

Viven en la raiz del area porque los importan los tres dominios: ponerlos en
``dispositivos/`` hacia que ``entidades/`` y ``procesos/`` importaran de
``dispositivos/``, como si dependieran de ese subdominio.

Son funciones puras: no hablan con el portal de TIA y no escriben nada.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from zc_suite.simatic.ml import ParserConstantesUsuario

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class DiffTabla:
    """El diff entre lo deseado (Excel) y lo que hay (TIA) en una tabla.

    Attributes:
        tabla: nombre de la tabla de TIA (``"2000_Disp_ED"``).
        base: ``{numero: plc_tag}`` de TIA.
        deseado: ``{numero: plc_tag}`` del Excel.
        agregados: numeros que estan en el Excel y no en TIA.
        eliminados: numeros que estan en TIA y no en el Excel.
        renombrados: ``{numero: (plc_tag_de_TIA, plc_tag_del_Excel)}``.
        xml_ausente: ``True`` si el XML de TIA no existia.
    """

    tabla: str
    base: dict[str, str]
    deseado: dict[str, str]
    agregados: list[str]
    eliminados: list[str]
    renombrados: dict[str, tuple[str, str]]
    xml_ausente: bool = False

    @property
    def vacio(self) -> bool:
        """``True`` si no hay ningun cambio."""
        return not (self.agregados or self.eliminados or self.renombrados)

    @property
    def total_cambios(self) -> int:
        """Las entradas que se aplicarian en TIA (agregados + renombrados)."""
        return len(self.agregados) + len(self.renombrados)


@dataclass(frozen=True)
class DiffNMax:
    """El diff de los N_MAX entre lo deseado (Excel) y lo que hay (TIA).

    Attributes:
        tabla: nombre de la tabla (``"0_Config_Dispositivos"``).
        actual: los valores de TIA (``{}`` si falta el XML).
        deseado: los valores del Excel (nombres canonicos).
        todos: la lista de ``{name, actual, nuevo, status}``.
        resumen: ``{actualizar, sin_cambios, total}``.
        xml_ausente: ``True`` si el XML no existia (XOR con ``xml_corrupto``).
        xml_corrupto: ``True`` si el XML existe pero no se pudo leer.
    """

    tabla: str
    actual: dict[str, int]
    deseado: dict[str, int]
    todos: list[dict[str, Any]]
    resumen: dict[str, int]
    xml_ausente: bool = False
    xml_corrupto: bool = False


def _leer_n_max_del_xml(ruta_xml: Path) -> tuple[dict[str, int], str | None, bool]:
    """Lee un XML plano con los N_MAX.

    Returns:
        La tupla ``(valores, error, corrupto)``. ``corrupto`` distingue un
        XML que no se pudo parsear de uno que no existe: son fallos
        distintos y el operario tiene que saber cual es.
    """
    if not ruta_xml.is_file():
        return (
            {},
            f"El XML de los N_MAX no esta en la exportacion de TIA: {ruta_xml}",
            False,
        )
    try:
        valores = ParserConstantesUsuario.leer_constantes(ruta_xml)
        return dict(valores), None, False
    except Exception as exc:
        logger.error("[N_MAX] No se pudo parsear %s: %s", ruta_xml, exc)
        return {}, f"no se pudo parsear: {exc}", True


def disp_calcular_diff_n_max(
    tabla: str,
    n_max_deseado: dict[str, int],
    ruta_xml: Path,
) -> DiffNMax:
    """Calcula el diff de los N_MAX entre el Excel y el XML de TIA.

    Args:
        tabla: nombre de la tabla de los N_MAX.
        n_max_deseado: ``{nombre: valor}`` del Excel (nombres canonicos).
        ruta_xml: ruta al XML plano exportado de TIA.

    Returns:
        El ``DiffNMax`` con ``actual``, ``deseado``, ``todos`` y ``resumen``.
    """
    actual, error, corrupto = _leer_n_max_del_xml(ruta_xml)
    if error is not None:
        return DiffNMax(
            tabla=tabla,
            actual={},
            deseado=dict(n_max_deseado),
            todos=[],
            resumen={
                "actualizar": 0,
                "sin_cambios": len(n_max_deseado),
                "total": len(n_max_deseado),
            },
            xml_ausente=not corrupto,
            xml_corrupto=corrupto,
        )

    todos: list[dict[str, Any]] = []
    for nombre in n_max_deseado:
        valor_actual = actual.get(nombre)
        valor_deseado = int(n_max_deseado[nombre])
        if valor_actual is not None and int(valor_actual) == valor_deseado:
            estado = "sin_cambios"
        else:
            estado = "actualizar"
        todos.append(
            {
                "name": nombre,
                "actual": valor_actual,
                "nuevo": valor_deseado,
                "status": estado,
            }
        )

    return DiffNMax(
        tabla=tabla,
        actual=actual,
        deseado=dict(n_max_deseado),
        todos=todos,
        resumen={
            "actualizar": sum(1 for fila in todos if fila["status"] == "actualizar"),
            "sin_cambios": sum(1 for fila in todos if fila["status"] == "sin_cambios"),
            "total": len(todos),
        },
        xml_ausente=False,
    )
