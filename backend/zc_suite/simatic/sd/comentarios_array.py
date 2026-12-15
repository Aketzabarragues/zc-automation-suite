"""Helper para actualizar comentarios de arrays en DBs SimaticSD.

Version simple (sin estado mutable, sin dataclasses, sin parser
custom). Cuatro casos explicitos al iterar sobre los indices:
insertar, eliminar, actualizar o anadir MLC.

Caso de uso tipico (FB el sync de procesos, Tx B):
  >>> from zc_suite.simatic.sd import confirmar_comentarios_array
  >>> # Para PReal (UDT) + PReal_Vis (Bool) + Aux.PReal_ValorAnterior (Real)
  >>> for nombre_array, tipo_array, mapa_indices in [
  ...     ("PReal",                   "UDT",  preal_map),
  ...     ("PReal_Vis",               "Bool", preal_map),
  ...     ("Aux.PReal_ValorAnterior", "Real", preal_map),
  ...     ("PInt",                    "UDT",  pint_map),
  ...     ("PInt_Vis",                "Bool", pint_map),
  ...     ("Aux.PInt_ValorAnterior",  "Int",  pint_map),
  ... ]:
  ...     confirmar_comentarios_array(dcl, res, nombre_array, mapa_indices, tipo_array=tipo_array)

Formato .s7dcl esperado (TIA V21 export):
  DATA_BLOCK DB...
      VAR RETAIN
          { S7_MLC := "MLC_q2"; }
          PReal : Array[0..N] of _.UDT_ZC_PREAL;  <-- indice 0 = "NO USAR" (placeholder)
      END_VAR
      ...
      PReal[1].Valor := 50.0;        <-- Seccion A (inline / inicializacion)
      PReal_Vis[1] := FALSE;
      PInt_Vis[1] := false;
      { S7_MLC := "MLC_GXnT"; }       <-- MLC antes de la siguiente asignacion
      PInt_Vis[2] := false;
  END_VAR                               <-- fin Seccion A

      { S7_MLC := "MLC_Dz8"; }         <-- MLC antes de la asignacion
      PReal[1] := ();                   <-- Seccion B (standalone / MLCs)
      ...
  END_DATA_BLOCK

El helper maneja los 4 casos (mismo algoritmo que el script del
operario, parametrizado y testeable):

  - **A. Inyectar**: el indice no existe en el .s7dcl. Inserta
    ``{ MLC } Nombre[X] := ();`` antes de ``END_DATA_BLOCK``.
  - **B. Eliminar**: el indice existe con MLC y el comentario nuevo es
    vacio. Quita el MLC del bloque; si el bloque queda vacio y la
    asignacion es ``:= ()`` (ancla vacia), borra toda la linea.
  - **C. Actualizar**: el indice existe con MLC y comentario nuevo.
    Cambia el texto en .s7res (YAML).
  - **D. Anadir MLC**: el indice existe SIN MLC adyacente. Esto pasa
    en TIA cuando ``PReal_Vis[1] := FALSE;`` se escribio sin un
    bloque ``{ S7_MLC := ... }`` delante. Inyecta el bloque.

Tipo del array:
  - ``UDT`` (PReal, PInt): el indice es una struct con sub-campos. El
    helper busca la asignacion RAIZ ``Nombre[X] := ();`` (no los
    sub-campos ``.Valor``, ``.Maximo``, etc.).
  - ``Simple`` (Bool, Int, Real, etc.): el indice es un valor escalar.
    El helper busca cualquier asignacion ``Nombre[X] := <valor>;``.
"""
from __future__ import annotations

import logging
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from zc_suite.errores import OperacionError
from zc_suite.simatic.sd.mlc import (
    ids_mlc_existentes,
    mapa_mlc,
    siguiente_id_mlc,
)

_logger = logging.getLogger(__name__)


# ── Encoding (TIA V21) ───────────────────────────────────────────────

# TIA V21 exporta los archivos en UTF-8 con BOM. Leemos con
# ``utf-8-sig`` para que el BOM no contamine los strings.
SD_ENCODING = "utf-8-sig"

