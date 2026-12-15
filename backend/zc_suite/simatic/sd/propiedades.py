"""zc_suite.simatic.sd.propiedades — propiedades de cabecera de bloques SimaticSD.

Offline: lee y escribe en disco el par ``.s7dcl``/``.s7res`` que TIA exporta
para un bloque, sin hablar con el portal. La edicion es textual: solo se
toca la linea de cabecera y la entrada MLC correspondiente; el resto de los
ficheros se conserva byte a byte, sin reserializar.

Propiedad -> atributo de la cabecera (primer bloque ``{ ... }`` del
``.s7dcl``):

    Title   -> ``S7_BlockTitle``   (identificador MLC)
    Comment -> ``S7_BlockComment`` (identificador MLC)
    Author  -> ``S7_Author``       (literal)
    Version -> ``S7_Version``      (literal)

``Title`` y ``Comment`` se resuelven en el ``.s7res`` (``MultiLingualTexts``):
si la cabecera apunta a un ``MLC_`` que ya existe, solo se reescribe el texto
de esa entrada; si no (valor vacio, literal o MLC sin entrada) se genera un
MLC nuevo con ``siguiente_id_mlc`` y se anade su entrada al ``.s7res``.

Un valor vacio se escribe tal cual: la entrada MLC queda con texto vacio
(creando un MLC nuevo si el bloque no traia el atributo); la entrada
existente no se borra, porque otros bloques podrian referenciarla.

Si el bloque no trae el atributo, se anade a la cabecera en el sitio que le
toca en el orden que exporta TIA, y los puntos y coma se vuelven a poner
(todos menos el ultimo atributo).
"""
from __future__ import annotations

import logging
import os
import re
from pathlib import Path

from zc_suite.errores import OperacionError
from zc_suite.simatic.sd.mlc import (
    ids_mlc_existentes,
    mapa_mlc,
    siguiente_id_mlc,
)

logger = logging.getLogger(__name__)

PROPIEDADES_OFFLINE: tuple[str, ...] = ("Title", "Comment", "Author", "Version")

# TIA exporta el par en UTF-8 con BOM y saltos CRLF; se escribe siempre asi,
# en cualquier sistema operativo.
CODIGO = "utf-8-sig"
SALTO = "\r\n"

#: Caracteres que no pueden ir dentro de un valor de cabecera: partiran la
#: linea del ``.s7dcl`` o estropearan el YAML del ``.s7res``.
_CONTROLES = ("\r", "\n", "\x00", "\x0b", "\x0c")

# Propiedad -> atributo de la cabecera.
_CLAVES_CABECERA: dict[str, str] = {
    "Title": "S7_BlockTitle",
    "Comment": "S7_BlockComment",
    "Author": "S7_Author",
    "Version": "S7_Version",
}

#: Las que viajan como identificador MLC resuelto en el ``.s7res``.
_MLC = frozenset({"Title", "Comment"})

# Atributos de cabecera en el orden que exporta TIA (alfabetico). Para los
# que el bloque no traiga, la insercion conserva este orden.
_ORDEN_CABECERA: tuple[str, ...] = (
    "S7_Author",
    "S7_BlockComment",
    "S7_BlockNumber",
    "S7_BlockTitle",
    "S7_EditorMode",
    "S7_Family",
    "S7_IECCheck",
    "S7_Optimized",
    "S7_PreferredLanguage",
    "S7_StandardRetain",
    "S7_Version",
)

# Linea de cabecera: indentacion, clave, valor entre comillas (escapados
# incluidos) y el punto y coma que TIA omite en el ultimo atributo.
_LINEA_CABECERA = re.compile(
    r'^(?P<esp>\s*)(?P<clave>\w+)\s*:=\s*"(?P<valor>(?:[^"\\]|\\.)*)"\s*(?P<punto>;?)\s*$'
)


def _escapar_valor(texto: str) -> str:
    """El valor para la cabecera ``.s7dcl``: se escapan ``\\`` y ``"``."""
    return texto.replace("\\", "\\\\").replace('"', '\\"')


