"""zc_suite.areas.alimentacion.sincronizacion_comun — lo comun de los FB de sync.

Lo que los cuatro FB de alimentacion (dispositivos, entidades, procesos y
crear) se copian entre si, en un solo sitio:

- **El estado de las transacciones**: los tres estados (confirmada, revertida
  y no ejecutada), el estado inicial data-driven por nombres y el resumen
  exacto que va al final del mensaje de fallo.
- **La compilacion fuera de transaccion**: :func:`datos_compilacion` hace
  todo el flujo: llama al compilador (los FB lo lanzan fuera de la
  transaccion, porque TIA no la admite dentro), registra el resultado en el
  log y devuelve los **datos** de la compilacion (``ok``, ``error`` y
  ``detalle``). Un fallo **no** tumba el trabajo. Los errores y la excepcion
  del compilador se registran en nivel ``error`` y los avisos de TIA en
  ``warning``; el registro lleva ``extra={"detalle": ...}`` con
  :func:`detalle_compilacion` (todos los mensajes de TIA, no solo el
  primero), para que la consola lo muestre completo.
  :func:`compilar_con_aviso` es su envoltorio que solo devuelve el detalle,
  para los FB que no necesitan mas.
- **Los avisos de lo que no se pudo comparar**: :func:`aviso_xml_ausente` y
  :func:`aviso_xml_corrupto` son el unico texto de esos avisos, compartido
  por los tres dominios.
- **Las operaciones de N_MAX** que hay que aplicar en linea:
  :func:`calcular_operaciones_n_max` las calcula a partir del diff del
  N_MAX, con el mismo criterio en los tres dominios.
- **Los helpers de texto y rutas** que los FB de sync se repiten:
  :func:`mensaje_corto` (el mensaje de TIA sin la ruta del bloque) y
  :func:`localizar_xml` (el XML de una tabla dentro de un export de TIA, o
  ``None`` si la tabla no esta en el export).

Es **puro respecto a TIA**: no importa ``zc_suite.nucleo.tia`` ni
``zc_suite.tia_ops``. La transaccion y la compilacion las coordinan los FB
consumidores: aqui solo se preparan datos y estados.
"""
from __future__ import annotations

import logging
from collections.abc import Callable
from pathlib import Path
from typing import Any

from zc_suite.areas.alimentacion.diferencias import DiffNMax

#: La transaccion se confirmo: TIA guardo los cambios.
ESTADO_CONFIRMADA = "confirmada"

#: La transaccion fallo y se revirtio: TIA no guardo nada.
ESTADO_REVIRTIDA = "revertida"

#: La transaccion no llego a ejecutarse.
ESTADO_NO_EJECUTADA = "no ejecutada"

#: La extension de los XML de tablas de tags.
EXTENSION_XML = ".xml"

#: El comentario del placeholder del slot 0 de los arrays: no se usa.
COMENTARIO_SLOT_CERO = "NO USAR"

#: El ``<Value>`` del slot 0 de una tabla de dispositivos: el placeholder
#: fijo de TIA. El Excel no lo admite (sus dispositivos empiezan en 1), asi
#: que el diff nunca lo tiene en ``deseado``; sin esta constante se colaba en
#: ``eliminados`` y el sync borraba la constante protegida. Clave del diff,
#: por eso es cadena.
SLOT_CERO = "0"


# ── el estado de las transacciones ──────────────────────────────────────────


def estados_iniciales(nombres: dict[str, str]) -> dict[str, dict[str, str]]:
    """El estado inicial de las transacciones de un sync, todas sin ejecutar.

    Args:
        nombres: las transacciones del sync, en el orden en que van, de clave
            a nombre. El nombre es el que se ve en el faceplate y en el
            mensaje de fallo.
    """
    return {
        clave: {
            "nombre": nombre,
            "estado": ESTADO_NO_EJECUTADA,
            "detalle": "",
        }
        for clave, nombre in nombres.items()
    }


def resumen_transacciones(transacciones: dict[str, dict[str, str]]) -> str:
    """El estado de las transacciones, en una frase, en su orden."""
    partes = [
        f"{datos['nombre']}: {datos['estado']}" for datos in transacciones.values()
    ]
    return "Transacciones: " + "; ".join(partes) + "."


def estado_confirmada(transacciones: dict[str, dict[str, str]], clave: str, detalle: str) -> None:
    """La transaccion se confirmo: TIA guardo los cambios."""
    transacciones[clave]["estado"] = ESTADO_CONFIRMADA
    transacciones[clave]["detalle"] = detalle


def estado_revertida(transacciones: dict[str, dict[str, str]], clave: str, detalle: str) -> None:
    """La transaccion fallo y se revirtio: TIA no guardo nada."""
    transacciones[clave]["estado"] = ESTADO_REVIRTIDA
    transacciones[clave]["detalle"] = detalle


def estado_no_ejecutada(transacciones: dict[str, dict[str, str]], clave: str, detalle: str) -> None:
    """La transaccion no llego a ejecutarse (sin cambios, o falta la version)."""
    transacciones[clave]["estado"] = ESTADO_NO_EJECUTADA
    transacciones[clave]["detalle"] = detalle


