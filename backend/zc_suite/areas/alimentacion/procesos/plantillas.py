"""zc_suite.areas.alimentacion.procesos.plantillas — el manifest de una plantilla.

El ``manifest.json`` de una plantilla TIA (la carpeta exportada de un
proceso existente) y las validaciones que se hacen con el antes de clonarla:

- ``proc_leer_manifest`` lee y valida el ``manifest.json`` (``base``,
  ``codigo``, ``descripcion`` y ``dependencias`` obligatorios).
- ``proc_datos_manifest`` extrae del manifest los campos que la clonacion
  renombra (``base``, ``codigo``, ``nombre`` y ``dependencias``), ya
  normalizados.
- ``proc_copiar_carpeta`` copia una carpeta partiendo limpio (borrado +
  ``copytree``); la usan el preview y el apply de crear.
- ``proc_validar_minimos`` exige que los N_MAX del operario cubran los
  minimos declarados en el manifest.
- ``proc_detectar_colisiones`` cruza los nombres post-rename
  (``dicc_bloques`` de ``procesos.clonacion``) contra el escaneo de bloques
  del PLC, por nombre exacto o por la tupla ``(prefijo_upper, numero)``.
- ``proc_validar_dependencias`` exige que cada bloque externo declarado en
  el manifest exista ya en el PLC (nombre exacto).
- ``proc_minimos_de_proceso`` lee los 4 N_MAX del proceso del Excel maestro.
- ``proc_resolver_plantilla`` valida y resuelve la subcarpeta de una
  plantilla dentro de la carpeta de plantillas (sin salir de ella).
- ``proc_listar_plantillas`` lista las plantillas de una carpeta (las
  subcarpetas con ``manifest.json``), tolerando una carpeta caida.

Es logica pura: no habla con el portal de TIA y no abre transacciones. La
usan los FB ``../funciones/procesos/generar_prevision_crear.py`` y
``../funciones/procesos/crear.py``.

El port de ``main`` (``function_proc_crear_generar_preview.py``, funciones
``proc_process_leer_manifest``, ``proc_process_validar_minimos``,
``proc_process_detectar_colisiones`` y ``proc_process_validar_dependencias``)
con los mismos textos de error. Diferencia intencionada: en ``main`` las
excepciones cuelgan de ``ValueError`` y las funciones de deteccion pueblan el
ctx; aqui cuelgan de ``ZCError`` y devuelven sus resultados.
"""
from __future__ import annotations

import json
import logging
import re
import shutil
from pathlib import Path
from typing import Any

from zc_suite.areas.alimentacion.procesos.clonacion import (
    N_MAX_KEYS,
    proc_aplicar_diccionario,
)
from zc_suite.errores import OperacionError, ZCError

logger = logging.getLogger(__name__)

__all__ = [
    "EXTENSIONES_BLOQUE",
    "ManifestInvalidoError",
    "PlantillaMinimosNoCumplidosError",
    "proc_copiar_carpeta",
    "proc_datos_manifest",
    "proc_detectar_colisiones",
    "proc_generar_previstos",
    "proc_leer_manifest",
    "proc_listar_plantillas",
    "proc_minimos_de_proceso",
    "proc_resolver_plantilla",
    "proc_validar_dependencias",
    "proc_validar_minimos",
]

#: El patron de un nombre de bloque con prefijo alfabetico y numero
#: (``FC100``, ``OB3``...). Para el match por numero el prefijo manda:
#: ``FC100`` y ``OB100`` son bloques distintos en TIA Portal.
PREFIJO_NUMERO = re.compile(r"^([A-Za-z]+)(\d+)")

#: Las extensiones de un bloque canonico TIA: cada bloque vive en 2 archivos
#: (``.s7dcl`` + ``.s7res``, mismo stem). El resto de archivos de una
#: exportacion (XML de variables PLC, ``.scl``, ``.awl``...) no son bloques.
EXTENSIONES_BLOQUE: frozenset[str] = frozenset({".s7dcl", ".s7res"})


class ManifestInvalidoError(ZCError):
    """El ``manifest.json`` de la plantilla no existe o le faltan campos."""


class PlantillaMinimosNoCumplidosError(ZCError):
    """Los N_MAX del operario no cubren los minimos de la plantilla."""