def _escapar_yaml(texto: str) -> str:
    """El valor para la entrada ``es-ES`` del ``.s7res``.

    Usa el mismo criterio que ``yaml.dump`` (el que escribe este repo en
    ``comentarios_array``): plano si es seguro, comillas si no. Cadena vacia:
    ``""`` explicito.
    """
    if not texto:
        return '""'
    import yaml

    # width grande: el texto debe salir en una sola linea (el ancho por
    # defecto de 80 partidas los comentarios largos y rompe la entrada).
    linea = yaml.dump({"es-ES": texto}, allow_unicode=True, sort_keys=False, width=10**6)
    return linea[len("es-ES:") :].strip()


def _localizar(carpeta: Path, nombre: str) -> Path:
    """El ``.s7dcl`` del bloque, buscando la estructura de carpetas de TIA.

    TIA conserva la jerarquia de carpetas del proyecto al exportar, asi que
    el fichero no esta necesariamente en la raiz de la carpeta.
    """
    for candidato in sorted(carpeta.rglob(f"{nombre}.s7dcl")):
        if candidato.is_file():
            return candidato
    raise OperacionError(f"no se encontro {nombre}.s7dcl bajo {carpeta}")


def _par_de_bloque(carpeta: str | Path, nombre: str) -> tuple[Path, Path]:
    """El par ``.s7dcl``/``.s7res`` del bloque.

    Raises:
        OperacionError: si la carpeta no existe, si el bloque no esta en ella
            o si falta el ``.s7res`` junto al ``.s7dcl``.
    """
    raiz = Path(carpeta)
    if not raiz.is_dir():
        raise OperacionError(f"la carpeta {raiz} no existe")
    ruta_dcl = _localizar(raiz, nombre)
    ruta_res = ruta_dcl.with_name(f"{nombre}.s7res")
    if not ruta_res.is_file():
        raise OperacionError(f"falta {ruta_res.name} junto a {ruta_dcl.name}")
    return ruta_dcl, ruta_res


def _cabeceras(texto_dcl: str) -> dict[str, str]:
    """Las asignaciones ``CLAVE := "VALOR"`` de la cabecera (primer bloque).

    Devuelve ``clave -> (valor tal cual, punto y coma)``; el valor lleva sus
    escapados de cabecera intactos para reescribirlo sin perderlos.
    """
    salida: dict[str, tuple[str, str]] = {}
    inicio = texto_dcl.find("{")
    if inicio < 0:
        return salida
    fin = texto_dcl.find("}", inicio)
    if fin < 0:
        return salida
    for linea in texto_dcl[inicio + 1 : fin].split("\n"):
        coincidencia = _LINEA_CABECERA.match(linea)
        if coincidencia:
            clave = linea.split(":=", 1)[0].strip()
            salida[clave] = (coincidencia.group("valor"), coincidencia.group("punto"))
    return salida


def _existe_en_res(texto_res: str, identificador: str) -> bool:
    """Si la entrada ``identificador`` esta en el ``.s7res``, sin YAML.

    La entrada MLC de TIA siempre tiene su campo ``es-ES`` en la linea
    siguiente al ``id``; si no, no se da por existente (el llamador anade
    la entrada nueva).
    """
    patron = re.compile(
        rf"^\s*-\s*id\s*:\s*{re.escape(identificador)}[ \t]*\r?\n\s*es-ES\s*:",
        re.MULTILINE,
    )
    return bool(patron.search(texto_res))


