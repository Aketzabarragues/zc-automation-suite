"""zc_suite.nucleo.funciones.bloques.aplicar — aplica cambios a los bloques.

Es un **FB**: recibe el ``job``, declara sus pasos, abre las transacciones y
se ejecuta entero dentro del hilo de TIA.

Dos clases de cambios, y cada una con su transaccion:

- **Online** (``Name``, ``Number``): ``set_property`` de TIA, en una sola
  transaccion: si uno falla, se deshace todo el lote.
- **Offline** (``Title``, ``Comment``, ``Author``, ``Version``): solo existen
  en el XML exportado en SimaticSD, que requiere TIA V21. Se aplican despues
  de los online, sobre los ficheros exportados: compilar, exportar, editar en
  disco e importar en **otra** transaccion. El import hace match UPDATE por
  nombre, asi que se llama con los nombres nuevos, no con los viejos.
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from zc_suite.errores import OperacionError
from zc_suite.nucleo.sesion import Sesion
from zc_suite.nucleo.tia.errores import CanceladoError
from zc_suite.nucleo.tia.job import Job
from zc_suite.nucleo.tia.transaccion import transaccion
from zc_suite.nucleo.tia.workdir import workdir_editor_bloques
from zc_suite.simatic.sd.cabecera import soporta_simaticsd
from zc_suite.simatic.sd.propiedades import (
    PROPIEDADES_OFFLINE,
    editar_propiedades,
    leer_propiedades,
)
from zc_suite.tia_ops.bloques import (
    PROPIEDADES_EDITABLES,
    aplicar_cambios,
    escanear_bloques,
    validar_nombre,
    validar_numero,
)
from zc_suite.tia_ops.compilar import compilar_bloques
from zc_suite.tia_ops.exportar import exportar_bloques
from zc_suite.tia_ops.importar import importar_bloques

logger = logging.getLogger(__name__)

#: Los cambios validos de un bloque: los online mas los offline.
PROPIEDADES_CAMBIABLES: frozenset[str] = (
    frozenset(PROPIEDADES_EDITABLES) | frozenset(PROPIEDADES_OFFLINE)
)


def aplicar(
    job: Job,
    plc: str,
    cambios: dict[str, dict[str, Any]],
    sesion: Sesion,
) -> dict[str, Any]:
    """Aplica los cambios de los bloques indicados.

    ``Name`` y ``Number`` van online en una sola transaccion. ``Title``,
    ``Comment``, ``Author`` y ``Version`` viajan offline por SimaticSD:
    despues de los online, compilar, exportar, editar en disco e importar en
    otra transaccion, con el nombre nuevo de cada bloque.

    Returns:
        ``{"plc", "aplicados", "offline", "bloques"}``. ``aplicados`` es lo
        que la transaccion online confirmo (vacia sin cambios online);
        ``offline`` los nombres editados en SimaticSD; ``bloques`` el
        contenido del PLC despues de refrescar.
    """
    version = job.tia.version_tia
    # Solo los bloques que de verdad traen cambios de cada clase: un lote
    # mixto no compila ni exporta los bloques que solo cambian de nombre.
    online: dict[str, dict[str, Any]] = {}
    offline: dict[str, dict[str, Any]] = {}
    for viejo, props in cambios.items():
        props_online = {
            clave: valor for clave, valor in props.items() if clave in PROPIEDADES_EDITABLES
        }
        if props_online:
            online[viejo] = props_online
        props_offline = {
            clave: valor for clave, valor in props.items() if clave in PROPIEDADES_OFFLINE
        }
        if props_offline:
            offline[viejo] = props_offline
    con_online = bool(online)
    con_offline = bool(offline)
    nombres_nuevos = {
        viejo: str(props.get("Name", viejo)) for viejo, props in cambios.items()
    }

    pasos: list[tuple[str, str]] = [
        ("validar", "Validar los cambios"),
        ("diferencias", "Calcular las diferencias"),
    ]
    if con_online:
        pasos.append(("aplicar", "Aplicar la transacción"))
    if con_offline:
        pasos.append(("compilar", "Compilar los bloques modificados"))
        pasos.append(("exportar", "Exportar los bloques en SimaticSD"))
        pasos.append(("editar", "Editar las propiedades en disco"))
        pasos.append(("importar", "Importar los bloques modificados"))
    pasos.append(("verificar", "Verificar el resultado"))
    pasos.append(("refrescar", "Refrescar los bloques del PLC"))

    job.empezar(f"Aplicar cambios en {plc}", pasos)

    with job.paso("validar") as paso:
        _validar(cambios, version, con_online, con_offline)
        paso["detail"] = f"{len(cambios)} bloques"
    with job.paso("diferencias") as paso:
        paso["detail"] = ", ".join(sorted(cambios))

    aplicados: list[dict[str, Any]] = []
    if con_online:
        with job.paso("aplicar") as paso:
            with transaccion(job, "Editar bloques"):
                for nombre, props in online.items():
                    aplicados.append(
                        aplicar_cambios(job.tia.portal, plc, nombre, dict(props))
                    )
            paso["detail"] = f"{len(aplicados)} bloques"

    offline_hechos: list[str] = []
    if con_offline:
        offline_hechos = _fase_offline(job, plc, offline, nombres_nuevos, version)

    with job.paso("verificar") as paso:
        if con_offline:
            _verificar(job.tia.portal, plc, offline, nombres_nuevos, version)
        confirmados = len(offline_hechos) or len(aplicados)
        paso["detail"] = f"{confirmados} bloques confirmados"

    with job.paso("refrescar") as paso:
        bloques = escanear_bloques(job.tia.portal, plc)
        sesion.actualizar_bloques(plc, bloques)
        paso["detail"] = f"{len(bloques)} bloques"

    return {"plc": plc, "aplicados": aplicados, "offline": offline_hechos, "bloques": bloques}


# ── helpers ─────────────────────────────────────────────────────────────────


def _validar(
    cambios: dict[str, dict[str, Any]],
    version: str,
    con_online: bool,
    con_offline: bool,
) -> None:
    """Los cambios de entrada: que existan, que se sepan, que los valores
    sean validos y que TIA los admita."""
    if not cambios:
        raise OperacionError("No hay cambios que aplicar.")
    desconocidas = sorted(
        clave for props in cambios.values() for clave in props
        if clave not in PROPIEDADES_CAMBIABLES
    )
    if desconocidas:
        raise OperacionError(
            f"Propiedades no editables: {desconocidas}. "
            f"Editables: {sorted(PROPIEDADES_CAMBIABLES)}."
        )
    # Sin props aplicables en ningun bloque el trabajo terminaria "ok" sin
    # tocar nada: un no-op con estado ok engana a la SPA.
    if not con_online and not con_offline:
        bloques = ", ".join(f"'{nombre}'" for nombre in sorted(cambios))
        raise OperacionError(
            f"No hay cambios que aplicar: las propiedades de {bloques} "
            "estan vacias."
        )
    # Los valores se validan aqui, antes de abrir transaccion: un numero
    # invalido no debe llegar ni al portal. La normalizacion (cadena
    # numerica -> entero) la hace cambiar_propiedad en la frontera del SDK.
    for nombre, props in cambios.items():
        if "Number" in props:
            try:
                validar_numero(props["Number"])
            except OperacionError as exc:
                raise OperacionError(f"Bloque '{nombre}': {exc}") from exc
        if "Name" in props:
            try:
                validar_nombre(props["Name"])
            except OperacionError as exc:
                raise OperacionError(f"Bloque '{nombre}': {exc}") from exc
    if con_offline and not soporta_simaticsd(version):
        raise OperacionError(
            "Title, Comment, Author y Version se editan en el XML SimaticSD "
            "exportado, que necesita TIA Portal V21 o superior. "
            f"El TIA conectado es {version or 'V?'}. "
            "Cambia solo Name y Number, o conecta TIA V21 o superior."
        )


def _fase_offline(
    job: Job,
    plc: str,
    offline: dict[str, dict[str, Any]],
    nombres_nuevos: dict[str, str],
    version: str,
) -> list[str]:
    """Aplica los cambios offline y devuelve los nombres editados, ya en TIA.

    ``nombres_nuevos`` mapea nombre viejo -> nombre despues de la fase
    online: los pasos offline solo conocen los bloques por su nombre nuevo.

    El orden es fijo: compilar (los bloques tal y como quedan despues de los
    cambios online) -> exportar -> editar en disco -> importar en una
    transaccion propia. Todo fallo aborta **antes** del import: el import es
    una transaccion separada de la del online y, una confirmada, no se
    deshace.
    """
    nombres = [nombres_nuevos[viejo] for viejo in offline]
    # El editor es el workdir del editor de bloques: edicion y verificacion
    # se limpian al empezar, para que no se importe ni se compare nada de una
    # ejecucion anterior.
    editor = workdir_editor_bloques()
    editor.limpiar_edicion()
    editor.limpiar_verificacion()

    with job.paso("compilar") as paso:
        _compilar(job, plc, nombres)
        paso["detail"] = f"{len(nombres)} bloques compilados"

    with job.paso("exportar") as paso:
        _exportar(job.tia.portal, plc, editor.edicion, nombres, version)
        paso["detail"] = f"{len(nombres)} bloques exportados"

    with job.paso("editar") as paso:
        for viejo, props in offline.items():
            editar_propiedades(
                editor.edicion, nombres_nuevos[viejo], dict(props)
            )
        paso["detail"] = f"{len(offline)} bloques editados"

    with job.paso("importar") as paso:
        try:
            with transaccion(job, "Importar propiedades de bloques"):
                importar_bloques(job.tia.portal, plc, editor.edicion)
        except CanceladoError:
            # La cancelacion del operario no es un fallo: sale tal cual.
            raise
        except Exception as exc:
            # El nombre y el numero ya estan confirmados en TIA (transaccion
            # online, que no se deshace): el operario tiene que saberlo para
            # no creer que el bloque esta como estaba antes.
            raise OperacionError(
                f"Importar propiedades de bloques: {exc}. "
                "El nombre y el numero ya estan confirmados en TIA "
                "(transaccion propia, no se deshacen)."
            ) from exc
        paso["detail"] = f"{len(offline)} bloques importados"

    return nombres


def _compilar(job: Job, plc: str, nombres: list[str]) -> None:
    """Compila los bloques y aborta si alguno falla.

    El nombre y el numero ya estan confirmados en TIA (transaccion propia,
    no se deshacen): no se puede seguir con bloques rotos.
    """
    try:
        resultado = compilar_bloques(job.tia.portal, plc, nombres)
    except Exception as exc:
        raise _error_offline(nombres, f"compilar: {exc}") from exc
    if resultado["no_encontrados"]:
        raise _error_offline(
            nombres,
            f"compilar: no se encontraron {resultado['no_encontrados']} en el PLC",
        )
    if resultado["sin_cambios"]:
        logger.debug(
            "Bloques ya consistentes, sin compilar: %s", resultado["sin_cambios"]
        )
    por_nombre = {c["nombre"]: c for c in resultado["compilados"]}
    con_errores = [
        f"{nombre} ({'; '.join(por_nombre[nombre]['mensajes'])})"
        if por_nombre[nombre]["mensajes"]
        else nombre
        for nombre in resultado["con_errores"]
    ]
    fallidas = [f"{e['nombre']}: {e['error']}" for e in resultado["errores"]]
    if con_errores or fallidas:
        detalle = "; ".join(con_errores + fallidas)
        raise _error_offline(nombres, f"compilar: {detalle}")


def _exportar(
    portal: Any,
    plc: str,
    destino: Path,
    nombres: list[str],
    version: str,
) -> None:
    """Exporta los bloques en SimaticSD con la estructura de TIA."""
    try:
        resultado = exportar_bloques(
            portal,
            plc,
            destino,
            nombres,
            mantener_estructura=True,
            version_tia=version,
        )
    except Exception as exc:
        raise _error_offline(nombres, f"exportar: {exc}") from exc
    if resultado["omitidos"]:
        raise _error_offline(
            nombres, f"exportar: no se encontraron {resultado['omitidos']} en el PLC"
        )


def _verificar(
    portal: Any,
    plc: str,
    offline: dict[str, dict[str, Any]],
    nombres_nuevos: dict[str, str],
    version: str,
) -> None:
    """Re-exporta los bloques y comprueba que las propiedades llegaron."""
    nombres = [nombres_nuevos[viejo] for viejo in offline]
    carpeta = workdir_editor_bloques().verificacion
    exportar_bloques(
        portal,
        plc,
        carpeta,
        nombres,
        mantener_estructura=True,
        version_tia=version,
    )
    # ``props`` solo trae claves offline: las filtro arriba.
    for viejo, props in offline.items():
        nombre = nombres_nuevos[viejo]
        leidas = leer_propiedades(carpeta, nombre)
        diferencias = sorted(
            f"{clave}: esperado '{valor}', TIA trae '{leidas[clave]}'"
            for clave, valor in props.items()
            if leidas[clave] != str(valor)
        )
        if diferencias:
            raise _error_verificacion([nombre], diferencias)


def _error_offline(nombres: list[str], detalle: str) -> OperacionError:
    """El fallo de la fase offline, con la situacion que deja.

    El nombre y el numero ya estan confirmados en TIA en otra transaccion,
    que no se deshace: el operario tiene que saberlo para no creer que el
    bloque esta como estaba antes.
    """
    return OperacionError(
        f"Fallo al aplicar las propiedades offline de "
        f"{', '.join(nombres)}: {detalle}. "
        "El nombre y el numero ya estan confirmados en TIA "
        "(transaccion propia, no se deshacen)."
    )


def _error_verificacion(nombres: list[str], diferencias: list[str]) -> OperacionError:
    """El fallo de la verificacion: las propiedades **si** se importaron.

    La verificacion va **despues** de la transaccion de importacion
    confirmada. Decir "el nombre y el numero ya estan confirmados" (lo que
    dice ``_error_offline``) haria creer que las propiedades no llegaron:
    lo cierto es que se importaron y se confirmaron, pero al releerlas no
    coinciden con lo pedido (TIA puede normalizar el valor).
    """
    return OperacionError(
        f"Fallo al verificar las propiedades offline de "
        f"{', '.join(nombres)}: " + "; ".join(diferencias) + ". "
        "Las propiedades si se importaron y se confirmaron en TIA, pero "
        "al releerlas no coinciden con lo pedido: TIA puede haber "
        "normalizado el valor. Revisa el bloque en TIA."
    )