# TIA exporta con saltos CRLF. Se escriben siempre con CRLF, en cualquier
# sistema operativo, para que el resultado no dependa de la maquina.
SD_NEWLINE = "\r\n"


def _patron_de_indice(
    nombre_array: str, indice: int, tipo_array: str
) -> re.Pattern[str]:
    """Compila el regex para un indice concreto.

    - UDT: busca SOLO la asignacion raiz vacia ``Nombre[X] := ();``
      (los sub-campos ``.Valor``, ``.Maximo`` no entran).
    - Simple: busca cualquier asignacion ``Nombre[X] := <valor>;``
      (cubre ``:= true;``, ``:= 50.0;``, ``:= ();``, etc.).
    """
    name = re.escape(f"{nombre_array}[{indice}]")
    # UDT: la raiz vacia (sin sub-campos). Simple: cualquier valor.
    rhs = r"\(\s*\)" if tipo_array.upper() == "UDT" else r"[^;]+"
    pattern = (
        r"(?:\{\s*(?P<meta>[^}]+?)\s*\}\s*)?"
        r"(?P<decl>" + name + r"\s*:=\s*" + rhs + r";)"
    )
    return re.compile(pattern, re.MULTILINE)


def tipo_del_array(texto_dcl: str, nombre_array: str, por_defecto: str) -> str:
    """El tipo del array segun su declaracion en el ``.s7dcl``.

    La declaracion es la fuente de verdad: ``"ED" : Array[0..N] of
    _.UDT_ZC_DISP_ED;`` es un array de UDT, y ``"ALM" : Array[0..3] of
    Bool;`` es Simple. Solo importa para el inicializador: ``:= ()`` es
    SCL valido para un UDT y no lo es para un array Simple.

    Los arrays que no estan declarados (los satelites) usan el tipo que
    pasa el llamador.
    """
    patron = re.compile(
        r"\"?" + re.escape(nombre_array) + r"\"?\s*:\s*Array\[[^\]]*\]\s*of\s*"
        r"(?P<tipo>[^;]+);",
        re.MULTILINE,
    )
    encontrado = patron.search(texto_dcl)
    if encontrado is None:
        return por_defecto
    tipo = encontrado.group("tipo").strip()
    return "UDT" if tipo.upper().startswith("_.") or "UDT" in tipo.upper() else "Simple"


def array_declarado(texto_dcl: str, nombre_array: str) -> bool:
    """``True`` si el array esta declarado en la seccion ``VAR`` del ``.s7dcl``.

    Es lo que distingue un array de verdad (``"ALM" : Array[0..3] of
    Bool;``) de un satelite que no se declara en este DB: los satelites no
    tienen valor por defecto del que deducir el inicializador.

    No se mira si el array tiene asignaciones: esas pueden ser las que
    inyecta este mismo modulo al anadir un indice.
    """
    patron = re.compile(
        r"\"?" + re.escape(nombre_array) + r"\"?\s*:\s*Array\[",
        re.MULTILINE,
    )
    return patron.search(texto_dcl) is not None


_RE_ATRIBUTO_MLC = re.compile(r"""S7_MLC\s*:=\s*"(?P<id>[^"]+)"\s*;?""")


# ── Resultado ────────────────────────────────────────────────────────

@dataclass(frozen=True)
class ResultadoArray:
    """Resumen de la operacion sobre un array.

    Atributos:
        nombre_array: nombre del array procesado (p.ej. ``"PReal"``).
        injected: indices NUEVOS inyectados (no existian en el .s7dcl).
        reused: indices con MLC pre-existente que se reutilizo.
        updated: indices con MLC pre-existente cuyo texto se actualizo.
        removed: indices con MLC pre-existente cuyo comentario se elimino.
        noop: indices sin cambios (comentario identico al actual).
    """
    nombre_array: str
    injected: dict[int, str] = field(default_factory=dict)
    reused: dict[int, str] = field(default_factory=dict)
    updated: dict[int, str] = field(default_factory=dict)
    removed: list[int] = field(default_factory=list)
    noop: list[int] = field(default_factory=list)


