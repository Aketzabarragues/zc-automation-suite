"""zc_suite.nucleo.web.rutas.plc — el PLC: listarlo, escanearlo y editar sus bloques.

Las rutas no tocan el portal: encolan un trabajo en el hilo de TIA y
responden ``202`` con su identificador. El resultado llega por el stream SSE.

El portal es un objeto COM afin a hilo: solo el hilo de TIA puede leerlo. Por
eso **toda** operacion contra TIA es un trabajo, tambien la simple lista de
PLCs.

Los trabajos guardan su resultado en la sesion (los PLCs, el escaneo del
PLC): es lo que la SPA ve al hidratarse.
"""
from __future__ import annotations

from typing import Any

from flask import Blueprint, Response, current_app, jsonify, request

from zc_suite.errores import OperacionError
from zc_suite.nucleo.funciones.bloques.aplicar import PROPIEDADES_CAMBIABLES, aplicar
from zc_suite.nucleo.funciones.bloques.preparar import preparar
from zc_suite.nucleo.funciones.plc.escanear import escanear
from zc_suite.nucleo.funciones.plc.listar_plcs import listar_plcs
from zc_suite.nucleo.sesion import CLAVE_SESION, Sesion
from zc_suite.nucleo.web.app import HTTPError, lanzar
from zc_suite.tia_ops.bloques import validar_nombre, validar_numero

rutas = Blueprint("plc", __name__, url_prefix="/api/v1/tia")


@rutas.post("/plcs/listar")
def listar() -> tuple[Response, int]:
    """Encola la lista de PLCs del proyecto abierto."""
    return lanzar(listar_plcs, sesion=_sesion())


@rutas.post("/plcs/seleccionar")
def seleccionar() -> tuple[Response, int]:
    """Selecciona un PLC y devuelve su escaneo si sigue valiendo.

    Con un escaneo fresco (de menos de 5 minutos) se devuelve tal cual. Si no
    hay escaneo, o ha caducado, se encola el escaneo: **una sola vez**, que
    es lo que evita el doble escaneo al seleccionar un PLC.

    La seleccion se aplica solo cuando la operacion termina bien: con un 409
    (hilo de TIA ocupado) la sesion queda intacta, porque cambiar de PLC
    borra los datos de area del PLC anterior. El trabajo ``escanear`` recibe
    el PLC por parametro, asi que encolarlo antes de seleccionar no hace que
    se escanee otro PLC.

    El chequeo contra la lista y la seleccion con escaneo fresco van bajo un
    solo lock de la sesion (``seleccionar_plc``): si el hilo de TIA pierde el
    portal entre medias, la seleccion no queda en una sesion vaciada. En la
    ruta 202 la seleccion va despues de encolar (para no tocar la sesion con
    un 409): ahi queda una ventana minima, cosmetica, que el siguiente GET
    corrige.
    """
    datos = _cuerpo()
    plc = str(datos.get("plc") or "").strip()
    if not plc:
        return jsonify({"error": "No se ha indicado el PLC."}), 400

    sesion = _sesion()
    conocido, escaneo = sesion.seleccionar_plc(plc)
    if not conocido:
        return jsonify({"error": f"El PLC '{plc}' no esta en la lista de PLCs."}), 400
    if escaneo is not None:
        # Sin trabajo que encolar no puede haber 409: la seleccion se aplica.
        return jsonify({"plc": plc, "escaneo": escaneo.estado()}), 200
    respuesta, codigo = lanzar(escanear, plc=plc, sesion=sesion)
    if codigo == 202:
        sesion.seleccionar(plc)
    return respuesta, codigo


@rutas.post("/plcs/<plc>/escanear")
def escanear_plc(plc: str) -> tuple[Response, int]:
    """Encola el escaneo del PLC: bloques, tablas de tags y tipos de usuario.

    Esto es el "Actualizar" de la vista: fuerza el escaneo, aunque el de la
    sesion siga en vigor.
    """
    sesion = _sesion()
    desconocido = _plc_desconocido(sesion, plc)
    if desconocido is not None:
        return desconocido
    return lanzar(escanear, plc=plc, sesion=sesion)