# ── las operaciones de N_MAX ────────────────────────────────────────────────


def calcular_operaciones_n_max(tabla: str, diff: DiffNMax) -> list[dict[str, Any]]:
    """Las operaciones de N_MAX que hay que aplicar en linea.

    Solo se proponen las constantes que **ya existen** en TIA y cuyo valor
    no coincide. Una constante que no esta en TIA no se puede cambiar: el
    cambio de valor fallaria.

    Sin XML de TIA no se propone nada: no se puede saber cual es el valor
    actual, y cambiarlo a ciegas dejaria el PLC mal dimensionado.

    Args:
        tabla: la tabla de TIA donde viven los N_MAX.
        diff: el diff de los N_MAX.

    Returns:
        La lista de ``{"tabla", "constante", "valor"}``.
    """
    return [
        {
            "tabla": tabla,
            "constante": str(fila["name"]),
            "valor": int(fila["nuevo"]),
        }
        for fila in diff.todos
        if fila["status"] == "actualizar" and str(fila["name"]) in diff.actual
    ]


# ── los avisos de lo que no se pudo comparar ────────────────────────────────


def aviso_xml_ausente(logger: logging.Logger, que: str) -> None:
    """El aviso de un recurso que no esta en TIA."""
    logger.warning(
        "%s no existe en TIA (o no se pudo exportar): no se puede comparar, "
        "no se propone ningun cambio.",
        que,
    )


def aviso_xml_corrupto(logger: logging.Logger, que: str) -> None:
    """El aviso de un recurso que existe pero no se pudo leer."""
    logger.warning(
        "%s no se pudo leer (XML corrupto): no se puede comparar, "
        "no se propone ningun cambio.",
        que,
    )


# ── la compilacion fuera de transaccion ─────────────────────────────────────


def compilar_con_aviso(
    *,
    compilador: Callable[[], dict[str, object]],
    cola: str,
    logger: logging.Logger,
) -> str:
    """El detalle de la compilacion fuera de transaccion, en un solo sitio.

    Llama a :func:`datos_compilacion` y devuelve solo la clave ``detalle``
    (``compile=OK (...)`` o ``compile=WARN``). El callable debe invocar
    **su** ``compilar_bloques`` local para que los tests puedan parchearlo.
    """
    return datos_compilacion(
        compilador=compilador,
        cola=cola,
        logger=logger,
    )["detalle"]


def texto_avisos_compilacion(resultado: dict[str, object]) -> str:
    """El cuerpo del aviso de una compilacion que solo trae avisos de TIA.

    Mismo criterio que :func:`texto_errores_compilacion`: el bloque y su
    primer aviso, sin la cola final (la pone el llamador).
    """
    detalles: list[str] = []
    for compilado in resultado["compilados"]:
        avisos = compilado.get("avisos") or []
        if avisos:
            detalles.append(
                f"{compilado['nombre']} ({mensaje_corto(str(avisos[0]))})"
            )
    return (
        "TIA reporta avisos de compilacion: "
        f"{len(detalles)} bloque(s) con avisos: " + ", ".join(detalles)
    )


def detalle_compilacion(resultado: dict[str, object]) -> str:
    """El detalle completo de una compilacion, una linea por mensaje de TIA.

    ``resultado`` es lo que devuelve ``tia_ops.compilar_bloques``. Lleva
    **todos** los mensajes, no solo el primero: los errores de cada bloque
    con errores, los avisos de cada bloque y la excepcion de cada bloque que
    ``compile()`` lanzo (``errores``). Sin nada que detallar, devuelve ``""``
    (el evento de log no lleva ``detalle``).
    """
    lineas: list[str] = []
    for compilado in resultado["compilados"]:
        for clave in ("mensajes", "avisos"):
            for mensaje in compilado.get(clave) or []:
                lineas.append(f"{compilado['nombre']}: {mensaje}")
    for fallo in resultado["errores"]:
        lineas.append(f"{fallo['nombre']}: {fallo['error']}")
    return "\n".join(lineas)