# ── API publica ─────────────────────────────────────────────────────

def indices_de_array(
    texto_dcl: str,
    nombre_array: str,
    tipo_array: str = "UDT",
) -> set[int]:
    """Devuelve los indices que tienen una asignacion en el .s7dcl.

    Para UDT busca ``Nombre[X] := ();`` (raiz vacia). Para Simple
    busca cualquier asignacion ``Nombre[X] := <valor>;``.

    Usado por el preview (``el preview de procesos``) para saber
    que indices existen en TIA Portal y detectar los "eliminar"
    (indices que el el libro maestro no incluye pero TIA si).
    """
    indices: set[int] = set()
    name = re.escape(nombre_array)
    # Acepta tanto ``:= ();`` (UDT) como ``:= <valor>;`` (Simple).
    rhs = r"\(\s*\)" if tipo_array.upper() == "UDT" else r"[^;]+"
    pattern = re.compile(
        r"(?:\{\s*[^}]+?\s*\}\s*)?"
        + name + r"\s*\[\s*(?P<idx>\d+)\s*\]\s*:=\s*" + rhs + r";",
        re.MULTILINE,
    )
    for m in pattern.finditer(texto_dcl):
        try:
            indices.add(int(m.group("idx")))
        except (ValueError, TypeError):
            continue
    return indices


def comentarios_actuales(
    texto_res: str,
    nombre_array: str,
    indices: list[int],
    texto_dcl: str | None = None,
    tipo_array: str = "UDT",
) -> dict[int, str | None]:
    """Lee los comentarios actuales de un array desde .s7res + .s7dcl.

    Para cada indice de ``indices``:
      1. Busca el MLC adyacente en el .s7dcl (si ``texto_dcl`` dado).
      2. Busca el texto ``es-ES`` en el .s7res por MLC id.
      3. Devuelve ``{indice: texto}``. Si no hay MLC, devuelve ``None``.

    Usado por el preview para mostrar el texto actual de TIA
    (con el que se compara el el libro maestro en el diff).
    """
    id_a_texto = mapa_mlc(texto_res)

    resultado: dict[int, str | None] = {}
    for indice in indices:
        mlc_id = None
        if texto_dcl is not None:
            pattern = _patron_de_indice(nombre_array, indice, tipo_array)
            match = pattern.search(texto_dcl)
            if match:
                meta = match.group("meta") or ""
                mlc_match = _RE_ATRIBUTO_MLC.search(meta)
                if mlc_match:
                    mlc_id = mlc_match.group("id")
        if mlc_id and mlc_id in id_a_texto:
            resultado[indice] = id_a_texto[mlc_id]
        else:
            resultado[indice] = None
    return resultado


