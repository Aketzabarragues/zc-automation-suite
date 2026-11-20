r"""Smoke de la edicion de propiedades de un bloque (fase offline).

Cambia las propiedades de cabecera de un bloque (``Title``, ``Comment``,
``Author``, ``Version``) por la via offline: exporta el bloque a SimaticSD,
edita el ``.s7dcl``/``.s7res`` en disco y reimporta en TIA. Necesita TIA
Portal **V21 o superior**: en V18 no existe la exportacion en SimaticSD.

El smoke recorre el FB real (``nucleo/funciones/bloques/aplicar.py``), con sus
mismos pasos: compilar, exportar, editar, importar y verificar.

Este smoke **ESCRIBE en el proyecto de TIA**. Solo contra un proyecto de
PRUEBA, y el proyecto no se guarda despues. Lo lanza el operario.

No forma parte de la suite de pytest: vive fuera de la recogida, en
``scripts/smoke/``.

Uso (PowerShell, desde la raiz del repo):

    # Leer las propiedades de cabecera de un bloque (no escribe nada).
    python scripts\smoke\bloques_editar.py --leer --plc ZC_PLC_STD `
        --bloque DB10

    # Cambiar el titulo y el comentario (escribe en TIA).
    python scripts\smoke\bloques_editar.py --plc ZC_PLC_STD `
        --bloque DB10 --titulo "Titulo de prueba" --comentario "Comentario de prueba"

    # Cambiar tambien el autor y la version.
    python scripts\smoke\bloques_editar.py --plc ZC_PLC_STD `
        --bloque DB10 --autor "HCR" --version "2.0"
"""

from __future__ import annotations

import argparse
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "backend"))

from zc_suite.nucleo.funciones.bloques.aplicar import aplicar  # noqa: E402
from zc_suite.nucleo.sesion import Sesion  # noqa: E402
from zc_suite.nucleo.tia import servicio as tia  # noqa: E402
from zc_suite.nucleo.tia.eventos import BusEventos  # noqa: E402
from zc_suite.nucleo.tia.servicio import ServicioTIA  # noqa: E402
from zc_suite.simatic.sd.propiedades import leer_propiedades  # noqa: E402
from zc_suite.tia_ops.exportar import exportar_bloques  # noqa: E402


def _argumentos() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Smoke de la edicion offline de propiedades de un bloque (escribe)."
    )
    modo = parser.add_mutually_exclusive_group(required=True)
    modo.add_argument("--leer", action="store_true", help="Solo lee las propiedades.")
    modo.add_argument("--editar", action="store_true", help="Cambia las propiedades.")
    parser.add_argument("--plc", required=True, help="Nombre del PLC.")
    parser.add_argument("--bloque", required=True, help="Nombre del bloque.")
    parser.add_argument("--titulo", default="", help="Titulo nuevo (Title).")
    parser.add_argument("--comentario", default="", help="Comentario nuevo (Comment).")
    parser.add_argument("--autor", default="", help="Autor nuevo (Author).")
    parser.add_argument("--version", default="", help="Version nueva (Version).")
    return parser.parse_args()


def _esperar(bus: BusEventos, job_id: str, timeout: float = 600.0) -> dict[str, Any]:
    """Espera al evento de fin del trabajo indicado."""
    suscriptor = bus.suscribir()
    try:
        limite = time.monotonic() + timeout
        while time.monotonic() < limite:
            evento = suscriptor.siguiente(timeout=1.0)
            if evento is None or evento.get("type") != "job":
                continue
            if evento.get("job") == job_id:
                return evento
        raise TimeoutError(f"El trabajo {job_id} no ha terminado en {timeout} s.")
    finally:
        suscriptor.cerrar()


def _cambios(argumentos: argparse.Namespace) -> dict[str, dict[str, str]]:
    """Los cambios de cabecera pedidos, por bloque."""
    cambios: dict[str, dict[str, str]] = {}
    for propiedad, valor in (
        ("Title", argumentos.titulo),
        ("Comment", argumentos.comentario),
        ("Author", argumentos.autor),
        ("Version", argumentos.version),
    ):
        if valor:
            cambios.setdefault(argumentos.bloque, {})[propiedad] = valor
    return cambios


def _trabajo_leer(job: Any, plc: str, bloque: str) -> dict[str, Any]:
    """Trabajo de smoke: exporta el bloque y lee sus propiedades."""
    job.empezar("Smoke de propiedades", [("leer", "Leer las propiedades")])
    with job.paso("leer") as paso:
        with tempfile.TemporaryDirectory(prefix="zc_smoke_") as temporal:
            exportar_bloques(
                job.tia.portal,
                plc,
                temporal,
                [bloque],
                mantener_estructura=True,
                version_tia=job.tia.version_tia,
            )
            propiedades = leer_propiedades(temporal, bloque)
        paso["detail"] = bloque
    return {"propiedades": propiedades}


def main() -> int:
    """Conecta y lee o cambia las propiedades de cabecera de un bloque."""
    argumentos = _argumentos()
    cambios = _cambios(argumentos)
    if argumentos.editar and not cambios:
        print("No has pedido ningun cambio: usa --titulo, --comentario, --autor o --version.")
        return 1

    bus = BusEventos()
    servicio = ServicioTIA(publicador=bus.publicar)
    servicio.arrancar()

    try:
        print(f"PLC: {argumentos.plc}   bloque: {argumentos.bloque}")
        print("Conectando con TIA Portal (attach)...")
        job_id = servicio.lanzar(tia.conectar)
        conexion = _esperar(bus, job_id)
        print(f"  conexion: {conexion['estado']}  {conexion.get('error') or ''}")
        if conexion["estado"] != "ok":
            print("\nNo hay conexion. Abre TIA Portal con el proyecto de prueba.")
            return 1
        print(f"  TIA: {servicio.version_tia}")

        job_id = servicio.lanzar(
            _trabajo_leer,
            plc=argumentos.plc,
            bloque=argumentos.bloque,
        )
        lectura = _esperar(bus, job_id)
        if lectura["estado"] != "ok":
            print(f"\n  ERROR: {lectura.get('error')}")
            return 1
        print("\n--- propiedades actuales ---")
        for clave, valor in lectura["resultado"]["propiedades"].items():
            print(f"  {clave:<8} {valor or '-'}")

        if argumentos.leer:
            return 0

        print("\n--- aplicando cambios (escribe en TIA) ---")
        for bloque, props in cambios.items():
            for clave, valor in props.items():
                print(f"  {bloque}.{clave} = {valor}")
        job_id = servicio.lanzar(
            aplicar,
            plc=argumentos.plc,
            cambios=cambios,
            sesion=Sesion(),
        )
        aplicacion = _esperar(bus, job_id)
        if aplicacion["estado"] != "ok":
            print(f"\n  ERROR: {aplicacion.get('error')}")
            return 1
        resultado = aplicacion["resultado"]
        print(f"  aplicados: {resultado['aplicados']}")
        print(f"  offline:   {resultado['offline']}")

        job_id = servicio.lanzar(
            _trabajo_leer,
            plc=argumentos.plc,
            bloque=argumentos.bloque,
        )
        lectura = _esperar(bus, job_id)
        if lectura["estado"] != "ok":
            print(f"\n  ERROR al releer: {lectura.get('error')}")
            return 1
        print("\n--- propiedades tras el cambio ---")
        for clave, valor in lectura["resultado"]["propiedades"].items():
            print(f"  {clave:<8} {valor or '-'}")
        print("\nComprueba en TIA que el bloque quedo con estos valores.")
        return 0
    finally:
        servicio.parar()


if __name__ == "__main__":
    raise SystemExit(main())