def datos_compilacion(
    *,
    compilador: Callable[[], dict[str, object]],
    cola: str,
    logger: logging.Logger,
) -> dict[str, bool | str | None]:
    """La compilacion fuera de transaccion, con aviso, devolviendo sus datos.

    Misma logica que :func:`compilar_con_aviso`, pero devuelve los **datos**
    que el llamador necesita para armar su shape observable, no solo el
    detalle: la clave ``ok`` (``True``/``False``), ``error`` (``str`` o
    ``None``) y ``detalle`` (``compile=OK (...)`` o ``compile=WARN``). Un
    fallo **no** tumba el trabajo: los cambios ya estan aplicados y el
    operario tiene que ver el aviso, no perder el sync.

    Nivel del registro: los errores de TIA y la excepcion del compilador van
    a ``logger.error`` (la consola los pinta en rojo) y los avisos de TIA
    sin errores van a ``logger.warning``; todos llevan el
    ``extra={"detalle": ...}`` completo para la consola.

    Args:
        compilador: lo que compila: devuelve el resultado de
            ``tia_ops.compilar_bloques`` o lanza.
        cola: la cola final del aviso de errores de cada FB.
        logger: donde se registran los avisos (el logger del FB).

    Returns:
        Los datos de la compilacion, con las claves ``ok``, ``error`` y
        ``detalle``.
    """
    try:
        resultado = compilador()
    except Exception as exc:
        # Es un fallo del compilador, no un aviso: nivel error. La traza
        # queda en el fichero de log; el evento SSE lleva un detalle corto
        # porque el bridge volcaria el traceback crudo a la consola del
        # operario.
        logger.error(
            "La compilacion fallo (los cambios ya estan aplicados): %s",
            exc,
            exc_info=True,
            extra={"detalle": "el traceback completo queda en el log de la app"},
        )
        return {"ok": False, "error": str(exc), "detalle": "compile=WARN"}
    if resultado["n_compilados_error"] or resultado["n_errores"]:
        error = texto_errores_compilacion(resultado) + cola
        logger.error(
            "Compilacion con errores (los cambios ya estan aplicados): %s",
            error,
            extra={"detalle": detalle_compilacion(resultado)},
        )
        return {"ok": False, "error": error, "detalle": "compile=WARN"}
    if any((c.get("avisos") or []) for c in resultado["compilados"]):
        logger.warning(
            "Compilacion con avisos: %s",
            texto_avisos_compilacion(resultado),
            extra={"detalle": detalle_compilacion(resultado)},
        )
    return {
        "ok": True,
        "error": None,
        "detalle": (
            f"compile=OK ({resultado['n_compilados_ok']} compilados, "
            f"{resultado['n_sin_cambios']} sin cambios)"
        ),
    }


def texto_errores_compilacion(resultado: dict[str, object]) -> str:
    """El cuerpo del aviso de una compilacion con errores.

    ``resultado`` es lo que devuelve ``tia_ops.compilar_bloques``: las
    listas ``compilados``, ``errores`` y ``no_encontrados`` y sus contadores.
    No se incluye la cola final: la pone el llamador (cada FB tiene la suya).
    """
    partes: list[str] = []
    con_errores = resultado["con_errores"]
    if con_errores:
        detalles: list[str] = []
        for compilado in resultado["compilados"]:
            if not compilado["tiene_errores"]:
                continue
            mensajes = compilado.get("mensajes") or []
            if mensajes:
                detalles.append(f"{compilado['nombre']} ({mensaje_corto(mensajes[0])})")
            else:
                detalles.append(compilado["nombre"])
        partes.append(f"{len(con_errores)} bloque(s) con errores: " + ", ".join(detalles))
    errores = resultado["errores"]
    if errores:
        partes.append(
            f"{len(errores)} no se pudieron compilar: "
            + ", ".join(e["nombre"] for e in errores)
        )
    no_encontrados = resultado["no_encontrados"]
    if no_encontrados:
        partes.append(
            f"{len(no_encontrados)} no encontrado(s): " + ", ".join(no_encontrados)
        )
    return "TIA reporta errores de compilacion: " + "; ".join(partes)


# ── los helpers de texto y rutas ────────────────────────────────────────────


def mensaje_corto(mensaje: str) -> str:
    """El mensaje de TIA sin la ruta del bloque.

    ``"ZC_PLC_STD > Program blocks > DB5 (DB5) > Interface > Data type Boo
    is unknown."`` queda en ``"Interface > Data type Boo is unknown."``.
    """
    partes = [parte.strip() for parte in mensaje.split(" > ")]
    for indice, parte in enumerate(partes):
        if parte.endswith(")") and "(" in parte:
            resto = partes[indice + 1 :]
            return " > ".join(resto) if resto else mensaje
    return mensaje


def localizar_xml(base: Path, tabla: str, carpeta_tia: str = "") -> Path | None:
    """Localiza el XML de una tabla dentro de un export de TIA.

    Tolera los tres layouts de export:

    - con la carpeta de TIA: ``<base>/<carpeta_tia>/<tabla>.xml`` (solo si
      ``carpeta_tia`` se pasa).
    - plano: ``<base>/<tabla>.xml``.
    - con la jerarquia de carpetas del PLC: ``<base>/<carpeta>/<tabla>.xml``.

    Args:
        base: la carpeta raiz del export.
        tabla: el nombre de la tabla, sin extension.
        carpeta_tia: la carpeta de TIA donde puede vivir la tabla; vacia,
            no se mira ahi.

    Returns:
        La ruta del XML, o ``None`` si la tabla no esta en el export.
    """
    if carpeta_tia:
        con_carpeta = base / carpeta_tia / f"{tabla}{EXTENSION_XML}"
        if con_carpeta.is_file():
            return con_carpeta
    directo = base / f"{tabla}{EXTENSION_XML}"
    if directo.is_file():
        return directo
    for encontrado in sorted(base.rglob(f"{tabla}{EXTENSION_XML}")):
        return encontrado
    return None