def _procesar_indice(
    texto_dcl: str,
    ids_usados: set[str],
    textos_mlc: list[dict[str, str]],
    resultado: ResultadoArray,
    indice: int,
    nuevo_comentario: str,
    nombre_array: str,
    tipo_array: str,
    ruta_dcl: Path,
    ids_a_eliminar: set[str],
) -> tuple[str, set[str], list[dict[str, str]]]:
    """Aplica el caso A/B/C/D de un indice sobre el estado del DB.

    Devuelve la tupla ``(texto_dcl, ids_usados, textos_mlc)`` actualizada.
    """
    nuevo_comentario = str(nuevo_comentario or "")
    pattern = _patron_de_indice(nombre_array, indice, tipo_array)
    match = pattern.search(texto_dcl)

    # CASO A: indice no existe. Inyectar antes de END_DATA_BLOCK.
    if match is None:
        return _caso_a(
            texto_dcl,
            ids_usados,
            textos_mlc,
            resultado,
            indice,
            nuevo_comentario,
            nombre_array,
            ruta_dcl,
            tipo_array,
        )

    # Indice existe. Procesar metadata + declaracion.
    meta_str = match.group("meta") or ""
    declaracion = match.group("decl")
    bloque_completo = match.group(0)

    mlc_match = _RE_ATRIBUTO_MLC.search(meta_str) if meta_str else None
    id_existente = mlc_match.group("id") if mlc_match else None

    # CASO B: eliminar comentario (texto vacio y MLC pre-existente).
    if not nuevo_comentario and id_existente:
        return (
            _caso_b(
                texto_dcl,
                ids_a_eliminar,
                resultado,
                indice,
                meta_str,
                declaracion,
                bloque_completo,
                id_existente,
            ),
            ids_usados,
            textos_mlc,
        )

    # CASO C: actualizar texto de MLC pre-existente.
    if nuevo_comentario and id_existente:
        _caso_c(
            textos_mlc,
            resultado,
            indice,
            id_existente,
            nuevo_comentario,
        )
        return texto_dcl, ids_usados, textos_mlc

    # CASO D: anadir MLC a un indice que existia sin MLC.
    if nuevo_comentario and not id_existente:
        return _caso_d(
            texto_dcl,
            ids_usados,
            textos_mlc,
            resultado,
            indice,
            nuevo_comentario,
            nombre_array,
            meta_str,
            declaracion,
            bloque_completo,
        )

    # Sin MLC y texto vacio: no-op.
    resultado.noop.append(indice)
    return texto_dcl, ids_usados, textos_mlc


def _leer_estado(
    ruta_dcl: Path,
    ruta_res: Path,
) -> tuple[str, dict[str, Any], list[dict[str, str]], set[str]]:
    """Lee el par ``.s7dcl``/``.s7res`` y prepara el estado del MLC.

    ``datos_res`` se reusa al final para preservar el resto de claves
    top-level del .s7res original al re-dumplear. ``textos_mlc`` se
    construye desde la utility compartida para garantizar que solo
    contiene entradas ``MLC_*`` con ``id`` + ``es-ES``.

    Returns:
        La tupla ``(texto_dcl, datos_res, textos_mlc, ids_usados)``.

    Raises:
        OperacionError: si alguno de los dos ficheros no se puede leer o el
            ``.s7res`` no es un YAML valido.
    """
    try:
        texto_dcl = ruta_dcl.read_text(encoding=SD_ENCODING)
        texto_res = ruta_res.read_text(encoding=SD_ENCODING)
    except OSError as exc:
        raise OperacionError(
            f"No se pudo leer el par '{ruta_dcl.name}' / '{ruta_res.name}': {exc}"
        ) from exc
    try:
        datos_res = yaml.safe_load(texto_res) or {}
    except yaml.YAMLError as exc:
        raise OperacionError(
            f"El .s7res '{ruta_res.name}' no es un YAML valido: {exc}"
        ) from exc
    textos_mlc = [
        {"id": k, "es-ES": v}
        for k, v in mapa_mlc(texto_res).items()
    ]
    return texto_dcl, datos_res, textos_mlc, ids_mlc_existentes(texto_res)