def proc_leer_manifest(dir_plantilla: Path) -> dict[str, Any]:
    """Lee y valida el ``manifest.json`` de una plantilla.

    Args:
        dir_plantilla: la carpeta de la plantilla (donde esta el
            ``manifest.json``).

    Returns:
        El dict del manifest.

    Raises:
        ManifestInvalidoError: si el fichero no existe, no es JSON valido,
            le falta alguno de los campos obligatorios o ``minimos`` (si
            esta) no es un objeto con valores enteros.
    """
    manifest_path = dir_plantilla / "manifest.json"
    if not manifest_path.exists():
        raise ManifestInvalidoError(f"No se encontro manifest.json en: {dir_plantilla}")

    try:
        manifest_text = manifest_path.read_text(encoding="utf-8")
        manifest = json.loads(manifest_text)
    except (OSError, json.JSONDecodeError) as exc:
        raise ManifestInvalidoError(f"manifest.json invalido: {exc}") from exc

    if "base" not in manifest or not isinstance(manifest["base"], int):
        raise ManifestInvalidoError("manifest.json debe contener 'base' (int).")
    if "codigo" not in manifest or not str(manifest["codigo"]).strip():
        raise ManifestInvalidoError("manifest.json debe contener 'codigo' (str).")
    if "descripcion" not in manifest or not str(manifest["descripcion"]).strip():
        raise ManifestInvalidoError(
            "manifest.json debe contener 'descripcion' (str no vacio). "
            "Es obligatorio para mostrar la plantilla en la SPA."
        )
    if "dependencias" not in manifest or not isinstance(manifest["dependencias"], list):
        raise ManifestInvalidoError(
            "manifest.json debe contener 'dependencias' (list[str]). "
            "Es obligatorio para validar bloques externos en el PLC."
        )
    if not all(isinstance(d, str) and d.strip() for d in manifest["dependencias"]):
        raise ManifestInvalidoError(
            "manifest.json 'dependencias' debe ser una lista de strings no vacios."
        )
    # 'minimos' es opcional, pero el manifest lo edita el operario: con forma
    # mala (no dict, o valores que no son enteros) proc_validar_minimos
    # lanzaba ValueError/AttributeError/TypeError sin tipar.
    minimos = manifest.get("minimos")
    if minimos is not None and (
        not isinstance(minimos, dict)
        or not all(isinstance(valor, int) for valor in minimos.values())
    ):
        raise ManifestInvalidoError(
            "manifest.json 'minimos' debe ser un objeto con valores enteros."
        )

    return manifest


def proc_datos_manifest(manifest: dict[str, Any]) -> dict[str, Any]:
    """Los campos del manifest que la clonacion renombra, normalizados.

    Args:
        manifest: el dict del manifest (``proc_leer_manifest``).

    Returns:
        ``{"base": int, "codigo": str, "nombre": str,
        "dependencias": list[str]}``. ``nombre`` es opcional en el
        manifest (vale ``""`` si no esta); los demas campos los valida
        ``proc_leer_manifest``.
    """
    return {
        "base": int(manifest["base"]),
        "codigo": str(manifest["codigo"]).strip(),
        "nombre": str(manifest.get("nombre", "") or ""),
        "dependencias": [str(d).strip() for d in manifest["dependencias"]],
    }


def proc_validar_minimos(
    manifest: dict[str, Any],
    minimos_usuario: dict[str, int],
) -> None:
    """Exige que los N_MAX del operario cubran los minimos de la plantilla.

    Args:
        manifest: el dict del manifest (``proc_leer_manifest``).
        minimos_usuario: los N_MAX del operario (``{clave: valor}``).

    Raises:
        PlantillaMinimosNoCumplidosError: si alguna clave N_MAX del
            operario es menor que la minima de la plantilla.
    """
    minimos_plantilla = manifest.get("minimos", {}) or {}
    problemas: list[str] = []
    for clave in N_MAX_KEYS:
        valor_plantilla = int(minimos_plantilla.get(clave, 0))
        valor_usuario = int(minimos_usuario.get(clave, 0))
        if valor_usuario < valor_plantilla:
            problemas.append(
                f"{clave}: usuario={valor_usuario} < plantilla={valor_plantilla}"
            )
    if problemas:
        raise PlantillaMinimosNoCumplidosError(
            "Los N_MAX del operario no cubren los minimos de la plantilla:\n"
            "  - " + "\n  - ".join(problemas)
        )


