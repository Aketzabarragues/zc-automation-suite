"""Helpers para trabajar con archivos SimaticSD.

Funciones puras (sin estado) para:

- generar IDs MLC unicos (``generador_mlc``)
- actualizar comentarios de arrays en DBs (``actualizador_comentarios_array``)

Este paquete es **offline**: no importa ``siemens_tia_scripting``.
"""
from __future__ import annotations

from zc_suite.simatic.sd._constantes import SD_ENCODING
from zc_suite.simatic.sd.comentarios_array import (
    ResultadoArray,
    comentarios_actuales,
    confirmar_comentarios_array,
    indices_de_array,
)
from zc_suite.simatic.sd.mlc import (
    ids_mlc_existentes,
    mapa_mlc,
    siguiente_id_mlc,
)
from zc_suite.simatic.sd.propiedades import (
    PROPIEDADES_OFFLINE,
    editar_propiedades,
    leer_propiedades,
)

__all__ = [
    "PROPIEDADES_OFFLINE",
    "SD_ENCODING",
    "ResultadoArray",
    "comentarios_actuales",
    "confirmar_comentarios_array",
    "editar_propiedades",
    "ids_mlc_existentes",
    "indices_de_array",
    "leer_propiedades",
    "mapa_mlc",
    "siguiente_id_mlc",
]