def _reemplazar_cabecera(texto_dcl: str, clave: str, valor: str) -> bool:
    """Reescribe la linea de ``clave`` de la cabecera con ``valor`` escapado.

    La linea conserva su indentacion y su punto y coma (TIA lo omite en el
    ultimo atributo del bloque). Devuelve ``False`` si la clave no esta en la
    cabecera: entonces hay que insertarla.
    """
    patron = re.compile(
        rf"^(?P<esp>\s*){clave}\s*:=\s*\"(?:[^\"\\]|\\.)*\"\s*(?P<punto>;?)\s*$",
        re.MULTILINE,
    )
    coincidencia = patron.search(texto_dcl)
    if coincidencia is None:
        return False
    nueva = (
        f'{coincidencia.group("esp")}{clave} := "{_escapar_valor(valor)}"'
        f'{coincidencia.group("punto")}'
    )
    return texto_dcl[: coincidencia.start()] + nueva + texto_dcl[coincidencia.end() :]


def _insertar_cabecera(texto_dcl: str, clave: str, valor: str) -> str:
    """Añade ``clave := "valor"`` a la cabecera, en el orden de TIA.

    Para bloques que no traen el atributo (un DB no trae ``S7_BlockComment``).
    TIA exporta los atributos en orden alfabetico y deja sin punto y coma
    solo el ultimo: al insertar uno nuevo se coloca en su sitio y se vuelven
    a poner los puntos y coma, porque el que era el ultimo deja de serlo.
    """
    inicio = texto_dcl.find("{")
    if inicio < 0:
        raise OperacionError("el .s7dcl no tiene cabecera; no se puede escribir la propiedad")
    fin = texto_dcl.find("}", inicio)
    if fin < 0:
        raise OperacionError("la cabecera del .s7dcl no esta cerrada")
    cuerpo = texto_dcl[inicio + 1 : fin]
    lineas = cuerpo.split("\n")

    atributos: list[tuple[int, str]] = []
    for indice, linea in enumerate(lineas):
        coincidencia = _LINEA_CABECERA.match(linea)
        if coincidencia:
            atributos.append((indice, coincidencia.group("clave")))
    if not atributos:
        raise OperacionError("la cabecera del .s7dcl no tiene atributos")

    # La posicion: antes del primer atributo que, en el orden de TIA, va
    # despues del que se anade. Los atributos que TIA exporta y aqui no se
    # conocen (S7_EditorMode, S7_IECCheck) se dejan donde estan.
    posicion = atributos[-1][0] + 1
    orden = _ORDEN_CABECERA.index(clave) if clave in _ORDEN_CABECERA else len(_ORDEN_CABECERA)
    for indice, nombre in atributos:
        if nombre in _ORDEN_CABECERA and _ORDEN_CABECERA.index(nombre) > orden:
            posicion = indice
            break

    referencia = atributos[0][0]
    indentacion = lineas[referencia][: len(lineas[referencia]) - len(lineas[referencia].lstrip())]
    lineas.insert(posicion, f'{indentacion}{clave} := "{_escapar_valor(valor)}"')

    # Los puntos y coma: todos menos el ultimo atributo. Los que estaban
    # antes de la posicion se quedan donde estaban; el nuevo entra en ella.
    indices = sorted(
        [indice + 1 if indice >= posicion else indice for indice, _ in atributos]
        + [posicion]
    )
    for orden_atributo, indice in enumerate(indices):
        base = lineas[indice].rstrip()
        if base.endswith(";"):
            base = base[:-1].rstrip()
        if orden_atributo < len(indices) - 1:
            base += ";"
        lineas[indice] = base

    return texto_dcl[: inicio + 1] + "\n".join(lineas) + texto_dcl[fin:]


def _reemplazar_res(texto_res: str, identificador: str, valor: str) -> str | None:
    """El texto ``es-ES`` de la entrada ``identificador`` del ``.s7res``.

    Devuelve ``None`` si la entrada no existe (el llamador debe anadirla con
    ``_anadir_res``).
    """
    patron = re.compile(
        rf"^(?P<id>\s*-\s*id\s*:\s*){re.escape(identificador)}[ \t]*\r?\n"
        rf"(?P<es>\s*es-ES\s*:\s*)(.+?)[ \t]*\r?\n",
        re.MULTILINE,
    )
    coincidencia = patron.search(texto_res)
    if coincidencia is None:
        return None
    return (
        texto_res[: coincidencia.start()]
        + f'{coincidencia.group("id")}{identificador}\n'
        + f'{coincidencia.group("es")}{_escapar_yaml(valor)}\n'
        + texto_res[coincidencia.end() :]
    )


