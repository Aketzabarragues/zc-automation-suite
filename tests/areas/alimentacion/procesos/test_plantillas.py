"""El manifest y las validaciones de una plantilla de proceso.

El ``manifest.json`` de una plantilla TIA y las validaciones previas a la
clonacion (N_MAX del operario, colisiones con los bloques del PLC y
dependencias externas). Es logica pura: aqui no hay ni portal de TIA ni
transacciones.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from zc_suite.areas.alimentacion.procesos.plantillas import (
    ManifestInvalidoError,
    PlantillaMinimosNoCumplidosError,
    proc_copiar_carpeta,
    proc_datos_manifest,
    proc_detectar_colisiones,
    proc_generar_previstos,
    proc_leer_manifest,
    proc_listar_plantillas,
    proc_minimos_de_proceso,
    proc_resolver_plantilla,
    proc_validar_dependencias,
    proc_validar_minimos,
)
from zc_suite.errores import OperacionError, ZCError

#: Un manifest completo y valido, base para los tests.
MANIFEST_VALIDO: dict[str, object] = {
    "base": 50500,
    "codigo": "CIP1",
    "nombre": "Principal",
    "descripcion": "Plantilla de proceso de alimentacion.",
    "dependencias": ["DB1_SYS", "FC15151_ZC_MARCHA_PARO_SEC"],
    "minimos": {"N_MAX_PREAL": 10, "N_MAX_PINT": 5},
}


def _escribir_manifest(tmp_path: Path, manifest: dict[str, object]) -> Path:
    (tmp_path / "manifest.json").write_text(
        json.dumps(manifest), encoding="utf-8"
    )
    return tmp_path


def _manifest_sin(campo: str) -> dict[str, object]:
    manifest = dict(MANIFEST_VALIDO)
    del manifest[campo]
    return manifest


# ── proc_leer_manifest ──────────────────────────────────────────────────────


def test_leer_manifest_valido(tmp_path: Path) -> None:
    """Un manifest completo devuelve su dict tal cual."""
    dir_plantilla = _escribir_manifest(tmp_path, MANIFEST_VALIDO)
    manifest = proc_leer_manifest(dir_plantilla)
    assert manifest["base"] == 50500
    assert manifest["codigo"] == "CIP1"
    assert manifest["descripcion"] == "Plantilla de proceso de alimentacion."
    assert manifest["dependencias"] == ["DB1_SYS", "FC15151_ZC_MARCHA_PARO_SEC"]
    assert manifest["minimos"] == {"N_MAX_PREAL": 10, "N_MAX_PINT": 5}


def test_leer_manifest_sin_fichero(tmp_path: Path) -> None:
    """Sin manifest.json: error con la ruta de la carpeta."""
    with pytest.raises(ManifestInvalidoError) as excinfo:
        proc_leer_manifest(tmp_path)
    assert str(excinfo.value) == f"No se encontro manifest.json en: {tmp_path}"


def test_leer_manifest_json_roto(tmp_path: Path) -> None:
    """JSON no parseable: 'manifest.json invalido'."""
    (tmp_path / "manifest.json").write_text("{no es json", encoding="utf-8")
    with pytest.raises(ManifestInvalidoError) as excinfo:
        proc_leer_manifest(tmp_path)
    assert str(excinfo.value).startswith("manifest.json invalido")


@pytest.mark.parametrize(
    "campo",
    ["base", "codigo", "descripcion", "dependencias"],
)
def test_leer_manifest_campo_falta(tmp_path: Path, campo: str) -> None:
    """Cada campo obligatorio produce su error propio (texto exacto de main)."""
    dir_plantilla = _escribir_manifest(tmp_path, _manifest_sin(campo))
    with pytest.raises(ManifestInvalidoError) as excinfo:
        proc_leer_manifest(dir_plantilla)
    texto_esperado = {
        "base": "manifest.json debe contener 'base' (int).",
        "codigo": "manifest.json debe contener 'codigo' (str).",
        "descripcion": (
            "manifest.json debe contener 'descripcion' (str no vacio). "
            "Es obligatorio para mostrar la plantilla en la SPA."
        ),
        "dependencias": (
            "manifest.json debe contener 'dependencias' (list[str]). "
            "Es obligatorio para validar bloques externos en el PLC."
        ),
    }[campo]
    assert str(excinfo.value) == texto_esperado


def test_leer_manifest_base_no_int(tmp_path: Path) -> None:
    """'base' como str no vale (debe ser int)."""
    manifest = dict(MANIFEST_VALIDO, base="50500")
    dir_plantilla = _escribir_manifest(tmp_path, manifest)
    with pytest.raises(ManifestInvalidoError, match="debe contener 'base'"):
        proc_leer_manifest(dir_plantilla)


def test_leer_manifest_dependencias_elemento_vacio(tmp_path: Path) -> None:
    """'dependencias' con un string vacio no vale."""
    manifest = dict(MANIFEST_VALIDO, dependencias=["DB1_SYS", "  "])
    dir_plantilla = _escribir_manifest(tmp_path, manifest)
    with pytest.raises(
        ManifestInvalidoError, match="debe ser una lista de strings no vacios"
    ):
        proc_leer_manifest(dir_plantilla)


@pytest.mark.parametrize(
    "minimos",
    [
        5,
        "diez",
        ["N_MAX_PREAL"],
        {"N_MAX_PREAL": "abc"},
        {"N_MAX_PREAL": None},
        {"N_MAX_PREAL": 1.5},
    ],
)
def test_leer_manifest_minimos_con_forma_mala(tmp_path: Path, minimos: object) -> None:
    """'minimos' debe ser un objeto con valores enteros.

    El manifest lo edita el operario (frontera de confianza): con forma
    mala, ``proc_validar_minimos`` lanzaba ValueError, AttributeError o
    TypeError sin tipar y el trabajo lo clasificaba como inesperado
    (traceback + ERROR), cuando es un fallo esperado.
    """
    manifest = dict(MANIFEST_VALIDO, minimos=minimos)
    dir_plantilla = _escribir_manifest(tmp_path, manifest)
    with pytest.raises(ManifestInvalidoError, match="'minimos'"):
        proc_leer_manifest(dir_plantilla)


# ── proc_datos_manifest ─────────────────────────────────────────────────────


def test_datos_manifest_normaliza_los_campos_de_la_clonacion() -> None:
    """base, codigo, nombre y dependencias, con su forma canonica.

    ``nombre`` no se toca: asi lo extraian los dos FB antes de unificar.
    """
    manifest = dict(
        MANIFEST_VALIDO,
        codigo="  CIP1  ",
        dependencias=[" DB1_SYS ", "FC15151_ZC_MARCHA_PARO_SEC"],
    )

    datos = proc_datos_manifest(manifest)

    assert datos == {
        "base": 50500,
        "codigo": "CIP1",
        "nombre": "Principal",
        "dependencias": ["DB1_SYS", "FC15151_ZC_MARCHA_PARO_SEC"],
    }


def test_datos_manifest_sin_nombre_da_cadena_vacia() -> None:
    """'nombre' es opcional en el manifest: vale '' si no esta."""
    sin_nombre = {
        campo: valor for campo, valor in MANIFEST_VALIDO.items() if campo != "nombre"
    }

    datos = proc_datos_manifest(sin_nombre)

    assert datos["nombre"] == ""


# ── proc_copiar_carpeta ─────────────────────────────────────────────────────


def test_copiar_carpeta_copia_el_contenido(tmp_path: Path) -> None:
    origen = tmp_path / "plantilla"
    (origen / "sub").mkdir(parents=True)
    (origen / "sub" / "bloque.s7dcl").write_bytes(b"END\r\n")
    destino = tmp_path / "copia"

    devuelto = proc_copiar_carpeta(origen, destino)

    assert devuelto == destino
    assert (destino / "sub" / "bloque.s7dcl").read_bytes() == b"END\r\n"


def test_copiar_carpeta_parte_limpio(tmp_path: Path) -> None:
    """Un destino de un trabajo anterior se borra antes de copiar."""
    origen = tmp_path / "plantilla"
    origen.mkdir()
    (origen / "nuevo.s7dcl").write_bytes(b"END\r\n")
    destino = tmp_path / "copia"
    destino.mkdir()
    (destino / "viejo.s7dcl").write_bytes(b"Basura\r\n")

    proc_copiar_carpeta(origen, destino)

    assert sorted(p.name for p in destino.iterdir()) == ["nuevo.s7dcl"]


# ── proc_validar_minimos ────────────────────────────────────────────────────


def test_validar_minimos_suficientes() -> None:
    """Los minimos del operario cubren los de la plantilla: no lanza."""
    assert proc_validar_minimos(
        MANIFEST_VALIDO,
        {
            "N_MAX_PREAL": 10,
            "N_MAX_PINT": 5,
            "N_MAX_ALM": 0,
            "N_MAX_ALM_HMI": 0,
        },
    ) is None


def test_validar_minimos_sin_clave_en_manifest() -> None:
    """Sin 'minimos' en el manifest (o con minimos vacios) no hay minimo."""
    manifest = {k: v for k, v in MANIFEST_VALIDO.items() if k != "minimos"}
    assert proc_validar_minimos(manifest, {}) is None
    assert proc_validar_minimos({"minimos": {}}, {}) is None


def test_validar_minimos_insuficientes_lista_todas_las_claves() -> None:
    """El error lista TODAS las claves que fallan, con el texto de main."""
    manifest = {
        **MANIFEST_VALIDO,
        "minimos": {
            "N_MAX_PREAL": 10,
            "N_MAX_PINT": 5,
            "N_MAX_ALM": 20,
            "N_MAX_ALM_HMI": 3,
        },
    }
    with pytest.raises(PlantillaMinimosNoCumplidosError) as excinfo:
        proc_validar_minimos(manifest, {})
    mensaje = str(excinfo.value)
    assert mensaje.startswith(
        "Los N_MAX del operario no cubren los minimos de la plantilla:\n"
    )
    assert "N_MAX_PREAL: usuario=0 < plantilla=10" in mensaje
    assert "N_MAX_PINT: usuario=0 < plantilla=5" in mensaje
    assert "N_MAX_ALM: usuario=0 < plantilla=20" in mensaje
    assert "N_MAX_ALM_HMI: usuario=0 < plantilla=3" in mensaje
    # El orden es el de N_MAX_KEYS.
    assert mensaje.index("N_MAX_PREAL") < mensaje.index("N_MAX_PINT")
    assert mensaje.index("N_MAX_PINT") < mensaje.index("N_MAX_ALM")
    assert mensaje.index("N_MAX_ALM") < mensaje.index("N_MAX_ALM_HMI")


def test_validar_minimos_cubre_justo() -> None:
    """Igual al minimo (no menor) vale: no lanza."""
    assert proc_validar_minimos(
        MANIFEST_VALIDO,
        {"N_MAX_PREAL": 10, "N_MAX_PINT": 5},
    ) is None


def test_excepciones_cuelgan_de_zcerror() -> None:
    """Las dos excepciones son fallos esperados (ZCError), no ValueError."""
    assert issubclass(ManifestInvalidoError, ZCError)
    assert issubclass(PlantillaMinimosNoCumplidosError, ZCError)
    assert not issubclass(ManifestInvalidoError, ValueError)
    assert not issubclass(PlantillaMinimosNoCumplidosError, ValueError)


# ── proc_minimos_de_proceso ─────────────────────────────────────────────────


def test_minimos_de_proceso_completo() -> None:
    """Las 4 columnas del Excel pasan a las 4 claves del manifest."""
    minimos = proc_minimos_de_proceso(
        {"preal": 2, "pint": 1, "alarmas": 2, "alm_hmi": 2}
    )
    assert minimos == {
        "N_MAX_PREAL": 2,
        "N_MAX_PINT": 1,
        "N_MAX_ALM": 2,
        "N_MAX_ALM_HMI": 2,
    }


def test_minimos_de_proceso_campos_ausentes_y_none() -> None:
    """Campos ausentes o vacios valen 0."""
    minimos = proc_minimos_de_proceso({"preal": None, "alarmas": 3})
    assert minimos == {
        "N_MAX_PREAL": 0,
        "N_MAX_PINT": 0,
        "N_MAX_ALM": 3,
        "N_MAX_ALM_HMI": 0,
    }


def test_minimos_de_proceso_proceso_vacio() -> None:
    """Un proceso sin columnas: todo a 0."""
    assert proc_minimos_de_proceso({}) == {
        "N_MAX_PREAL": 0,
        "N_MAX_PINT": 0,
        "N_MAX_ALM": 0,
        "N_MAX_ALM_HMI": 0,
    }


# ── proc_resolver_plantilla ─────────────────────────────────────────────────


def _carpeta_con_plantilla(tmp_path: Path) -> Path:
    raiz = tmp_path / "plantillas"
    (raiz / "50500_CIP1").mkdir(parents=True)
    return raiz


def test_resolver_plantilla_valida(tmp_path: Path) -> None:
    """Una subcarpeta que existe dentro de la carpeta de plantillas."""
    raiz = _carpeta_con_plantilla(tmp_path)
    assert (
        proc_resolver_plantilla(raiz, "50500_CIP1")
        == raiz / "50500_CIP1"
    )


def test_resolver_plantilla_nombre_vacio(tmp_path: Path) -> None:
    """Un nombre vacio es un fallo de operacion (texto de main)."""
    raiz = _carpeta_con_plantilla(tmp_path)
    with pytest.raises(OperacionError) as excinfo:
        proc_resolver_plantilla(raiz, "")
    assert str(excinfo.value) == (
        "El nombre de la carpeta de la plantilla es obligatorio."
    )


@pytest.mark.parametrize("nombre", ["sub/50500_CIP1", "sub\\50500_CIP1"])
def test_resolver_plantilla_con_separadores(tmp_path: Path, nombre: str) -> None:
    """'/' o '\\' en el nombre: path traversal, fallo de operacion."""
    raiz = _carpeta_con_plantilla(tmp_path)
    with pytest.raises(OperacionError) as excinfo:
        proc_resolver_plantilla(raiz, nombre)
    assert "separadores" in str(excinfo.value)


def test_resolver_plantilla_con_dotdot(tmp_path: Path) -> None:
    """'..' en el nombre: path traversal, fallo de operacion."""
    raiz = _carpeta_con_plantilla(tmp_path)
    with pytest.raises(OperacionError) as excinfo:
        proc_resolver_plantilla(raiz, "../50500_CIP1")
    assert "separadores" in str(excinfo.value)


def test_resolver_plantilla_carpeta_inexistente(tmp_path: Path) -> None:
    """La carpeta de plantillas no existe: fallo de operacion."""
    with pytest.raises(OperacionError) as excinfo:
        proc_resolver_plantilla(tmp_path / "no_hay", "50500_CIP1")
    assert "No se encontro la carpeta de plantillas" in str(excinfo.value)


def test_resolver_plantilla_subcarpeta_inexistente(tmp_path: Path) -> None:
    """Una subcarpeta que no existe: fallo de operacion."""
    raiz = _carpeta_con_plantilla(tmp_path)
    with pytest.raises(OperacionError) as excinfo:
        proc_resolver_plantilla(raiz, "99999_NO_EXISTE")
    assert "No se encontro la plantilla" in str(excinfo.value)


def test_resolver_plantilla_symlink_fuera_de_la_carpeta(
    tmp_path: Path,
) -> None:
    """Un symlink que sale de la carpeta de plantillas se rechaza."""
    if not hasattr(os, "symlink"):
        pytest.skip("el sistema no soporta symlinks")
    raiz = _carpeta_con_plantilla(tmp_path)
    dir_fuera = tmp_path / "fuera"
    dir_fuera.mkdir()
    os.symlink(dir_fuera, raiz / "ENLACE")

    with pytest.raises(OperacionError) as excinfo:
        proc_resolver_plantilla(raiz, "ENLACE")
    assert "fuera de la carpeta de plantillas" in str(excinfo.value)


# ── proc_listar_plantillas ──────────────────────────────────────────────────


def _plantilla_en(raiz: Path, nombre: str, manifest: object) -> Path:
    """Una subcarpeta de plantilla con su ``manifest.json`` (o sin el)."""
    dir_plantilla = raiz / nombre
    dir_plantilla.mkdir(parents=True)
    (dir_plantilla / "manifest.json").write_text(
        json.dumps(manifest), encoding="utf-8"
    )
    return dir_plantilla


def test_listar_plantillas_sin_carpeta(tmp_path: Path) -> None:
    """La carpeta no existe: lista vacia con el aviso (como main)."""
    plantillas, aviso = proc_listar_plantillas(tmp_path / "no_hay")

    assert plantillas == []
    assert aviso is not None
    assert "Directorio no existe" in aviso


def test_listar_plantillas_no_es_directorio(tmp_path: Path) -> None:
    """La ruta es un fichero: lista vacia con el aviso."""
    fichero = tmp_path / "plantillas"
    fichero.write_bytes(b"no soy una carpeta")

    plantillas, aviso = proc_listar_plantillas(fichero)

    assert plantillas == []
    assert "Directorio no existe" in (aviso or "")


def test_listar_plantillas_vacias_sin_aviso(tmp_path: Path) -> None:
    """Carpeta que existe pero vacia: lista vacia y sin aviso."""
    raiz = tmp_path / "plantillas"
    raiz.mkdir()

    plantillas, aviso = proc_listar_plantillas(raiz)

    assert plantillas == []
    assert aviso is None


def test_listar_plantillas_validas_ordenadas_por_carpeta(tmp_path: Path) -> None:
    """Las plantillas salen ordenadas por nombre de carpeta."""
    raiz = tmp_path / "plantillas"
    _plantilla_en(
        raiz,
        "50500_CIP1",
        {
            "base": 50500,
            "codigo": "CIP1",
            "nombre": "Principal",
            "descripcion": "Plantilla de proceso de alimentacion.",
            "minimos": {"N_MAX_PREAL": 1, "N_MAX_PINT": 1},
        },
    )
    _plantilla_en(
        raiz,
        "10000_BAS",
        {"base": 10000, "codigo": "BAS", "nombre": "Basica"},
    )
    # Un fichero suelto (no subcarpeta) no cuenta.
    (raiz / "basura.txt").write_bytes(b"x")
    # Una subcarpeta sin manifest no cuenta.
    (raiz / "60000_SIN_MANIFEST").mkdir()

    plantillas, aviso = proc_listar_plantillas(raiz)

    assert aviso is None
    assert [p["carpeta"] for p in plantillas] == ["10000_BAS", "50500_CIP1"]
    assert plantillas[1]["base"] == 50500
    assert plantillas[1]["codigo"] == "CIP1"


def test_listar_plantillas_defaults_de_main(tmp_path: Path) -> None:
    """Un manifest casi vacio: los defaults de main (base 0, textos '', minimos {})."""
    raiz = tmp_path / "plantillas"
    _plantilla_en(raiz, "10000_VACIO", {})

    plantillas, aviso = proc_listar_plantillas(raiz)

    assert aviso is None
    assert plantillas == [
        {
            "carpeta": "10000_VACIO",
            "base": 0,
            "codigo": "",
            "nombre": "",
            "descripcion": "",
            "minimos": {},
        }
    ]


def test_listar_plantillas_minimos_se_pasan_tal_cual(tmp_path: Path) -> None:
    """El bloque 'minimos' del manifest viaja sin transformacion."""
    raiz = tmp_path / "plantillas"
    minimos = {"N_MAX_PREAL": 2, "N_MAX_PINT": 1, "N_MAX_ALM": 2, "N_MAX_ALM_HMI": 2}
    _plantilla_en(raiz, "50500_CIP1", {"base": 50500, "codigo": "CIP1", "minimos": minimos})

    plantillas, aviso = proc_listar_plantillas(raiz)

    assert aviso is None
    assert plantillas[0]["minimos"] == minimos
    assert plantillas[0]["base"] == 50500
    assert plantillas[0]["codigo"] == "CIP1"


def test_listar_plantillas_json_roto_se_salta_y_las_demas_sigue(
    tmp_path: Path,
) -> None:
    """Un manifest con JSON roto se salta (y se loggea); las validas siguen."""
    raiz = tmp_path / "plantillas"
    raiz.mkdir()
    dir_brota = raiz / "20000_BROTA"
    dir_brota.mkdir()
    (dir_brota / "manifest.json").write_text("{no es json", encoding="utf-8")
    _plantilla_en(raiz, "30000_OK", {"base": 30000, "codigo": "OK"})

    plantillas, aviso = proc_listar_plantillas(raiz)

    assert aviso is None
    assert [p["carpeta"] for p in plantillas] == ["30000_OK"]


def test_listar_plantillas_manifest_no_dict_se_salta(tmp_path: Path) -> None:
    """Un manifest que es una lista (no dict) se salta."""
    raiz = tmp_path / "plantillas"
    raiz.mkdir()
    _plantilla_en(raiz, "20000_LISTA", ["no", "soy", "un", "dict"])
    _plantilla_en(raiz, "30000_OK", {"base": 30000, "codigo": "OK"})

    plantillas, aviso = proc_listar_plantillas(raiz)

    assert aviso is None
    assert [p["carpeta"] for p in plantillas] == ["30000_OK"]


# ── proc_detectar_colisiones ────────────────────────────────────────────────


def test_detectar_colisiones_por_nombre() -> None:
    """Un nombre post-rename ya presente en el PLC: colision por nombre."""
    dicc = {"DB500_CIP1_INTERFAZ": "DB600_EXP_INTERFAZ"}
    colisiones, colisiones_con = proc_detectar_colisiones(
        dicc, [{"nombre": "DB600_EXP_INTERFAZ", "numero": 60001}]
    )
    assert colisiones == ["DB600_EXP_INTERFAZ"]
    assert colisiones_con == {"DB600_EXP_INTERFAZ": "DB600_EXP_INTERFAZ"}


def test_detectar_colisiones_por_numero_mismo_prefijo() -> None:
    """Mismo numero y mismo prefijo alfabetico: colision por (prefijo, num)."""
    dicc = {"FC50501_CIP1_ORDENES": "FC601_EXP_ORDENES"}
    colisiones, colisiones_con = proc_detectar_colisiones(
        dicc, [{"nombre": "FC601_OTRO", "numero": 601}]
    )
    assert colisiones == ["FC601_EXP_ORDENES"]
    assert colisiones_con == {"FC601_EXP_ORDENES": "FC601_OTRO"}


def test_detectar_sin_colision_mismo_numero_distinto_prefijo() -> None:
    """FC100 y OB100 son bloques distintos: sin colision."""
    dicc = {"FC50501_CIP1": "FC100_EXP"}
    colisiones, colisiones_con = proc_detectar_colisiones(
        dicc, [{"nombre": "OB100_CICLO", "numero": 100}]
    )
    assert colisiones == []
    assert colisiones_con == {}


def test_detectar_colisiones_bloques_plc_none() -> None:
    """Cache no inicializada: mensaje accionable, sin abortar."""
    dicc = {"FC50501_CIP1": "FC100_EXP"}
    colisiones, colisiones_con = proc_detectar_colisiones(dicc, None)
    assert colisiones == [
        "Cache de bloques PLC no inicializado "
        "(escanea primero con 'Escanear bloques PLC')"
    ]
    assert colisiones_con == {}


def test_detectar_colisiones_str_legacy() -> None:
    """Entradas str de la cache legacy se normalizan a {'nombre': s}."""
    dicc = {"FC50501_CIP1": "FC100_EXP"}
    colisiones, colisiones_con = proc_detectar_colisiones(
        dicc, ["FC100_EXP"]
    )
    assert colisiones == ["FC100_EXP"]
    assert colisiones_con == {"FC100_EXP": "FC100_EXP"}


def test_detectar_colisiones_ignora_claves_de_prefijo_y_s7() -> None:
    """Claves S7_BlockNumber, numericas o con '_' final no se cruzan."""
    dicc = {
        'S7_BlockNumber := "50501"': 'S7_BlockNumber := "60001"',
        "50500_": "60000_",
        "DB50500_CIP1": "DB60001_EXP",
    }
    colisiones, _ = proc_detectar_colisiones(
        dicc, [{"nombre": "DB60001_EXP", "numero": 60001}]
    )
    assert colisiones == ["DB60001_EXP"]


def test_detectar_colisiones_vacio() -> None:
    """Sin entradas en ninguna parte: no hay colisiones."""
    assert proc_detectar_colisiones({}, []) == ([], {})


# ── proc_validar_dependencias ───────────────────────────────────────────────


def test_validar_dependencias_presente_y_ausente() -> None:
    """Devuelve solo las dependencias que no estan en el PLC."""
    bloques_plc = [
        {"nombre": "DB1_SYS", "numero": 1},
        {"nombre": "FC15151_ZC_MARCHA_PARO_SEC", "numero": 15151},
    ]
    faltantes = proc_validar_dependencias(
        ["DB1_SYS", "FC15151_ZC_MARCHA_PARO_SEC", "FC99999_NO_EXISTE"],
        bloques_plc,
    )
    assert faltantes == ["FC99999_NO_EXISTE"]


def test_validar_dependencias_bloques_plc_none() -> None:
    """Cache no inicializada: todas las dependencias faltan."""
    dependencias = ["DB1_SYS", "FC15151_ZC_MARCHA_PARO_SEC"]
    assert proc_validar_dependencias(dependencias, None) == list(dependencias)


def test_validar_dependencias_vacias() -> None:
    """Sin dependencias declaradas: lista vacia, ni aunque la cache sea None."""
    assert proc_validar_dependencias([], None) == []
    assert proc_validar_dependencias([], []) == []


def test_validar_dependencias_str_legacy() -> None:
    """Entradas str de la cache legacy cuentan para el match por nombre."""
    faltantes = proc_validar_dependencias(
        ["DB1_SYS", "FC99999_NO_EXISTE"], ["DB1_SYS"]
    )
    assert faltantes == ["FC99999_NO_EXISTE"]


def test_validar_dependencias_match_exacto_no_prefijo() -> None:
    """El match es por nombre completo, no por tipo+numero."""
    # DB15151 y DB15151_OTRO comparten numero pero no nombre: no coincide.
    faltantes = proc_validar_dependencias(
        ["DB15151_ZC"], [{"nombre": "DB15151_OTRO", "numero": 15151}]
    )
    assert faltantes == ["DB15151_ZC"]


# ── proc_generar_previstos ──────────────────────────────────────────────────


def _copia_previstos(tmp_path: Path, ficheros: dict[str, bytes]) -> Path:
    """Una copia de plantilla con los ``ficheros`` (ruta relativa -> bytes)."""
    raiz = tmp_path / "copia"
    raiz.mkdir()
    for rel, contenido in ficheros.items():
        path = raiz / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(contenido)
    return raiz


def test_previstos_agrupa_dcl_res_y_ignora_no_bloques(tmp_path: Path) -> None:
    """dcl+res del mismo stem = 1 entry; manifest/.xml/.scl no aparecen."""
    raiz = _copia_previstos(
        tmp_path,
        {
            "Bloques/DB50500_CIP1_INTERFAZ.s7dcl": b"END_DATA_BLOCK",
            "Bloques/DB50500_CIP1_INTERFAZ.s7res": b"es-ES",
            "Bloques/FC50501_CIP1_ORDENES.s7dcl": b"END_FUNCTION_BLOCK",
            "Bloques/FC50501_CIP1_ORDENES.s7res": b"es-ES",
            "Bloques/FC50501_CIP1_ORDENES.scl": b"(* scl no es bloque *)",
            "Table1.xml": b"<AttributeList/>",
            "manifest.json": b"{}",
        },
    )
    dicc = {
        "DB50500_CIP1_INTERFAZ": "DB600_EXP_INTERFAZ",
        "FC50501_CIP1_ORDENES": "FC601_EXP_ORDENES",
    }
    previstos = proc_generar_previstos(raiz, dicc, [], {})
    assert len(previstos) == 2
    assert previstos[0] == {
        "nombre_original": "DB50500_CIP1_INTERFAZ",
        "nombre_nuevo": "DB600_EXP_INTERFAZ",
        "estado": "OK",
    }
    assert previstos[1]["nombre_nuevo"] == "FC601_EXP_ORDENES"
    assert previstos[1]["estado"] == "OK"


def test_previstos_duplicado_con_id(tmp_path: Path) -> None:
    """nombre_nuevo en colisiones: 'DUPLICADO - <id>'."""
    raiz = _copia_previstos(
        tmp_path,
        {"Bloques/FC50501_CIP1.s7dcl": b"END_FUNCTION_BLOCK"},
    )
    previstos = proc_generar_previstos(
        raiz,
        {"FC50501_CIP1": "FC601_EXP_ORDENES"},
        ["FC601_EXP_ORDENES"],
        {"FC601_EXP_ORDENES": "FC601_OTRO"},
    )
    assert previstos == [
        {
            "nombre_original": "FC50501_CIP1",
            "nombre_nuevo": "FC601_EXP_ORDENES",
            "estado": "DUPLICADO - FC601_OTRO",
        }
    ]


def test_previstos_duplicado_sin_id(tmp_path: Path) -> None:
    """Colision sin identificador: 'DUPLICADO' (sin ' - <id>')."""
    raiz = _copia_previstos(
        tmp_path,
        {"Bloques/FC50501_CIP1.s7dcl": b"END_FUNCTION_BLOCK"},
    )
    previstos = proc_generar_previstos(
        raiz,
        {"FC50501_CIP1": "FC601_EXP_ORDENES"},
        ["FC601_EXP_ORDENES"],
        {},
    )
    assert previstos[0]["estado"] == "DUPLICADO"


def test_previstos_orden_casefold(tmp_path: Path) -> None:
    """El orden es por stem viejo casefold: 'a1' antes de 'B2' (mayusculas)."""
    raiz = _copia_previstos(
        tmp_path,
        {
            "Bloques/b2_aux.s7dcl": b"END_DATA_BLOCK",
            "Bloques/a1_base.s7dcl": b"END_DATA_BLOCK",
            "Bloques/C3_capital.s7dcl": b"END_DATA_BLOCK",
        },
    )
    previstos = proc_generar_previstos(raiz, {}, [], {})
    assert [p["nombre_original"] for p in previstos] == [
        "a1_base",
        "b2_aux",
        "C3_capital",
    ]


def test_previstos_plantilla_vacia(tmp_path: Path) -> None:
    """Copia sin ficheros de bloque (o vacia): lista vacia."""
    raiz = _copia_previstos(tmp_path, {"manifest.json": b"{}"})
    assert proc_generar_previstos(raiz, {}, [], {}) == []
    raiz_vacia = tmp_path / "vacia"
    raiz_vacia.mkdir()
    assert proc_generar_previstos(raiz_vacia, {}, [], {}) == []