@rutas.post("/plcs/<plc>/bloques/preparar")
def preparar_bloques(plc: str) -> tuple[Response, int]:
    """Encola la lectura de las propiedades de los bloques indicados."""
    sesion = _sesion()
    desconocido = _plc_desconocido(sesion, plc)
    if desconocido is not None:
        return desconocido
    datos = _cuerpo()
    bloques = datos.get("bloques")
    if not isinstance(bloques, list) or not bloques:
        return jsonify({"error": "No se han indicado bloques."}), 400
    if not all(isinstance(nombre, str) and nombre.strip() for nombre in bloques):
        return jsonify({"error": "Cada bloque debe ser un nombre no vacio."}), 400
    return lanzar(preparar, plc=plc, nombres=bloques)


@rutas.post("/plcs/<plc>/bloques/editar")
def editar_bloques(plc: str) -> tuple[Response, int]:
    """Encola la aplicacion de los cambios de los bloques: nombre, numero y
    propiedades de cabecera (Title, Comment, Author, Version)."""
    sesion = _sesion()
    desconocido = _plc_desconocido(sesion, plc)
    if desconocido is not None:
        return desconocido
    datos = _cuerpo()
    cambios = datos.get("cambios") or {}
    if not isinstance(cambios, dict) or not cambios:
        return jsonify({"error": "No hay cambios que aplicar."}), 400
    if not all(isinstance(props, dict) for props in cambios.values()):
        return jsonify({"error": "Cada bloque debe traer sus propiedades."}), 400
    desconocidas = sorted(
        clave
        for props in cambios.values()
        for clave in props
        if clave not in PROPIEDADES_CAMBIABLES
    )
    if desconocidas:
        return jsonify(
            {
                "error": (
                    f"Propiedades no editables: {desconocidas}. "
                    f"Editables: {sorted(PROPIEDADES_CAMBIABLES)}."
                )
            }
        ), 400
    # Los valores se validan aqui, antes de encolar: el operario recibe un
    # 400 accionable en vez de un trabajo que falla por el stream SSE. La
    # misma regla la repite el FB antes de la transaccion y la frontera del
    # SDK antes de set_property.
    valores_invalidos: list[str] = []
    for nombre, props in cambios.items():
        if "Number" in props:
            try:
                validar_numero(props["Number"])
            except OperacionError as exc:
                valores_invalidos.append(f"Bloque '{nombre}': {exc}")
        if "Name" in props:
            try:
                validar_nombre(props["Name"])
            except OperacionError as exc:
                valores_invalidos.append(f"Bloque '{nombre}': {exc}")
    if valores_invalidos:
        return jsonify({"error": "; ".join(valores_invalidos)}), 400
    return lanzar(aplicar, plc=plc, cambios=cambios, sesion=_sesion())


def _cuerpo() -> dict[str, Any]:
    """El cuerpo JSON de la peticion, que debe ser un objeto.

    Raises:
        HTTPError: ``400`` si el cuerpo no es un objeto JSON.
    """
    datos = request.get_json(silent=True)
    if datos is None:
        return {}
    if not isinstance(datos, dict):
        raise HTTPError("El cuerpo de la peticion debe ser un objeto JSON.", 400)
    return datos


def _plc_desconocido(sesion: Sesion, plc: str) -> tuple[Response, int] | None:
    """``400`` si el PLC no esta en la lista de la sesion, si ``None`` si vale.

    Solo se valida contra la lista cuando ya hay alguna: una sesion sin
    listar bloquearia la operacion de un PLC valido.
    """
    nombres = {str(item.get("nombre") or "") for item in sesion.plcs}
    if nombres and plc not in nombres:
        return jsonify({"error": f"El PLC '{plc}' no esta en la lista de PLCs."}), 400
    return None


def _sesion() -> Sesion:
    """La sesion de la app.

    Raises:
        HTTPError: si la sesion no esta registrada.
    """
    valor = current_app.config.get(CLAVE_SESION)
    if valor is None:
        raise HTTPError("La sesion no esta registrada.", 500)
    return valor


def registrar(app: Any) -> None:
    """Monta las rutas del PLC en la app."""
    app.register_blueprint(rutas)
