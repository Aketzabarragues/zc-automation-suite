"""Tests de ``zc_suite.simatic.sd.propiedades``.

El modulo edita y lee offline las propiedades de cabecera (``Title``,
``Comment``, ``Author``, ``Version``) del par ``.s7dcl``/``.s7res`` que TIA
exporta. La edicion es textual: solo se tocan la linea de cabecera y la
entrada MLC de cambiar; el resto de cada fichero se conserva byte a byte.

Los tests usan pares de bloques reales de ``tests/fixtures/source/Bloques``
copiados a temporal, y comprueban el resultado parseando con
``zc_suite.simatic.sd.cabecera`` y ``zc_suite.simatic.sd.mlc``.
"""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest
import yaml

from zc_suite.errores import OperacionError
from zc_suite.simatic.sd import editar_propiedades, leer_propiedades
from zc_suite.simatic.sd.cabecera import leer_cabecera, textos_mlc
from zc_suite.simatic.sd.mlc import mapa_mlc

ORIGEN = Path(__file__).resolve().parents[2] / "fixtures" / "source" / "Bloques"
ESPERADO = Path(__file__).resolve().parents[2] / "fixtures" / "expected"


class _UuidFalso:
    """Un ``uuid4`` determinista: el MLC nuevo siempre es el mismo."""

    def __init__(self, valor: str) -> None:
        self._valor = valor

    @property
    def hex(self) -> str:
        return self._valor


def _par(tmp_path: Path, nombre: str = "DB2000_ED") -> tuple[Path, Path]:
    """Copia el par del fixture a una carpeta temporal y devuelve las rutas."""
    carpeta = tmp_path / nombre
    carpeta.mkdir()
    dcl = carpeta / f"{nombre}.s7dcl"
    res = carpeta / f"{nombre}.s7res"
    shutil.copy(ORIGEN / dcl.name, dcl)
    shutil.copy(ORIGEN / res.name, res)
    return dcl, res


# ── Title y Comment: MLC existente ──────────────────────────────


def test_title_con_mlc_existente_reescribe_el_texto_y_no_crea_mlc(tmp_path: Path) -> None:
    """Con un ``S7_BlockTitle`` que apunta a un MLC ya en el ``.s7res``:

    la cabecera conserva el id y solo se reescribe el texto ``es-ES`` de esa
    entrada; no se anade ningun MLC nuevo.
    """
    dcl, res = _par(tmp_path)
    editar_propiedades(dcl.parent, "DB2000_ED", {"Title": "Nuevo titulo"})

    assert leer_cabecera(dcl)["S7_BlockTitle"] == "MLC_wT"
    mapa = textos_mlc(res)
    assert mapa["MLC_wT"] == "Nuevo titulo"
    # Ni una entrada mas: el MLC no se duplico.
    assert set(mapa) == {
        "MLC_wT",
        "MLC_32c",
        "MLC_3Vz",
        "MLC_3vw",
        "MLC_334",
        "MLC_3BG",
        "MLC_3s6",
        "MLC_3W8",
        "MLC_eA",
    }
    # El parser del modulo ``mlc`` lee el mismo texto.
    assert mapa_mlc(res.read_text(encoding="utf-8-sig"))["MLC_wT"] == "Nuevo titulo"


# ── Title y Comment: MLC nuevo ──────────────────────────────────


def _par_minimo(tmp_path: Path) -> tuple[Path, Path]:
    """Un par con cabecera minima: sin ``S7_BlockTitle``, ``S7_BlockComment``
    ni ``S7_Author``, con un MLC ya en el ``.s7res`` (``MLC_t0``)."""
    carpeta = tmp_path / "OB_MIN"
    carpeta.mkdir()
    dcl = carpeta / "OB_MIN.s7dcl"
    res = carpeta / "OB_MIN.s7res"
    dcl.write_text(
        "{\n"
        '    S7_Version := "1.0"\n'
        "}\n"
        'ORGANIZATION_BLOCK "OB_MIN"\n',
        encoding="utf-8-sig",
        newline="\r\n",
    )
    res.write_text(
        "MultiLingualTexts:\n"
        "  - id: MLC_t0\n"
        "    es-ES: TITULO\n",
        encoding="utf-8-sig",
        newline="\r\n",
    )
    return dcl, res