def _anadir_res(texto_res: str, identificador: str, valor: str) -> str:
    """Anade la entrada MLC al final de ``MultiLingualTexts``.

    El ``.s7res`` de TIA es una lista YAML plana; la entrada nueva va al
    final, con el mismo formato que las demas.
    """
    entrada = f"  - id: {identificador}\n    es-ES: {_escapar_yaml(valor)}"
    if texto_res:
        return texto_res.rstrip("\n") + "\n" + entrada + "\n"
    return "MultiLingualTexts:\n" + entrada + "\n"


def editar_propiedades(carpeta: str | Path, nombre: str, cambios: dict[str, str]) -> None:
    """Escribe en disco las propiedades de cabecera de un bloque exportado en SimaticSD.

    Args:
        carpeta: carpeta donde TIA exporto el bloque. Puede contener subcarpetas
            con la estructura de carpetas de TIA.
        nombre: nombre del bloque, sin extension. Los ficheros son
            ``<nombre>.s7dcl`` y ``<nombre>.s7res``.
        cambios: ``{"Title": ..., "Comment": ..., "Author": ..., "Version": ...}``.
            Solo se aplican las claves presentes.

    Raises:
        OperacionError: si el bloque no esta en la carpeta, si falta el
            ``.s7dcl`` o si un cambio no se puede escribir.
    """
    if not isinstance(cambios, dict):
        raise OperacionError(f"los cambios deben ser un diccionario, no {type(cambios).__name__}")
    para_cambiar: dict[str, str] = {}
    for propiedad, valor in cambios.items():
        if propiedad not in PROPIEDADES_OFFLINE:
            raise OperacionError(
                f"propiedad no soportada: {propiedad}; "
                f"las validas son {', '.join(PROPIEDADES_OFFLINE)}"
            )
        if valor is None:
            raise OperacionError(
                f"la propiedad '{propiedad}' no puede ser None: "
                "ponla a texto vacio si la quieres borrar."
            )
        texto = str(valor)
        # Un salto de linea dentro del valor **de la cabecera** parte la
        # linea del ``.s7dcl`` (una propiedad es una linea) y deja el
        # fichero inservible para el import. Las MLC (``Title``,
        # ``Comment``) van al YAML del ``.s7res``, que si tolera el salto.
        if propiedad not in _MLC and any(
            caracter in texto for caracter in _CONTROLES
        ):
            raise OperacionError(
                f"la propiedad '{propiedad}' tiene caracteres de control "
                "(salto de linea o similar): el valor romperia la cabecera "
                "del .s7dcl."
            )
        para_cambiar[propiedad] = texto

    ruta_dcl, ruta_res = _par_de_bloque(carpeta, nombre)

    texto_dcl = ruta_dcl.read_text(encoding=CODIGO)
    texto_res = ruta_res.read_text(encoding=CODIGO)

    cabecera = _cabeceras(texto_dcl)
    ids_usados = ids_mlc_existentes(texto_res)

    # El valor que cada clave de cabecera debe llevar, ya escapado.
    por_clave: dict[str, str] = {}
    for propiedad, valor in para_cambiar.items():
        clave = _CLAVES_CABECERA[propiedad]
        if propiedad not in _MLC:
            por_clave[clave] = valor
            continue
        actual = cabecera.get(clave, ("", ""))[0]
        if actual.startswith("MLC_") and _existe_en_res(texto_res, actual):
            # MLC existente: solo se reescribe el texto de su entrada.
            nuevo = _reemplazar_res(texto_res, actual, valor)
            if nuevo is None:
                raise OperacionError(f"no se pudo escribir {actual} en el .s7res")
            texto_res = nuevo
            por_clave[clave] = actual
            logger.debug("'%s': se reescribe la MLC %s de %s.", nombre, actual, propiedad)
        else:
            # Vacio, literal o MLC sin entrada: MLC nuevo.
            nuevo_id = siguiente_id_mlc(ids_usados)
            ids_usados.add(nuevo_id)
            texto_res = _anadir_res(texto_res, nuevo_id, valor)
            por_clave[clave] = nuevo_id
            logger.debug("'%s': se crea la MLC %s para %s.", nombre, nuevo_id, propiedad)

    # Reescribir en el orden de exportacion de TIA; lo que el bloque no
    # traia se anade al final de la cabecera.
    for clave in _ORDEN_CABECERA:
        if clave not in por_clave:
            continue
        nuevo = _reemplazar_cabecera(texto_dcl, clave, por_clave[clave])
        if nuevo is False:
            texto_dcl = _insertar_cabecera(texto_dcl, clave, por_clave[clave])
        else:
            texto_dcl = nuevo

    try:
        temporal_dcl = ruta_dcl.with_name(ruta_dcl.name + ".tmp")
        temporal_res = ruta_res.with_name(ruta_res.name + ".tmp")
        temporal_dcl.write_text(texto_dcl, encoding=CODIGO, newline=SALTO)
        temporal_res.write_text(texto_res, encoding=CODIGO, newline=SALTO)
        # El .s7res primero: si el par se corta a mitad, el .s7dcl viejo
        # sigue apuntando a MLCs que existen en el .s7res (entradas
        # huerfanas), no una referencia colgante del .s7dcl.
        os.replace(temporal_res, ruta_res)
        os.replace(temporal_dcl, ruta_dcl)
    except OSError as exc:
        raise OperacionError(f"no se pudo escribir {nombre}: {exc}") from exc
    logger.debug("'%s' editado: %s", nombre, por_clave)