def _caso_a(
    texto_dcl: str,
    ids_usados: set[str],
    textos_mlc: list[dict[str, str]],
    resultado: ResultadoArray,
    indice: int,
    nuevo_comentario: str,
    nombre_array: str,
    ruta_dcl: Path,
    tipo_array: str = "UDT",
) -> tuple[str, set[str], list[dict[str, str]]]:
    """CASO A: indice no existe; inyectarlo antes de ``END_DATA_BLOCK``.

    Texto vacio: no-op. Devuelve la tupla
    ``(texto_dcl, ids_usados, textos_mlc)`` actualizados.

    ``:= ()`` solo es SCL valido para STRUCT/UDT: en un array Simple
    (Bool/Int/Real) TIA no lo compila. Si el array Simple ya existe en el
    ``.s7dcl`` y le falta un indice, no se puede inyectar: el valor por
    defecto depende del tipo del array.

    Raises:
        OperacionError: si el array es Simple, ya esta declarado y le falta
            el indice pedido.
    """
    if not nuevo_comentario:
        resultado.noop.append(indice)
        return texto_dcl, ids_usados, textos_mlc
    # La declaracion manda sobre el tipo que pasa el llamador: el array
    # puede ser un UDT aunque el llamador lo trate como Simple.
    tipo_real = tipo_del_array(texto_dcl, nombre_array, tipo_array)
    if tipo_real != "UDT" and array_declarado(texto_dcl, nombre_array):
        raise OperacionError(
            f"El array '{nombre_array}' de tipo '{tipo_real}' ya existe en "
            f"TIA pero no tiene el indice {indice}, y no se puede inyectar "
            "solo: el valor por defecto depende del tipo del array. "
            "Dimensa el array en TIA o anade la entrada a mano."
        )
    nuevo_id = siguiente_id_mlc(ids_usados)
    ids_usados.add(nuevo_id)
    inyeccion = (
        f'\n        {{\n            S7_MLC := "{nuevo_id}"\n        }}\n'
        f"        {nombre_array}[{indice}] := ();"
    )
    if "\nEND_DATA_BLOCK" not in texto_dcl:
        raise OperacionError(
            f"El .s7dcl '{ruta_dcl}' no contiene 'END_DATA_BLOCK'; no se "
            f"donde inyectar '{nombre_array}[{indice}]'."
        )
    texto_dcl = texto_dcl.replace(
        "\nEND_DATA_BLOCK", f"{inyeccion}\nEND_DATA_BLOCK", 1,
    )
    textos_mlc.append({"id": nuevo_id, "es-ES": nuevo_comentario})
    resultado.injected[indice] = nuevo_id
    return texto_dcl, ids_usados, textos_mlc


def _caso_b(
    texto_dcl: str,
    ids_a_eliminar: set[str],
    resultado: ResultadoArray,
    indice: int,
    meta_str: str,
    declaracion: str,
    bloque_completo: str,
    id_existente: str,
) -> str:
    """CASO B: eliminar comentario (texto vacio y MLC pre-existente).

    Devuelve el ``texto_dcl`` resultante.
    """
    ids_a_eliminar.add(id_existente)
    nuevos_meta = _RE_ATRIBUTO_MLC.sub("", meta_str).strip()
    es_ancla_vacia = bool(re.search(r":=\s*\(\s*\)\s*;", declaracion))
    if not nuevos_meta and es_ancla_vacia:
        # Borrar la linea entera (bloque + asignacion ancla).
        texto_dcl = texto_dcl.replace(bloque_completo, "", 1)
    elif not nuevos_meta:
        texto_dcl = texto_dcl.replace(
            bloque_completo, f"        {declaracion}", 1,
        )
    else:
        texto_dcl = texto_dcl.replace(
            bloque_completo,
            f"{{\n            {nuevos_meta}\n        }}\n        {declaracion}",
            1,
        )
    resultado.removed.append(indice)
    return texto_dcl


def _caso_c(
    textos_mlc: list[dict[str, str]],
    resultado: ResultadoArray,
    indice: int,
    id_existente: str,
    nuevo_comentario: str,
) -> None:
    """CASO C: actualizar el texto de un MLC pre-existente en el .s7res."""
    for item in textos_mlc:
        if item.get("id") == id_existente:
            texto_actual = item.get("es-ES", "")
            if texto_actual == nuevo_comentario:
                resultado.noop.append(indice)
            else:
                item["es-ES"] = nuevo_comentario
                resultado.updated[indice] = id_existente
            break
    else:
        # MLC existe en .s7dcl pero no en .s7res (estado
        # inconsistente, caso raro). Anadir entrada nueva.
        textos_mlc.append(
            {"id": id_existente, "es-ES": nuevo_comentario}
        )
        resultado.updated[indice] = id_existente