def test_title_vacio_crea_mlc_nuevo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Con la cabecera sin ``S7_BlockTitle``: id nuevo (``MLC_`` + 5 hex) y
    entrada nueva al final del ``.s7res``; el resto de la lista no se toca."""
    monkeypatch.setattr("uuid.uuid4", lambda: _UuidFalso("a1b2c"))
    dcl, res = _par_minimo(tmp_path)

    editar_propiedades(dcl.parent, "OB_MIN", {"Title": "Titulo nuevo"})

    assert leer_cabecera(dcl)["S7_BlockTitle"] == "MLC_a1b2c"
    mapa = textos_mlc(res)
    assert mapa["MLC_a1b2c"] == "Titulo nuevo"
    assert mapa["MLC_t0"] == "TITULO"
    # La entrada nueva va al final, tras la existente.
    assert list(mapa) == ["MLC_t0", "MLC_a1b2c"]


def test_comment_con_mlc_nuevo_cuando_el_valor_es_vacio(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Comentario vacio antes del cambio: el MLC nuevo se anade al
    ``.s7res`` y la cabecera pasa a apuntar a el."""
    monkeypatch.setattr("uuid.uuid4", lambda: _UuidFalso("0f0f0"))
    dcl, res = _par_minimo(tmp_path)

    editar_propiedades(dcl.parent, "OB_MIN", {"Comment": "Comentario inicial"})

    assert leer_cabecera(dcl)["S7_BlockComment"] == "MLC_0f0f0"
    mapa = textos_mlc(res)
    assert mapa["MLC_0f0f0"] == "Comentario inicial"
    # El id del titulo no se toca.
    assert mapa["MLC_t0"] == "TITULO"


def test_valor_vacio_escribe_vacio_y_no_borra_la_entrada_mlc(tmp_path: Path) -> None:
    """Un cambio a cadena vacia se escribe tal cual: el texto de la entrada
    MLC queda vacio, su id no se borra (otros bloques podrian referenciarla)
    y la cabecera sigue apuntandole."""
    dcl, res = _par(tmp_path)

    editar_propiedades(dcl.parent, "DB2000_ED", {"Title": ""})

    # El MLC existente se conserva y queda con texto vacio.
    assert leer_cabecera(dcl)["S7_BlockTitle"] == "MLC_wT"
    mapa = textos_mlc(res)
    assert mapa["MLC_wT"] == ""
    # El resto de la lista no se toca.
    assert mapa["MLC_32c"] == "Bloque de datos entrada digital"