def _texto(valor: str, mlc: dict[str, str]) -> str:
    """Resuelve un valor de cabecera a su texto visible.

    Si es un identificador ``MLC_`` se resuelve en el ``.s7res`` (si no esta
    ahi, se devuelve el identificador tal cual); si no, se devuelve el literal
    (los valores de cabecera conservan sus escapados, igual que al escribir).
    """
    if valor.startswith("MLC_"):
        return mlc.get(valor, valor)
    return valor


def leer_propiedades(carpeta: str | Path, nombre: str) -> dict[str, str]:
    """Las propiedades de cabecera de un bloque exportado en SimaticSD.

    Args:
        carpeta: carpeta donde TIA exporto el bloque. Puede contener
            subcarpetas con la estructura de carpetas de TIA.
        nombre: nombre del bloque, sin extension.

    Returns:
        ``{"Title": str, "Comment": str, "Author": str, "Version": str}``.
        Lo que el bloque no traiga va a cadena vacia. ``Title`` y
        ``Comment`` son el **texto** resuelto del identificador MLC, no el
        identificador.

    Raises:
        OperacionError: si el bloque no esta en la carpeta o si falta su
            ``.s7res``.
    """
    ruta_dcl, ruta_res = _par_de_bloque(carpeta, nombre)
    texto_dcl = ruta_dcl.read_text(encoding=CODIGO)
    # ``mapa_mlc`` sobre el texto ya leido: ``cabecera.textos_mlc`` lee con
    # ``utf-8`` y el BOM del fichero romperia la primera clave del YAML.
    mlc = mapa_mlc(ruta_res.read_text(encoding=CODIGO))
    cabecera = _cabeceras(texto_dcl)
    salida: dict[str, str] = {}
    for propiedad, clave in _CLAVES_CABECERA.items():
        valor = cabecera.get(clave, ("", ""))[0]
        salida[propiedad] = _texto(valor, mlc) if propiedad in _MLC else valor
    return salida


__all__ = ["PROPIEDADES_OFFLINE", "editar_propiedades", "leer_propiedades"]
