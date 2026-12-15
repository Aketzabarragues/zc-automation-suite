"""zc_suite.simatic.sd._constantes — codificacion del par SimaticSD.

TIA V21 exporta el ``.s7dcl`` y el ``.s7res`` en UTF-8 con BOM y saltos CRLF.
Se leen y se escriben siempre asi, en cualquier sistema operativo, para que
el resultado no dependa de la maquina. Aqui viven las constantes, una sola
vez: las importan ``comentarios_array``, ``propiedades`` y ``cabecera``.
"""
from __future__ import annotations

#: Codificacion del par SimaticSD: UTF-8 con BOM. Al leer, ``utf-8-sig``
#: se come el BOM; al escribir, lo devuelve.
SD_ENCODING = "utf-8-sig"

#: Saltos de linea del par SimaticSD: CRLF fijos en cualquier sistema.
SD_NEWLINE = "\r\n"