def proc_minimos_de_proceso(proceso: dict[str, Any]) -> dict[str, int]:
    """Los 4 N_MAX del proceso del Excel maestro, con el nombre de la constante.

    El Excel lleva las columnas ``preal``, ``pint``, ``alarmas`` y
    ``alm_hmi``; el manifest los declara como ``N_MAX_PREAL``,
    ``N_MAX_PINT``, ``N_MAX_ALM`` y ``N_MAX_ALM_HMI``. Los campos ausentes
    o vacios valen 0.

    Args:
        proceso: la fila del proceso (``excel/tablas.py``).

    Returns:
        ``{clave N_MAX: valor}`` para las cuatro claves de ``N_MAX_KEYS``.
    """
    return {
        "N_MAX_PREAL": int(proceso.get("preal", 0) or 0),
        "N_MAX_PINT": int(proceso.get("pint", 0) or 0),
        "N_MAX_ALM": int(proceso.get("alarmas", 0) or 0),
        "N_MAX_ALM_HMI": int(proceso.get("alm_hmi", 0) or 0),
    }


def proc_resolver_plantilla(
    plantillas_dir: Path,
    dir_plantilla_nombre: str,
) -> Path:
    """La carpeta de la plantilla, dentro de la carpeta de plantillas.

    ``plantillas_dir`` se usa tal cual: resolver su por defecto (contra
    ``carpeta_datos`` y el config) es cosa del FB, no de aqui. La subcarpeta
    tiene que existir y no puede salir de ``plantillas_dir``: un symlink que
    apunte fuera se rechaza.

    Args:
        plantillas_dir: la carpeta con las plantillas (ya resuelta).
        dir_plantilla_nombre: el nombre de la subcarpeta (sin separadores).

    Returns:
        La ruta de la carpeta de la plantilla.

    Raises:
        OperacionError: si el nombre es vacio, lleva separadores o ``..``,
            si falta la carpeta de plantillas, si la subcarpeta queda fuera
            de ella o si no existe.
    """
    if not dir_plantilla_nombre:
        raise OperacionError(
            "El nombre de la carpeta de la plantilla es obligatorio."
        )
    if (
        "/" in dir_plantilla_nombre
        or "\\" in dir_plantilla_nombre
        or ".." in dir_plantilla_nombre
    ):
        raise OperacionError(
            "El nombre de la carpeta de la plantilla no puede contener "
            f"separadores ni '..': {dir_plantilla_nombre!r}."
        )
    if not plantillas_dir.is_dir():
        raise OperacionError(
            f"No se encontro la carpeta de plantillas: {plantillas_dir}."
        )
    dir_plantilla = plantillas_dir / dir_plantilla_nombre
    # La ruta final (con symlinks resueltos) tiene que quedar dentro de
    # la carpeta de plantillas: un symlink no puede salir de ella.
    if dir_plantilla.resolve().parent != plantillas_dir.resolve():
        raise OperacionError(
            "La carpeta de la plantilla queda fuera de la carpeta de "
            f"plantillas: {dir_plantilla}. No se permite."
        )
    if not dir_plantilla.is_dir():
        raise OperacionError(
            f"No se encontro la plantilla: {dir_plantilla}. "
            "Verifica la carpeta de plantillas y el nombre de la subcarpeta."
        )
    return dir_plantilla


def proc_copiar_carpeta(origen: Path, destino: Path) -> Path:
    """Copia ``origen`` a ``destino``, partiendo limpio.

    Cada preview y cada apply parten limpio: si ``destino`` ya existe (de
    un trabajo anterior), se borra antes de copiar.

    Args:
        origen: la carpeta que se copia.
        destino: la carpeta destino (dentro del workdir).

    Returns:
        La carpeta ``destino``.
    """
    if destino.exists():
        shutil.rmtree(destino)
    shutil.copytree(origen, destino)
    return destino


