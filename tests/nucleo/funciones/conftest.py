"""Los dobles de TIA y los helpers de los tests de los FB del nucleo.

Ningun test toca TIA de verdad: el modulo ``siemens_tia_scripting`` y el
portal son dobles propios.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from zc_suite.nucleo.tia import servicio as tia
from zc_suite.nucleo.tia.servicio import ServicioTIA
from zc_suite.nucleo.tia.workdir import WorkdirPreview

CABECERA_SD = """DATA_BLOCK "DB10"
{ S7_BlockTitle := "MLC_t1"
  S7_BlockComment := "MLC_c1" }
"""

RES_S7 = """MultiLingualTexts:
  - id: MLC_t1
    es-ES: "El titulo"
  - id: MLC_c1
    es-ES: "El comentario"
"""


# ── dobles de test ─────────────────────────────────────────────────────────


class _ResultadoFalso:
    """El ``ExecutionResult`` de una compilacion, sin el SDK."""

    def __init__(self, errores: list[str]) -> None:
        self._errores = list(errores)

    def get_result_state(self) -> int:
        return 20 if self._errores else 0

    def get_errors(self) -> list[str]:
        return list(self._errores)

    def get_warnings(self) -> list[str]:
        return []

    def get_information(self) -> list[str]:
        return []

    def get_all_messages(self) -> list[str]:
        return list(self._errores)


class BloqueFalso:
    def __init__(self, nombre: str, ruta: str = "") -> None:
        self._nombre = nombre
        self._ruta = ruta
        self.propiedades = {"Number": "10", "ProgrammingLanguage": "DB"}
        self.exportado = False
        #: Las llamadas a ``set_property``: (propiedad, valor).
        self.llamadas: list[tuple[str, str]] = []
        #: Si no es None, ``compile()`` lanza esa excepcion.
        self.fallo_compilar: Exception | None = None
        #: Errores que trae el ``ExecutionResult`` de ``compile()``.
        self.errores_compilacion: list[str] = []

    def get_name(self) -> str:
        return self._nombre

    def get_path(self) -> str:
        return self._ruta

    def get_properties(self) -> list[str]:
        return list(self.propiedades)

    def get_property(self, name: str) -> Any:
        if name == "Name":
            return self._nombre
        return self.propiedades.get(name)

    def set_property(self, name: str, value: str) -> int:
        self.llamadas.append((name, value))
        if name == "Name":
            self._nombre = value
        else:
            self.propiedades[name] = value
        return 0

    def is_consistent(self) -> bool:
        return True

    def compile(self) -> _ResultadoFalso:
        if self.fallo_compilar is not None:
            raise self.fallo_compilar
        return _ResultadoFalso(self.errores_compilacion)

    def export(
        self,
        target_directory_path: str,
        export_format: str = "SimaticSD",
        keep_folder_structure: bool = False,
    ) -> None:
        self.exportado = True
        destino = Path(target_directory_path)
        if keep_folder_structure and self._ruta:
            destino = destino / self._ruta
        destino.mkdir(parents=True, exist_ok=True)
        base = destino / self._nombre
        base.with_suffix(".s7dcl").write_text(CABECERA_SD, encoding="utf-8")
        base.with_suffix(".s7res").write_text(RES_S7, encoding="utf-8")


class TablaFalsa:
    def __init__(self, nombre: str) -> None:
        self._nombre = nombre

    def get_name(self) -> str:
        return self._nombre

    def get_path(self) -> str:
        return ""


class PlcFalso:
    def __init__(self, bloques: list[BloqueFalso] | None = None) -> None:
        self.bloques = bloques or []
        self.tablas = [TablaFalsa("2000_Disp_ED")]
        #: Llamadas a ``import_blocks``: los argumentos que recibio.
        self.importaciones: list[dict[str, Any]] = []

    def get_name(self) -> str:
        return "ZC_PLC_STD"

    def get_program_blocks(self) -> list[BloqueFalso]:
        return self.bloques

    def get_plc_tag_tables(self) -> list[TablaFalsa]:
        return self.tablas

    def get_user_data_types(self) -> list[Any]:
        return []

    def import_blocks(
        self,
        import_root_directory: str,
        target_folder_path: str | None = None,
    ) -> None:
        self.importaciones.append(
            {
                "import_root_directory": import_root_directory,
                "target_folder_path": target_folder_path,
            }
        )


class ProyectoFalso:
    def __init__(self, plc: PlcFalso) -> None:
        self.plc = plc
        self.transacciones: list[tuple[str, Any]] = []

    def get_plcs(self) -> list[PlcFalso]:
        return [self.plc]

    def get_property(self, name: str) -> Any:
        if name == "Name":
            return "ZC_PLC_STD"
        if name == "Path":
            return "D:\\Proyectos\\ZC_PLC_STD.ap21"
        return None

    def start_transaction(self, undo_text: str, dialog_text: str) -> None:
        self.transacciones.append(("start", undo_text))

    def end_transaction(self, rollback: bool | None = None) -> None:
        self.transacciones.append(("end", rollback))


class PortalFalso:
    def __init__(self, proyecto: ProyectoFalso) -> None:
        self.proyecto = proyecto

    def get_process_id(self) -> int:
        return 4242

    def get_project(self) -> ProyectoFalso:
        return self.proyecto

    def detach(self) -> None:
        pass


class TsFalso:
    class Enums:
        class PortalMode:
            AnyUserInterface = "cualquier"
            WithGraphicalUserInterface = "con_gui"
            WithoutGraphicalUserInterface = "sin_gui"

    def __init__(self, version: str, plc: PlcFalso) -> None:
        self.version = version
        self.portal = PortalFalso(ProyectoFalso(plc))

    def get_installed_bundles(self) -> list[Any]:
        class _Bundle:
            def __init__(self, titulo: str) -> None:
                self._titulo = titulo

            def get_title(self) -> str:
                return self._titulo

        return [_Bundle(f"Siemens TIA Portal {self.version}")]

    def attach_portal(self, portal_mode: str | None = None) -> PortalFalso:
        return self.portal

    def open_portal(self, portal_mode: str | None = None) -> PortalFalso:
        return self.portal

    def set_logging(self, path: str, console: bool) -> None:
        pass


# ── helpers ─────────────────────────────────────────────────────────────────


def _servicio(version: str) -> tuple[Any, Any, list[BloqueFalso], list[Any]]:
    """Servicio con un TIA falso de la version dada, ya conectado."""
    bloques = [BloqueFalso("DB10", "0_Sistema"), BloqueFalso("OB1_MAIN")]
    ts = TsFalso(version, PlcFalso(bloques))
    eventos: list[tuple[str, dict[str, Any]]] = []
    servicio = ServicioTIA(
        publicador=lambda tipo, carga: eventos.append((tipo, carga)),
        cargador=lambda: ts,
    )
    # Los trabajos tocaran el portal: hace falta conectar antes.
    job_id = servicio.lanzar(tia.conectar)
    _esperar_job(eventos, job_id)
    return servicio, ts, bloques, eventos


def _esperar_job(eventos: list[tuple[str, dict[str, Any]]], job_id: str) -> dict[str, Any]:
    """Espera al evento de fin del trabajo indicado."""
    limite = time.monotonic() + 5.0
    while time.monotonic() < limite:
        for tipo, carga in list(eventos):
            if tipo == "job" and carga["job"] == job_id:
                return carga
        time.sleep(0.005)
    raise AssertionError(f"El trabajo {job_id} no termino.")


def _pasos(eventos: list[tuple[str, dict[str, Any]]]) -> list[str]:
    """Los identificadores de los pasos del ultimo trabajo."""
    for tipo, carga in reversed(eventos):
        if tipo == "progress":
            return [etapa["id"] for etapa in carga["stages"]]
    return []


# ── fixtures ────────────────────────────────────────────────────────────────


@pytest.fixture
def esperar_job() -> Callable[[list[tuple[str, dict[str, Any]]], str], dict[str, Any]]:
    """Espera al evento de fin de un trabajo."""
    return _esperar_job


@pytest.fixture
def pasos() -> Callable[[list[tuple[str, dict[str, Any]]]], list[str]]:
    """Los identificadores de los pasos del ultimo trabajo."""
    return _pasos


@pytest.fixture
def entorno(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Any:
    """Servicio con un TIA V21, con eventos y limpieza."""
    servicio, ts, bloques, eventos = _servicio("V21.0")
    monkeypatch.setattr(
        "zc_suite.nucleo.funciones.bloques.preparar.workdir_editor_bloques",
        lambda: WorkdirPreview(base=tmp_path / "editor_bloques"),
    )
    monkeypatch.setattr(
        "zc_suite.nucleo.funciones.bloques.aplicar.workdir_editor_bloques",
        lambda: WorkdirPreview(base=tmp_path / "editor_bloques"),
    )
    yield servicio, ts, bloques, eventos
    servicio.parar()


@pytest.fixture
def entorno_v18(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Any:
    """Servicio con un TIA V18: no exporta en SimaticSD."""
    servicio, ts, bloques, eventos = _servicio("V18.0")
    monkeypatch.setattr(
        "zc_suite.nucleo.funciones.bloques.preparar.workdir_editor_bloques",
        lambda: WorkdirPreview(base=tmp_path / "editor_bloques"),
    )
    monkeypatch.setattr(
        "zc_suite.nucleo.funciones.bloques.aplicar.workdir_editor_bloques",
        lambda: WorkdirPreview(base=tmp_path / "editor_bloques"),
    )
    yield servicio, ts, bloques, eventos
    servicio.parar()