def _caso_d(
    texto_dcl: str,
    ids_usados: set[str],
    textos_mlc: list[dict[str, str]],
    resultado: ResultadoArray,
    indice: int,
    nuevo_comentario: str,
    nombre_array: str,
    meta_str: str,
    declaracion: str,
    bloque_completo: str,
) -> tuple[str, set[str], list[dict[str, str]]]:
    """CASO D: anadir MLC a un indice que existia sin MLC.

    Devuelve la tupla ``(texto_dcl, ids_usados, textos_mlc)`` actualizados.
    """
    nuevo_id = siguiente_id_mlc(ids_usados)
    ids_usados.add(nuevo_id)
    textos_mlc.append({"id": nuevo_id, "es-ES": nuevo_comentario})

    if meta_str:
        # Hay bloque { ... } con otros metadatos: anadir S7_MLC al inicio.
        nuevo_meta = (
            f'{{ S7_MLC := "{nuevo_id}"; {meta_str.strip()} }}'
        )
        texto_dcl = texto_dcl.replace(
            bloque_completo, f"        {nuevo_meta}\n        {declaracion}", 1,
        )
    else:
        # No hay bloque: crear uno nuevo.
        nuevo_bloque = (
            f'        {{\n            S7_MLC := "{nuevo_id}"\n        }}\n'
            f"        {declaracion}"
        )
        texto_dcl = texto_dcl.replace(bloque_completo, nuevo_bloque, 1)
    resultado.injected[indice] = nuevo_id
    return texto_dcl, ids_usados, textos_mlc


def _fusionar_multilingual_texts(
    datos_res: dict[str, Any],
    textos_mlc: list[dict[str, str]],
    resultado: ResultadoArray,
    ids_a_eliminar: set[str],
) -> None:
    """Reescribe ``MultiLingualTexts`` del ``.s7res`` preservando lo original.

    Reconstruir la lista desde ``mapa_mlc`` perdia las entradas en otros
    idiomas (en-US, de-DE), las que no son MLC y fabricaba ``es-ES`` a
    partir del fallback para las que solo tenian otro idioma. Solo se muta
    el campo ``es-ES`` de las entradas que la operacion toco (actualizadas
    o inyectadas); las eliminadas salen y las MLC nuevas se anaden al
    final.
    """
    originales = datos_res.get("MultiLingualTexts") or []
    texto_final = {t["id"]: t.get("es-ES", "") for t in textos_mlc}
    tocados = set(resultado.updated.values()) | set(resultado.injected.values())
    fusion: list[Any] = []
    ids_originales: set[str] = set()
    for entrada in originales:
        if isinstance(entrada, dict):
            mlc_id = str(entrada.get("id", ""))
            ids_originales.add(mlc_id)
            if mlc_id in ids_a_eliminar:
                continue
            if mlc_id in tocados:
                entrada["es-ES"] = texto_final.get(mlc_id, "")
        fusion.append(entrada)
    for t in textos_mlc:
        mlc_id = t["id"]
        if mlc_id in ids_originales or mlc_id in ids_a_eliminar:
            continue
        if mlc_id in tocados:
            fusion.append({"id": mlc_id, "es-ES": t.get("es-ES", "")})
    datos_res["MultiLingualTexts"] = fusion


def _escribir_resultados(
    ruta_dcl: Path,
    ruta_res: Path,
    texto_dcl: str,
    datos_res: dict[str, Any],
    escribir_en_original: bool,
) -> None:
    """Escribe el par ``.s7dcl``/``.s7res`` modificado.

    Por defecto a ``modificado_<fichero>`` (no toca los originales, igual
    que el script original del operario); con ``escribir_en_original``
    sobre los originales, para acumular cambios sobre el mismo DB.

    La escritura es atomica (temporal + ``os.replace``) y el ``.s7res`` va
    primero: una muerte del proceso a mitad del par deja entradas MLC
    huerfanas en el ``.s7res`` (inofensivas), no el ``.s7dcl`` apuntando a
    un MLC que no existe.
    """
    if escribir_en_original:
        salida_dcl = ruta_dcl
        salida_res = ruta_res
    else:
        salida_dcl = ruta_dcl.parent / f"modificado_{ruta_dcl.name}"
        salida_res = ruta_res.parent / f"modificado_{ruta_res.name}"
    # ``width`` grande: el ancho por defecto de 80 parte los comentarios
    # largos en varias lineas YAML y TIA espera una entrada por linea.
    texto_res = yaml.dump(
        datos_res, allow_unicode=True, sort_keys=False, width=10**6
    )
    _escribir_atomico(salida_res, texto_res)
    _escribir_atomico(salida_dcl, texto_dcl)