def proc_listar_plantillas(
    plantillas_dir: Path,
) -> tuple[list[dict[str, Any]], str | None]:
    """Las plantillas de una carpeta (las subcarpetas con ``manifest.json``).

    Es la logica del listado que muestra la SPA: es tolerante, nunca lanza
    por una carpeta caida. Si la carpeta no existe o no se puede leer,
    devuelve ``([], aviso)`` (el aviso dice el motivo); si la carpeta se
    cae a mitad del recorrido, se salta la entrada y se sigue con las demas.

    No valida el manifest completo (como ``main``: la validacion la hace la
    prevision al clonar): aqui solo se necesita que el fichero sea un dict
    para leer sus campos.

    Args:
        plantillas_dir: la carpeta con las plantillas (ya resuelta).

    Returns:
        La tupla ``(plantillas, aviso)``: las plantillas ordenadas por
        nombre de carpeta (``{"carpeta", "base", "codigo", "nombre",
        "descripcion", "minimos"}``) y el aviso si la carpeta no se pudo
        leer (``None`` si no hay nada que avisar).
    """
    try:
        es_directorio = plantillas_dir.is_dir()
    except OSError as exc:  # share de red sin responder
        logger.warning(
            "plantillas: no se puede leer %s (%s: %s)",
            plantillas_dir,
            type(exc).__name__,
            exc,
        )
        return [], f"No se puede acceder a la ruta de plantillas: {exc}"
    if not es_directorio:
        return [], f"Directorio no existe: {plantillas_dir}"

    try:
        entradas = sorted(plantillas_dir.iterdir())
    except OSError as exc:
        logger.warning(
            "plantillas: no se puede listar %s (%s: %s)",
            plantillas_dir,
            type(exc).__name__,
            exc,
        )
        return [], f"No se puede listar la ruta de plantillas: {exc}"

    plantillas: list[dict[str, Any]] = []
    for entry in entradas:
        try:
            if not entry.is_dir():
                continue
        except OSError:
            # La share se ha caido a mitad del recorrido: se salta la
            # entrada y se sigue con las demas.
            continue
        manifest_path = entry / "manifest.json"
        if not manifest_path.is_file():
            continue
        try:
            data = json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception as exc:  # manifest roto: se loggea y se salta
            logger.warning(
                "plantillas: manifest invalido en %s (%s: %s)",
                manifest_path,
                type(exc).__name__,
                exc,
            )
            continue
        if not isinstance(data, dict):
            logger.warning(
                "plantillas: manifest en %s no es un dict (es %s)",
                manifest_path,
                type(data).__name__,
            )
            continue
        plantillas.append(
            {
                "carpeta": entry.name,
                "base": data.get("base", 0),
                "codigo": data.get("codigo", ""),
                "nombre": data.get("nombre", ""),
                "descripcion": str(data.get("descripcion", "") or ""),
                "minimos": data.get("minimos", {}),
            }
        )

    logger.info(
        "plantillas: %d plantilla(s) listada(s) en %s",
        len(plantillas),
        plantillas_dir,
    )
    return plantillas, None


def _entrada_bloque_plc(item: Any) -> dict[str, Any] | None:
    """Normaliza una entrada de la cache de bloques del PLC.

    Dict -> como esta; ``str`` (formato legacy) -> ``{"nombre": s,
    "numero": None}``; lo demas -> ``None`` (se descarta).
    """
    if isinstance(item, dict):
        return item
    if isinstance(item, str):
        return {"nombre": item, "numero": None}
    return None


def proc_detectar_colisiones(
    dicc_bloques: dict[str, str],
    bloques_plc: list[Any] | None,
) -> tuple[list[str], dict[str, str]]:
    """Cruza los nombres post-rename contra los bloques del PLC.

    Cualquier valor de ``dicc_bloques`` que ya exista en el PLC es una
    colision: o por nombre exacto, o por la tupla ``(prefijo_upper,
    numero)`` (match por numero — el numero del bloque nuevo coincide con el
    de un bloque del PLC; el prefijo alfabetico debe coincidir,
    ``FC100`` != ``OB100``, porque FC/FB/DB/OB/UDT coexisten con el mismo
    numero en TIA Portal). TIA Portal fallaria el import en ambos casos.

    Args:
        dicc_bloques: los reemplazamientos de bloques de la clonacion
            (``procesos.clonacion``).
        bloques_plc: el escaneo de bloques del PLC (``{"nombre", "numero"}``
            o, en formato legacy, ``str``); ``None`` si la cache no esta
            inicializada.

    Returns:
        La tupla ``(colisiones, colisiones_con)``: los nombres que
        colisionan y el identificador del bloque del PLC que produjo cada
        colision.
    """
    if bloques_plc is None:
        logger.warning(
            "[proc_detectar_colisiones] bloques_plc=None; el FB deberia abortar."
        )
        return (
            [
                "Cache de bloques PLC no inicializado "
                "(escanea primero con 'Escanear bloques PLC')"
            ],
            {},
        )

    (
        nombres_plc,
        tipo_numero_plc,
        id_por_nombre,
        id_por_tipo_numero,
    ) = _indice_bloques_plc(bloques_plc)

    return _cruzar_colisiones(
        dicc_bloques, nombres_plc, tipo_numero_plc, id_por_nombre, id_por_tipo_numero
    )