def test_valor_vacio_en_cabecera_vacia_crea_mlc_nuevo_vacio(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Sin atributo en la cabecera: el valor vacio crea un MLC nuevo (vacio)
    al ``.s7res``; la entrada existente no se toca."""
    monkeypatch.setattr("uuid.uuid4", lambda: _UuidFalso("e0e0e"))
    dcl, res = _par_minimo(tmp_path)

    editar_propiedades(dcl.parent, "OB_MIN", {"Title": ""})

    assert leer_cabecera(dcl)["S7_BlockTitle"] == "MLC_e0e0e"
    mapa = textos_mlc(res)
    assert mapa["MLC_e0e0e"] == ""
    # La entrada existente sigue ahi, intacta.
    assert mapa["MLC_t0"] == "TITULO"


# ── Author y Version: literales ─────────────────────────────────


def test_author_y_version_se_escriben_literales(tmp_path: Path) -> None:
    dcl, res = _par(tmp_path)

    editar_propiedades(dcl.parent, "DB2000_ED", {"Author": "HCR-ZC", "Version": "2.0"})

    cabecera = leer_cabecera(dcl)
    assert cabecera["S7_Author"] == "HCR-ZC"
    assert cabecera["S7_Version"] == "2.0"
    # La Version es el ultimo atributo de la cabecera: sigue sin punto y coma.
    # (``read_text`` traduce los CRLF; se comprueba en bytes)
    datos_dcl = dcl.read_bytes()
    assert b'S7_Version := "2.0"\r\n' in datos_dcl
    assert b'S7_Version := "2.0";' not in datos_dcl
    # El resto de la cabecera no se toca.
    assert cabecera["S7_BlockNumber"] == "2000"
    # Sin MLC de por medio, el .s7res no se toca: byte a byte el original.
    assert res.read_bytes() == (ORIGEN / "DB2000_ED.s7res").read_bytes()


# ── Escapado ────────────────────────────────────────────────────


def test_valor_con_comillas_y_barras(tmp_path: Path) -> None:
    """Comillas y barras inversas: la cabecera las lleva escapadas y el
    ``.s7res`` las lleva segun el criterio de ``yaml.dump``; al parsear, el
    texto exacto."""
    texto = 'Doble "comilla" y barra \\ inversa'
    dcl, res = _par(tmp_path)

    editar_propiedades(dcl.parent, "DB2000_ED", {"Author": texto, "Comment": texto})

    cabecera = leer_cabecera(dcl)
    # El Author es literal: en el .s7dcl va escapado (``leer_cabecera`` devuelve
    # el valor tal cual, con los escapados de cabecera).
    assert cabecera["S7_Author"] == texto.replace("\\", "\\\\").replace('"', '\\"')
    assert 'S7_Author := "Doble \\"comilla\\" y barra \\\\ inversa";' in dcl.read_text(
        encoding="utf-8-sig"
    )

    # El Comment va como MLC: el criterio de ``yaml.dump`` devuelve el texto
    # exacto al parsearlo.
    identificador = cabecera["S7_BlockComment"]
    assert mapa_mlc(res.read_text(encoding="utf-8-sig"))[identificador] == texto


@pytest.mark.parametrize(
    "texto",
    [
        "normal",
        "con : dos puntos",
        "empieza por # comentario",
        "empieza por - guion",
        "empieza por * estrella",
        'con "comillas" dentro',
        "con barra \\ inversa",
        "final con espacio ",
        "empieza con espacio",
        "con\nsalto de linea",
        "tab\ty mas",
        "true",
        "123",
        "null",
        "con: y otro: campo",
        "# solo comentario",
        "a & b",
        "- a\n- b",
    ],
)
def test_round_trip_yaml_de_textos_raros(tmp_path: Path, texto: str) -> None:
    """El criterio de ``yaml.dump``: ``yaml.safe_load`` de la entrada devuelve
    el texto exacto, con o sin comillas."""
    dcl, res = _par_minimo(tmp_path)

    editar_propiedades(dcl.parent, "OB_MIN", {"Comment": texto})

    identificador = leer_cabecera(dcl)["S7_BlockComment"]
    assert mapa_mlc(res.read_text(encoding="utf-8-sig"))[identificador] == texto


def test_comentario_largo_sigue_en_una_sola_linea(tmp_path: Path) -> None:
    """Un comentario de mas de 120 caracteres no se parte: la entrada del
    ``.s7res`` sigue siendo una sola linea (el ancho por defecto de
    ``yaml.dump`` la rompia)."""
    texto = "x" * 200
    dcl, res = _par_minimo(tmp_path)

    editar_propiedades(dcl.parent, "OB_MIN", {"Comment": texto})

    identificador = leer_cabecera(dcl)["S7_BlockComment"]
    mapa = yaml.safe_load(res.read_text(encoding="utf-8-sig"))["MultiLingualTexts"]
    entrada = [e for e in mapa if e["id"] == identificador]
    assert len(entrada) == 1
    assert entrada[0]["es-ES"] == texto
    # La linea del fichero: un ``- id`` y una ``es-ES``, seguidos.
    lineas = res.read_text(encoding="utf-8-sig").splitlines()
    id_indice = lineas.index(f"  - id: {identificador}")
    assert lineas[id_indice + 1].startswith(f"    es-ES: {texto[:20]}")
    assert lineas[id_indice + 1].rstrip().endswith(texto[-20:])


# ── Cabecera: insercion y reemplazo ─────────────────────────────


def test_insertar_cabecera_anade_el_atributo_falta(tmp_path: Path) -> None:
    """Un bloque sin ``S7_Author`` (un OB): el atributo entra en el sitio que
    le toca en el orden de TIA (el primero) y el ultimo anterior
    (``S7_Version``) sigue sin punto y coma. El ``.s7dcl`` sigue siendo valido
    para ``leer_cabecera``."""
    dcl, res = _par(tmp_path, "OB1_MAIN")

    editar_propiedades(dcl.parent, "OB1_MAIN", {"Author": "HCR"})

    cabecera = leer_cabecera(dcl)
    assert cabecera["S7_Author"] == "HCR"
    # El atributo nuevo entra el primero, como en la exportacion de TIA, y el
    # que era el ultimo (``S7_Version``) sigue sin punto y coma.
    datos_dcl = dcl.read_bytes()
    assert b'{\r\n    S7_Author := "HCR";\r\n    S7_BlockTitle := "MLC_3ck";\r\n' in datos_dcl
    assert b'S7_Version := "0.1"\r\n}' in datos_dcl
    # El resto de la cabecera no se toca.
    assert cabecera["S7_BlockTitle"] == "MLC_3ck"
    assert cabecera["S7_IECCheck"] == "TRUE"
    # El cambio no toca el .s7res: byte a byte el original.
    assert res.read_bytes() == (ORIGEN / "OB1_MAIN.s7res").read_bytes()


def test_el_atributo_nuevo_entra_en_su_sitio(tmp_path: Path) -> None:
    """Un DB sin ``S7_BlockComment`` (no todos los bloques lo traen): el
    atributo entra entre ``S7_Author`` y ``S7_BlockNumber``, con punto y coma,
    y el ``.s7res`` gana la entrada MLC del comentario."""
    carpeta = tmp_path / "DB1_SYS"
    carpeta.mkdir()
    dcl = carpeta / "DB1_SYS.s7dcl"
    res = carpeta / "DB1_SYS.s7res"
    dcl.write_bytes(
        b'\xef\xbb\xbf{\r\n'
        b'    S7_Author := "ABH";\r\n'
        b'    S7_BlockNumber := "1";\r\n'
        b'    S7_BlockTitle := "MLC_4UZ";\r\n'
        b'    S7_Version := "0.1"\r\n'
        b'}\r\n'
        b'DATA_BLOCK DB1_SYS\r\n'
    )
    res.write_bytes(
        b'\xef\xbb\xbfMultiLingualTexts:\r\n'
        b'  - id: MLC_4UZ\r\n'
        b'    es-ES: Datos de sistema\r\n'
    )

    editar_propiedades(carpeta, "DB1_SYS", {"Comment": "Comentario nuevo del DB"})

    datos_dcl = dcl.read_bytes()
    assert (
        b'    S7_Author := "ABH";\r\n'
        b'    S7_BlockComment := "MLC_'
    ) in datos_dcl
    assert b'";\r\n    S7_BlockNumber := "1";\r\n' in datos_dcl
    # El ultimo atributo sigue sin punto y coma.
    assert b'S7_Version := "0.1"\r\n}' in datos_dcl
    # La cabecera sigue siendo valida para el lector.
    cabecera = leer_cabecera(dcl)
    assert cabecera["S7_Author"] == "ABH"
    assert cabecera["S7_BlockComment"].startswith("MLC_")
    # Y el comentario se resuelve al texto pedido.
    assert leer_propiedades(carpeta, "DB1_SYS")["Comment"] == "Comentario nuevo del DB"


def test_reemplazar_cabecera_conserva_el_punto_y_coma(tmp_path: Path) -> None:
    """Un atributo intermedio conserva su punto y coma; el ultimo
    (``S7_Version``) sigue sin el tras la reescritura."""
    dcl, res = _par(tmp_path)

    editar_propiedades(dcl.parent, "DB2000_ED", {"Author": "NUEVO", "Version": "9.9"})

    datos_dcl = dcl.read_bytes()
    assert b'S7_Author := "NUEVO";\r\n' in datos_dcl
    assert b'S7_Version := "9.9"\r\n' in datos_dcl
    assert b'S7_Version := "9.9";' not in datos_dcl
    assert leer_cabecera(dcl)["S7_Version"] == "9.9"
    # El cambio no toca el .s7res: byte a byte el original.
    assert res.read_bytes() == (ORIGEN / "DB2000_ED.s7res").read_bytes()


# ── Busqueda, errores y bytes ──────────────────────────────────


def test_localiza_el_bloque_en_subcarpetas(tmp_path: Path) -> None:
    """TIA conserva la estructura de carpetas al exportar: el par no esta en
    la raiz de la carpeta."""
    destino = tmp_path / "export" / "Bloques" / "DB2000"
    destino.mkdir(parents=True)
    shutil.copy(ORIGEN / "DB2000_ED.s7dcl", destino / "DB2000_ED.s7dcl")
    shutil.copy(ORIGEN / "DB2000_ED.s7res", destino / "DB2000_ED.s7res")

    editar_propiedades(tmp_path / "export", "DB2000_ED", {"Version": "3.1"})

    assert leer_cabecera(destino / "DB2000_ED.s7dcl")["S7_Version"] == "3.1"


def test_bloque_ausente_lanza_operacion_error(tmp_path: Path) -> None:
    with pytest.raises(OperacionError):
        editar_propiedades(tmp_path, "NO_EXISTE", {"Title": "x"})


def test_propiedad_no_soportada_lanza_operacion_error(tmp_path: Path) -> None:
    _par(tmp_path)
    with pytest.raises(OperacionError):
        editar_propiedades(tmp_path / "DB2000_ED", "DB2000_ED", {"Otro": "x"})


def test_carpeta_ausente_lanza_operacion_error(tmp_path: Path) -> None:
    with pytest.raises(OperacionError):
        editar_propiedades(tmp_path / "no_hay", "DB2000_ED", {"Title": "x"})


def test_editar_propiedades_sale_byte_a_byte_como_la_fixture(tmp_path: Path) -> None:
    """El par editado es byte a byte la fixture de ``expected/``: el BOM y
    los CRLF se conservan y el resto de cada fichero no se toca.

    La fixture se genero aplicando a una copia del par de ``source/``:

        Title   -> "Bloque de datos de entrada digital" (MLC existente)
        Comment -> "Entradas digitales del equipo"      (MLC existente)
        Author  -> "HCR-ZC"   (literal)
        Version -> "2.0"      (literal, ultimo atributo, sin punto y coma)
    """
    carpeta = tmp_path / "DB2000_ED"
    carpeta.mkdir()
    shutil.copy(ORIGEN / "DB2000_ED.s7dcl", carpeta / "DB2000_ED.s7dcl")
    shutil.copy(ORIGEN / "DB2000_ED.s7res", carpeta / "DB2000_ED.s7res")

    editar_propiedades(
        carpeta,
        "DB2000_ED",
        {
            "Title": "Bloque de datos de entrada digital",
            "Comment": "Entradas digitales del equipo",
            "Author": "HCR-ZC",
            "Version": "2.0",
        },
    )

    for sufijo in ("s7dcl", "s7res"):
        assert (carpeta / f"DB2000_ED.{sufijo}").read_bytes() == (
            ESPERADO / f"DB2000_ED_propiedades.{sufijo}"
        ).read_bytes()

    # BOM y CRLF intactos, sin LF sueltos.
    for sufijo in ("s7dcl", "s7res"):
        datos = (carpeta / f"DB2000_ED.{sufijo}").read_bytes()
        assert datos.startswith(b"\xef\xbb\xbf")
        assert datos.count(b"\r\n") > 0
        assert datos.replace(b"\r\n", b"").count(b"\n") == 0


# ── leer_propiedades ─────────────────────────────────────────────


def test_leer_propiedades_resuelve_mlc_y_lleva_las_literales(tmp_path: Path) -> None:
    """El par de ``source/``: Title y Comment resueltos al texto es-ES del
    ``.s7res``; Author y Version los literales de la cabecera."""
    dcl, res = _par(tmp_path)

    propiedades = leer_propiedades(dcl.parent, "DB2000_ED")
    # La resolucion usa el id que la cabecera apunta a, contra el .s7res.
    cabecera = leer_cabecera(dcl)
    mapa = mapa_mlc(res.read_text(encoding="utf-8-sig"))
    assert propiedades["Title"] == mapa[cabecera["S7_BlockTitle"]]
    assert propiedades["Comment"] == mapa[cabecera["S7_BlockComment"]]

    assert propiedades == {
        "Title": "DB2000_ED",
        "Comment": "Bloque de datos entrada digital",
        "Author": "HCR",
        "Version": "1.0",
    }


def test_leer_propiedades_localiza_el_bloque_en_subcarpetas(tmp_path: Path) -> None:
    destino = tmp_path / "export" / "Bloques"
    destino.mkdir(parents=True)
    shutil.copy(ORIGEN / "DB2000_ED.s7dcl", destino / "DB2000_ED.s7dcl")
    shutil.copy(ORIGEN / "DB2000_ED.s7res", destino / "DB2000_ED.s7res")

    propiedades = leer_propiedades(tmp_path / "export", "DB2000_ED")

    assert propiedades["Title"] == "DB2000_ED"
    assert propiedades["Version"] == "1.0"


def test_leer_propiedades_bloque_ausente_lanza_operacion_error(tmp_path: Path) -> None:
    _par(tmp_path)
    with pytest.raises(OperacionError):
        leer_propiedades(tmp_path / "DB2000_ED", "NO_EXISTE")


def test_leer_propiedades_res_ausente_lanza_operacion_error(tmp_path: Path) -> None:
    """Con solo el ``.s7dcl`` (sin su ``.s7res`` hermano) no se puede
    resolver el texto de los MLC."""
    carpeta = tmp_path / "DB2000_ED"
    carpeta.mkdir()
    shutil.copy(ORIGEN / "DB2000_ED.s7dcl", carpeta / "DB2000_ED.s7dcl")

    with pytest.raises(OperacionError):
        leer_propiedades(carpeta, "DB2000_ED")


def test_leer_propiedades_carpeta_ausente_lanza_operacion_error(
    tmp_path: Path,
) -> None:
    with pytest.raises(OperacionError):
        leer_propiedades(tmp_path / "no_hay", "DB2000_ED")


def test_leer_propiedades_sin_s7_author_da_autor_vacio(tmp_path: Path) -> None:
    """Un bloque cuya cabecera no trae ``S7_Author`` (un OB): Author vacio,
    sin fallo; Title y Comment se resuelven igual."""
    dcl, _res = _par(tmp_path, "OB1_MAIN")

    propiedades = leer_propiedades(dcl.parent, "OB1_MAIN")

    assert propiedades == {
        "Title": "PRINCIPAL",
        "Comment": "",
        "Author": "",
        "Version": "0.1",
    }


def test_round_trip_editar_y_leer(tmp_path: Path) -> None:
    """Tras ``editar_propiedades``, ``leer_propiedades`` devuelve exactamente
    los valores escritos (los MLC resuelven a su texto nuevo)."""
    dcl, _res = _par(tmp_path)
    escrito = {
        "Title": "Bloque de datos de entrada digital",
        "Comment": "Entradas digitales del equipo",
        "Author": "HCR-ZC",
        "Version": "2.0",
    }

    editar_propiedades(dcl.parent, "DB2000_ED", escrito)
    assert leer_propiedades(dcl.parent, "DB2000_ED") == escrito


# ── Robustez de la escritura ─────────────────────────────────────


def test_un_identificador_con_puntos_no_reescribe_la_entrada_equivoca(
    tmp_path: Path,
) -> None:
    """``MLC_a.b`` se interpola como texto literal, no como patron regex.

    Sin ``re.escape`` el punto actua como comodin: con una entrada
    ``MLC_axb`` antes en el ``.s7res``, el patron matcheaba esa entrada y
    se reescribia la equivocada en lugar de ``MLC_a.b``.
    """
    carpeta = tmp_path / "RBLOQUE"
    carpeta.mkdir()
    dcl = carpeta / "RBLOQUE.s7dcl"
    res = carpeta / "RBLOQUE.s7res"
    dcl.write_text(
        "{\n"
        '    S7_BlockTitle := "MLC_a.b";\n'
        '    S7_Version := "1.0"\n'
        "}\n",
        encoding="utf-8-sig",
        newline="\r\n",
    )
    res.write_text(
        "MultiLingualTexts:\n"
        "  - id: MLC_axb\n"
        "    es-ES: Equivocada\n"
        "  - id: MLC_a.b\n"
        "    es-ES: Correcta\n",
        encoding="utf-8-sig",
        newline="\r\n",
    )

    editar_propiedades(carpeta, "RBLOQUE", {"Title": "Nuevo"})

    texto_res = res.read_text(encoding="utf-8-sig")
    # La entrada equivocada (match por comodin) no se toca.
    assert "Equivocada" in texto_res
    # La entrada correcta lleva el texto nuevo y no se anade ninguna otra.
    mapa = mapa_mlc(texto_res)
    assert mapa["MLC_a.b"] == "Nuevo"
    assert len(mapa) == 2


def test_si_falla_la_escritura_el_par_queda_intacto(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """La escritura del par es atomica: el destino solo cambia al confirmarse.

    Antes se truncaba en el sitio: si fallaba el segundo ``write_text``, el
    ``.s7dcl`` ya apuntaba a un MLC inexistente en el ``.s7res``
    (referencia colgante).
    """
    dcl, res = _par_minimo(tmp_path)
    antes_dcl = dcl.read_bytes()
    antes_res = res.read_bytes()

    def replace_fallando(*args: object, **kwargs: object) -> None:
        raise OSError("disco lleno")

    monkeypatch.setattr(
        "zc_suite.simatic.sd.propiedades.os.replace", replace_fallando
    )

    with pytest.raises(OperacionError, match="no se pudo escribir"):
        editar_propiedades(dcl.parent, "OB_MIN", {"Title": "Nuevo"})

    assert dcl.read_bytes() == antes_dcl
    assert res.read_bytes() == antes_res