def _escribir_atomico(ruta: Path, texto: str) -> None:
    """Escribe ``texto`` en ``ruta`` sin dejar el destino a medias."""
    temporal = ruta.with_name(ruta.name + ".tmp")
    temporal.write_text(texto, encoding=SD_ENCODING, newline=SD_NEWLINE)
    os.replace(temporal, ruta)


def confirmar_comentarios_array(
    ruta_dcl: str | Path,
    ruta_res: str | Path,
    nombre_array: str,
    mapa_indices: dict[int, str],
    *,
    tipo_array: str = "UDT",
    escribir_en_original: bool = False,
) -> ResultadoArray:
    """Actualiza los comentarios de un array en un DB SimaticSD.

    Lee el .s7dcl y el .s7res del disco, aplica las modificaciones
    del ``mapa_indices`` (indice -> texto comentario), y escribe los
    archivos modificados con prefijo ``modificado_`` (no toca los
    originales, igual que el script original del operario).

    Args:
        ruta_dcl: ruta al .s7dcl del DB.
        ruta_res: ruta al .s7res del DB.
        nombre_array: nombre del array (p.ej. ``"PReal"``,
            ``"PReal_Vis"``, ``"Aux.PReal_ValorAnterior"``).
        mapa_indices: dict ``{indice: texto_comentario}``. Indice es 0-based
            con indice 0 = "NO USAR" como placeholder (proc y disp,
            mismo patron que ``el mapa de indices del area``). El PLC
            debe estar dimensionado ``Array[0..N]`` y el codigo del
            PLC omite el indice 0. Texto vacio ``""`` = eliminar el
            comentario existente.
        tipo_array: ``"UDT"`` para arrays de UDT (PReal, PInt),
            ``"Simple"`` (o cualquier otro) para escalares (Bool,
            Int, Real, etc.).
        escribir_en_original: si True, escribe sobre los archivos
            originales (no a ``modificado_<file>``). Util cuando
            se hacen varias llamadas seguidas sobre el mismo DB
            (FB el sync de procesos itera 6 arrays sobre PARAM);
            cada llamada acumula cambios en el mismo archivo.

    Returns:
        ``ResultadoArray`` con el resumen de la operacion.
    """
    ruta_dcl = Path(ruta_dcl)
    ruta_res = Path(ruta_res)
    texto_dcl, datos_res, textos_mlc, ids_usados = _leer_estado(
        ruta_dcl, ruta_res
    )
    ids_a_eliminar: set[str] = set()

    resultado = ResultadoArray(nombre_array=nombre_array)

    for indice, nuevo_comentario in mapa_indices.items():
        texto_dcl, ids_usados, textos_mlc = _procesar_indice(
            texto_dcl,
            ids_usados,
            textos_mlc,
            resultado,
            indice,
            nuevo_comentario,
            nombre_array,
            tipo_array,
            ruta_dcl,
            ids_a_eliminar,
        )

    _fusionar_multilingual_texts(datos_res, textos_mlc, resultado, ids_a_eliminar)

    _escribir_resultados(
        ruta_dcl,
        ruta_res,
        texto_dcl,
        datos_res,
        escribir_en_original,
    )

    _logger.debug(
        f"confirmar_comentarios_array: array={nombre_array!r} type={tipo_array!r} "
        f"indices={len(mapa_indices)} injected={len(resultado.injected)} "
        f"reused={len(resultado.reused)} updated={len(resultado.updated)} "
        f"removed={len(resultado.removed)} noop={len(resultado.noop)}"
    )
    return resultado


__all__ = [
    "SD_ENCODING",
    "ResultadoArray",
    "confirmar_comentarios_array",
]