def _indice_bloques_plc(
    bloques_plc: list[Any],
) -> tuple[
    set[str],
    set[tuple[str, int]],
    dict[str, str],
    dict[tuple[str, int], str],
]:
    """Los indices de un escaneo de bloques del PLC.

    Returns:
        La tupla ``(nombres_plc, tipo_numero_plc, id_por_nombre,
        id_por_tipo_numero)``: los nombres validos, las tuplas
        ``(prefijo_upper, numero)``, y el identificador del bloque para cada
        uno. El orden de insercion de ``id_por_nombre`` y
        ``id_por_tipo_numero`` es el del escaneo.
    """
    nombres_plc: set[str] = set()
    tipo_numero_plc: set[tuple[str, int]] = set()
    id_por_nombre: dict[str, str] = {}
    id_por_tipo_numero: dict[tuple[str, int], str] = {}
    for item in bloques_plc:
        if (entrada := _entrada_bloque_plc(item)) is None:
            continue
        nombre_raw = entrada.get("nombre")
        nombre = str(nombre_raw) if nombre_raw else ""
        numero_raw = entrada.get("numero")
        if isinstance(numero_raw, bool):
            continue
        if isinstance(numero_raw, int):
            numero: int | None = numero_raw
        elif isinstance(numero_raw, str) and numero_raw.isdigit():
            numero = int(numero_raw)
        else:
            numero = None
        ident = nombre if nombre else (str(numero) if numero is not None else "")
        if not ident:
            continue
        if nombre and nombre not in nombres_plc:
            nombres_plc.add(nombre)
            id_por_nombre[nombre] = ident
        prefijo_para_tipo: str | None = None
        num_para_tipo: int | None = numero
        if nombre:
            m_plc = PREFIJO_NUMERO.match(nombre)
            if m_plc:
                prefijo_para_tipo = m_plc.group(1).upper()
                if num_para_tipo is None:
                    num_para_tipo = int(m_plc.group(2))
        if prefijo_para_tipo and num_para_tipo is not None:
            clave_tipo_num = (prefijo_para_tipo, num_para_tipo)
            if clave_tipo_num not in tipo_numero_plc:
                tipo_numero_plc.add(clave_tipo_num)
                id_por_tipo_numero[clave_tipo_num] = ident
    return nombres_plc, tipo_numero_plc, id_por_nombre, id_por_tipo_numero


def _cruzar_colisiones(
    dicc_bloques: dict[str, str],
    nombres_plc: set[str],
    tipo_numero_plc: set[tuple[str, int]],
    id_por_nombre: dict[str, str],
    id_por_tipo_numero: dict[tuple[str, int], str],
) -> tuple[list[str], dict[str, str]]:
    """Cruza los nombres post-rename contra los indices de bloques del PLC."""
    colisiones: list[str] = []
    colisiones_con: dict[str, str] = {}
    colisiones_vistas: set[str] = set()
    for clave, valor in dicc_bloques.items():
        if clave.startswith("S7_BlockNumber") or clave.isdigit() or clave.endswith("_"):
            continue
        if valor in colisiones_vistas:
            continue
        if valor in nombres_plc:
            colisiones.append(valor)
            colisiones_con[valor] = id_por_nombre[valor]
            colisiones_vistas.add(valor)
            continue
        m = PREFIJO_NUMERO.match(valor)
        if m:
            prefijo = m.group(1).upper()
            numero_valor = int(m.group(2))
            clave_tipo_num = (prefijo, numero_valor)
            if clave_tipo_num in tipo_numero_plc:
                colisiones.append(valor)
                colisiones_con[valor] = id_por_tipo_numero[clave_tipo_num]
                colisiones_vistas.add(valor)
    return colisiones, colisiones_con


def proc_validar_dependencias(
    dependencias: list[str],
    bloques_plc: list[Any] | None,
) -> list[str]:
    """Las dependencias del manifest que no estan en el PLC.

    Cada dependencia declarada debe coincidir con el nombre de un bloque ya
    existente en el PLC (match por nombre exacto, case-sensitive, y **no**
    por prefijo+numero: el operario declara bloques externos con su nombre
    completo canonico TIA, y TIA Portal resuelve los imports por nombre
    completo, no por tipo+numero).

    Args:
        dependencias: las dependencias declaradas en el manifest.
        bloques_plc: el escaneo de bloques del PLC (``{"nombre", ...}`` o
            ``str`` legacy); ``None`` si la cache no esta inicializada.

    Returns:
        Las dependencias ausentes (``[]`` si todas estan presentes; si
        ``bloques_plc`` es ``None``, todas las dependencias, porque el
        estado del PLC es desconocido).
    """
    if not dependencias:
        return []

    if bloques_plc is None:
        logger.warning(
            "[proc_validar_dependencias] bloques_plc=None; "
            "todas las dependencias iran a 'faltantes'."
        )
        return list(dependencias)

    nombres_plc: set[str] = set()
    for item in bloques_plc:
        if isinstance(item, dict):
            nombre_raw = item.get("nombre")
            if isinstance(nombre_raw, str) and nombre_raw:
                nombres_plc.add(nombre_raw)
        elif isinstance(item, str) and item:
            nombres_plc.add(item)

    faltantes: list[str] = []
    for dependencia in dependencias:
        if dependencia not in nombres_plc:
            faltantes.append(dependencia)
    return faltantes


def proc_generar_previstos(
    dir_plantilla_copia: Path,
    dicc_bloques: dict[str, str],
    colisiones: list[str],
    colisiones_con: dict[str, str],
) -> list[dict[str, str]]:
    """Los bloques que se generarian al aplicar la plantilla.

    Recorre ``dir_plantilla_copia`` y emite **una entry por bloque**: cada
    bloque TIA vive en 2 archivos (``.s7dcl`` + ``.s7res``, mismo stem) y se
    agrupan en una sola entry (la clave es el stem del stem viejo, sin
    extension). Solo se emiten archivos de bloque TIA
    (``EXTENSIONES_BLOQUE``): el ``manifest.json``, el XML de variables PLC
    y los ``.scl``/``.awl`` no son bloques y no aparecen.

    No escribe en disco: solo construye la lista.

    Args:
        dir_plantilla_copia: la copia de la plantilla.
        dicc_bloques: los reemplazamientos de bloques de la clonacion
            (``procesos.clonacion``).
        colisiones: los nombres que colisionan
            (``proc_detectar_colisiones``).
        colisiones_con: el identificador del bloque del PLC que produce
            cada colision.

    Returns:
        La lista de ``{"nombre_original", "nombre_nuevo", "estado"}``
        ordenada por ``nombre_nuevo`` ascendente (casefold sobre el stem
        viejo). ``estado`` es ``"OK"``, o ``"DUPLICADO - <id>"`` si
        ``nombre_nuevo`` esta en ``colisiones`` (``"DUPLICADO"`` sin id).
    """
    archivos_por_stem: dict[str, list[Path]] = {}
    for in_path in dir_plantilla_copia.rglob("*"):
        if not in_path.is_file():
            continue
        rel_in = in_path.relative_to(dir_plantilla_copia)
        if rel_in.name == "manifest.json":
            continue
        suffix = in_path.suffix.lower()
        if suffix not in EXTENSIONES_BLOQUE:
            continue
        archivos_por_stem.setdefault(in_path.stem, []).append(in_path)

    bloques: list[dict[str, str]] = []
    for stem_viejo in sorted(archivos_por_stem, key=str.casefold):
        nuevo_stem = proc_aplicar_diccionario(stem_viejo, dicc_bloques)
        if nuevo_stem in colisiones:
            ident = colisiones_con.get(nuevo_stem) or ""
            estado = f"DUPLICADO - {ident}" if ident else "DUPLICADO"
        else:
            estado = "OK"
        bloques.append(
            {
                "nombre_original": stem_viejo,
                "nombre_nuevo": nuevo_stem,
                "estado": estado,
            }
        )
    return bloques
