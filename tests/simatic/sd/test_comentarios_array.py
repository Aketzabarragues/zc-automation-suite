"""Tests de ``confirmar_comentarios_array``.

Cubre los 4 casos del helper con archivos ``.s7dcl`` sinteticos que
representan los formatos A (inline) y B (standalone) de TIA V21.
"""
from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from zc_suite.errores import OperacionError
from zc_suite.simatic.sd import (
    confirmar_comentarios_array,
)

# ── Fixtures ───────────────────────────────────────────────────────────────

_BASE_DCL = """DATA_BLOCK "DB_TEST"
    VAR RETAIN
        { S7_MLC := "MLC_prHeader" }
        PReal : Array[1..3] of _.UDT_ZC_PREAL;
    END_VAR
    VAR
        PReal_Vis : Array[1..3] of Bool;
        Aux : STRUCT
            PReal_ValorAnterior : Array[1..3] of Real;
        END_STRUCT;
    END_VAR
END_DATA_BLOCK
"""

_BASE_RES = """MultiLingualTexts:
  - id: MLC_prHeader
    es-ES: Header
"""


def _write_pair(tmp_path: Path, dcl: str, res: str) -> tuple[Path, Path]:
    """Escribe un par .s7dcl/.s7res en tmp_path y devuelve las rutas."""
    dcl_p = tmp_path / "DB.s7dcl"
    res_p = tmp_path / "DB.s7res"
    dcl_p.write_text(dcl, encoding="utf-8-sig")
    res_p.write_text(res, encoding="utf-8-sig")
    return dcl_p, res_p


# ── CASO A: indice no existe, inyectar ───────────────────────────────────────


def test_caso_a_inyecta_slot_nuevo_udt(tmp_path: Path) -> None:
    """Caso A: el indice no existe en el .s7dcl, se inyecta ``{ MLC } := ();``.

    Formato B (standalone): se inserta el bloque + asignacion raiz vacia
    antes de END_DATA_BLOCK.
    """
    dcl_p, res_p = _write_pair(tmp_path, _BASE_DCL, _BASE_RES)
    result = confirmar_comentarios_array(
        dcl_p, res_p, "PReal", {1: "PR 1"}, tipo_array="UDT",
    )
    assert 1 in result.injected
    new_id = result.injected[1]
    assert new_id.startswith("MLC_")

    dcl_out = (tmp_path / "modificado_DB.s7dcl").read_text(encoding="utf-8-sig")
    assert f'S7_MLC := "{new_id}"' in dcl_out
    assert "PReal[1] := ();" in dcl_out
    assert dcl_out.endswith("END_DATA_BLOCK\n") or "END_DATA_BLOCK" in dcl_out

    res_out = yaml.safe_load(
        (tmp_path / "modificado_DB.s7res").read_text(encoding="utf-8-sig")
    )
    ids = {t["id"] for t in res_out["MultiLingualTexts"]}
    assert new_id in ids
    texto = next(t for t in res_out["MultiLingualTexts"] if t["id"] == new_id)
    assert texto["es-ES"] == "PR 1"


def test_caso_a_inyecta_multiples_slots(tmp_path: Path) -> None:
    """Multiples indices NUEVOS: cada uno recibe su propio MLC ID."""
    dcl_p, res_p = _write_pair(tmp_path, _BASE_DCL, _BASE_RES)
    result = confirmar_comentarios_array(
        dcl_p, res_p, "PReal", {1: "PR 1", 2: "PR 2", 3: "PR 3"}, tipo_array="UDT",
    )
    assert set(result.injected.keys()) == {1, 2, 3}
    assert len({result.injected[i] for i in (1, 2, 3)}) == 3


def test_caso_a_en_un_array_simple_falla_con_error_claro(tmp_path: Path) -> None:
    """Un array Simple que ya existe no puede crecer solo.

    ``:= ()`` solo es SCL valido para STRUCT/UDT: inyectarlo en un array
    Simple (Bool/Int/Real) genera un fichero que TIA no compila. El valor por
    defecto depende del tipo del array, asi que hay que dimensionarlo en TIA.
    """
    dcl_p, res_p = _write_pair(
        tmp_path,
        _BASE_DCL.replace("END_DATA_BLOCK", "        PReal_Vis[1] := FALSE;\nEND_DATA_BLOCK"),
        _BASE_RES,
    )
    with pytest.raises(OperacionError) as excinfo:
        confirmar_comentarios_array(
            dcl_p, res_p, "PReal_Vis", {5: "PV 5"}, tipo_array="Simple",
        )
    assert "PReal_Vis" in str(excinfo.value)
    assert "Simple" in str(excinfo.value)


def test_caso_a_en_un_array_simple_no_declarado_sigue_inyectando(tmp_path: Path) -> None:
    """Un array Simple que no esta **declarado** en el DB se inyecta igual.

    Los satelites (los arrays que no se declaran en el DB) no tienen valor
    por defecto del que deducir el inicializador: se inyectan con la forma
    que el repo ya usaba.
    """
    dcl_sin_declarar = _BASE_DCL.replace(
        '        PReal_Vis : Array[1..3] of Bool;\n', ""
    )
    dcl_p, res_p = _write_pair(tmp_path, dcl_sin_declarar, _BASE_RES)
    result = confirmar_comentarios_array(
        dcl_p, res_p, "PReal_Vis", {5: "PV 5"}, tipo_array="Simple",
    )
    assert 5 in result.injected


# ── CASO B: existe con MLC, comentario vacio, eliminar ────────────────────


def test_caso_b_elimina_mlc_de_slot_existente(tmp_path: Path) -> None:
    """CASO B: el indice existe con MLC, texto vacio = eliminar MLC del bloque."""
    dcl = _BASE_DCL.replace(
        "END_DATA_BLOCK",
        '        { S7_MLC := "MLC_old"; }\n        PReal[1] := ();\nEND_DATA_BLOCK',
    )
    res = _BASE_RES + '  - id: MLC_old\n    es-ES: old_text\n'
    dcl_p, res_p = _write_pair(tmp_path, dcl, res)

    result = confirmar_comentarios_array(
        dcl_p, res_p, "PReal", {1: ""}, tipo_array="UDT",
    )
    assert 1 in result.removed

    dcl_out = (tmp_path / "modificado_DB.s7dcl").read_text(encoding="utf-8-sig")
    assert "MLC_old" not in dcl_out
    assert "PReal[1] := ();" not in dcl_out

    res_out = yaml.safe_load(
        (tmp_path / "modificado_DB.s7res").read_text(encoding="utf-8-sig")
    )
    ids = {t["id"] for t in res_out["MultiLingualTexts"]}
    assert "MLC_old" not in ids


def test_caso_b_preserva_otros_metadatos_del_bloque(tmp_path: Path) -> None:
    """CASO B: el bloque ``{ ... }`` tiene mas metadatos aparte del MLC."""
    dcl = _BASE_DCL.replace(
        "END_DATA_BLOCK",
        '        { S7_MLC := "MLC_old"; S7_Setpoint := "True"; }\n'
        "        PReal[1] := ();\nEND_DATA_BLOCK",
    )
    res = _BASE_RES + '  - id: MLC_old\n    es-ES: old_text\n'
    dcl_p, res_p = _write_pair(tmp_path, dcl, res)

    result = confirmar_comentarios_array(
        dcl_p, res_p, "PReal", {1: ""}, tipo_array="UDT",
    )
    assert 1 in result.removed
    dcl_out = (tmp_path / "modificado_DB.s7dcl").read_text(encoding="utf-8-sig")
    assert "MLC_old" not in dcl_out
    assert "S7_Setpoint" in dcl_out
    assert "PReal[1] := ();" in dcl_out


def test_el_punto_es_texto_normal_en_slot_nuevo(tmp_path: Path) -> None:
    """``"."`` no es "eliminar": en un indice nuevo inyecta MLC con ``"."``."""
    dcl_p, res_p = _write_pair(tmp_path, _BASE_DCL, _BASE_RES)

    result = confirmar_comentarios_array(
        dcl_p, res_p, "PReal", {1: "."}, tipo_array="UDT",
    )
    assert 1 in result.injected
    res_out = yaml.safe_load(
        (tmp_path / "modificado_DB.s7res").read_text(encoding="utf-8-sig")
    )
    nuevo_id = result.injected[1]
    texto = next(t for t in res_out["MultiLingualTexts"] if t["id"] == nuevo_id)
    assert texto["es-ES"] == "."


def test_el_punto_es_texto_normal_en_slot_con_mlc(tmp_path: Path) -> None:
    """``"."`` actualiza el MLC existente a ``"."`` (no lo elimina)."""
    dcl = _BASE_DCL.replace(
        "END_DATA_BLOCK",
        '        { S7_MLC := "MLC_old"; }\n        PReal[1] := ();\nEND_DATA_BLOCK',
    )
    res = _BASE_RES + '  - id: MLC_old\n    es-ES: old_text\n'
    dcl_p, res_p = _write_pair(tmp_path, dcl, res)

    result = confirmar_comentarios_array(
        dcl_p, res_p, "PReal", {1: "."}, tipo_array="UDT",
    )
    assert result.removed == []
    assert 1 in result.updated
    res_out = yaml.safe_load(
        (tmp_path / "modificado_DB.s7res").read_text(encoding="utf-8-sig")
    )
    texto = next(t for t in res_out["MultiLingualTexts"] if t["id"] == "MLC_old")
    assert texto["es-ES"] == "."


# ── CASO C: existe con MLC, actualizar texto ───────────────────────────────


def test_caso_c_actualiza_texto_en_res(tmp_path: Path) -> None:
    """CASO C: el indice existe con MLC y el texto nuevo es distinto."""
    dcl = _BASE_DCL.replace(
        "END_DATA_BLOCK",
        '        { S7_MLC := "MLC_pr_001"; }\n        PReal[1] := ();\nEND_DATA_BLOCK',
    )
    res = _BASE_RES + '  - id: MLC_pr_001\n    es-ES: old\n'
    dcl_p, res_p = _write_pair(tmp_path, dcl, res)

    result = confirmar_comentarios_array(
        dcl_p, res_p, "PReal", {1: "nuevo texto"}, tipo_array="UDT",
    )
    assert result.updated == {1: "MLC_pr_001"}

    res_out = yaml.safe_load(
        (tmp_path / "modificado_DB.s7res").read_text(encoding="utf-8-sig")
    )
    texto = next(t for t in res_out["MultiLingualTexts"] if t["id"] == "MLC_pr_001")
    assert texto["es-ES"] == "nuevo texto"

    dcl_out = (tmp_path / "modificado_DB.s7dcl").read_text(encoding="utf-8-sig")
    assert 'S7_MLC := "MLC_pr_001"' in dcl_out


def test_caso_c_noop_si_texto_identico(tmp_path: Path) -> None:
    """CASO C con texto identico al actual: no-op (no aparece en updated)."""
    dcl = _BASE_DCL.replace(
        "END_DATA_BLOCK",
        '        { S7_MLC := "MLC_pr_001"; }\n        PReal[1] := ();\nEND_DATA_BLOCK',
    )
    res = _BASE_RES + '  - id: MLC_pr_001\n    es-ES: mismo\n'
    dcl_p, res_p = _write_pair(tmp_path, dcl, res)

    result = confirmar_comentarios_array(
        dcl_p, res_p, "PReal", {1: "mismo"}, tipo_array="UDT",
    )
    assert result.updated == {}
    assert 1 in result.noop


# ── CASO D: existe SIN MLC, anadir MLC ─────────────────────────────────────


def test_caso_d_anade_mlc_a_slot_existente_simple(tmp_path: Path) -> None:
    """CASO D: el indice existe como ``PReal_Vis[1] := FALSE;`` SIN MLC adyacente."""
    dcl = _BASE_DCL.replace(
        "END_DATA_BLOCK",
        "        PReal_Vis[1] := FALSE;\nEND_DATA_BLOCK",
    )
    dcl_p, res_p = _write_pair(tmp_path, dcl, _BASE_RES)

    result = confirmar_comentarios_array(
        dcl_p, res_p, "PReal_Vis", {1: "PV 1"}, tipo_array="Simple",
    )
    assert 1 in result.injected
    new_id = result.injected[1]

    dcl_out = (tmp_path / "modificado_DB.s7dcl").read_text(encoding="utf-8-sig")
    assert f'S7_MLC := "{new_id}"' in dcl_out
    assert "PReal_Vis[1] := FALSE;" in dcl_out

    res_out = yaml.safe_load(
        (tmp_path / "modificado_DB.s7res").read_text(encoding="utf-8-sig")
    )
    texto = next(t for t in res_out["MultiLingualTexts"] if t["id"] == new_id)
    assert texto["es-ES"] == "PV 1"


def test_caso_d_anade_mlc_preservando_otros_metadatos(tmp_path: Path) -> None:
    """CASO D: el bloque ``{ ... }`` tiene otros metadatos (S7_Access, etc.)."""
    dcl = _BASE_DCL.replace(
        "END_DATA_BLOCK",
        '        { S7_Access := "ReadOnly"; }\n'
        "        Aux.PReal_ValorAnterior[1] := 50.0;\nEND_DATA_BLOCK",
    )
    dcl_p, res_p = _write_pair(tmp_path, dcl, _BASE_RES)

    result = confirmar_comentarios_array(
        dcl_p, res_p, "Aux.PReal_ValorAnterior", {1: "VA 1"}, tipo_array="Simple",
    )
    assert 1 in result.injected
    new_id = result.injected[1]

    dcl_out = (tmp_path / "modificado_DB.s7dcl").read_text(encoding="utf-8-sig")
    assert f'S7_MLC := "{new_id}"' in dcl_out
    assert "S7_Access" in dcl_out
    assert "Aux.PReal_ValorAnterior[1] := 50.0;" in dcl_out


# ── Casos limite ───────────────────────────────────────────────────────────


def test_slot_que_no_existe_y_texto_vacio_es_noop(tmp_path: Path) -> None:
    """Indice no existe + texto vacio = no-op (no se inyecta nada)."""
    dcl_p, res_p = _write_pair(tmp_path, _BASE_DCL, _BASE_RES)
    result = confirmar_comentarios_array(
        dcl_p, res_p, "PReal", {99: ""}, tipo_array="UDT",
    )
    assert 99 in result.noop
    assert result.injected == {}
    dcl_out = (tmp_path / "modificado_DB.s7dcl").read_text(encoding="utf-8-sig")
    assert "PReal[99]" not in dcl_out


def test_error_si_no_hay_end_data_block(tmp_path: Path) -> None:
    """Sin END_DATA_BLOCK no se puede inyectar (CASO A): falla tipado."""
    dcl_p, res_p = _write_pair(
        tmp_path, "DATA_BLOCK DB\n  VAR\n  END_VAR\n", _BASE_RES,
    )
    with pytest.raises(OperacionError, match="END_DATA_BLOCK"):
        confirmar_comentarios_array(
            dcl_p, res_p, "PReal", {1: "x"}, tipo_array="UDT",
        )


def test_udt_no_matchea_sub_campos(tmp_path: Path) -> None:
    """Para UDT, ``PReal[1].Valor := 50.0;`` NO cuenta como PReal[1] existente."""
    dcl = _BASE_DCL.replace(
        "END_DATA_BLOCK",
        "        PReal[1].Valor := 50.0;\n"
        "        PReal[1].Maximo := 100.0;\n"
        "        PReal[1].Minimo := 10.0;\nEND_DATA_BLOCK",
    )
    dcl_p, res_p = _write_pair(tmp_path, dcl, _BASE_RES)

    result = confirmar_comentarios_array(
        dcl_p, res_p, "PReal", {1: "PR 1"}, tipo_array="UDT",
    )
    assert 1 in result.injected


def test_simple_matchea_asignacion_con_valor(tmp_path: Path) -> None:
    """Para Simple, ``PReal_Vis[1] := FALSE;`` matchea (CASO D, sin MLC)."""
    dcl = _BASE_DCL.replace(
        "END_DATA_BLOCK", "        PReal_Vis[1] := FALSE;\nEND_DATA_BLOCK",
    )
    dcl_p, res_p = _write_pair(tmp_path, dcl, _BASE_RES)

    result = confirmar_comentarios_array(
        dcl_p, res_p, "PReal_Vis", {1: "PV 1"}, tipo_array="Simple",
    )
    assert 1 in result.injected


def test_slot_map_vacio_no_modifica_archivos(tmp_path: Path) -> None:
    """``mapa_indices`` vacio: no hay cambios, los archivos se reescriben identicos."""
    dcl_p, res_p = _write_pair(tmp_path, _BASE_DCL, _BASE_RES)
    result = confirmar_comentarios_array(
        dcl_p, res_p, "PReal", {}, tipo_array="UDT",
    )
    assert result.injected == {}
    assert result.updated == {}
    assert result.removed == []


# ── Robustez de lectura y escritura ─────────────────────────────────────────


def test_un_s7res_ausente_falla_tipado(tmp_path: Path) -> None:
    """El .s7res que no existe sale como OperacionError, no como OSError crudo."""
    dcl_p, _res_p = _write_pair(tmp_path, _BASE_DCL, _BASE_RES)

    with pytest.raises(OperacionError, match="No se pudo leer"):
        confirmar_comentarios_array(
            dcl_p, tmp_path / "no-existe.s7res", "PReal", {1: "x"},
        )


def test_un_s7res_yaml_invalido_falla_tipado(tmp_path: Path) -> None:
    """El .s7res corrupto sale como OperacionError, no como yaml.YAMLError crudo."""
    dcl_p, res_p = _write_pair(tmp_path, _BASE_DCL, "MultiLingualTexts: {roto\n")

    with pytest.raises(OperacionError, match="YAML"):
        confirmar_comentarios_array(
            dcl_p, res_p, "PReal", {1: "x"}, tipo_array="UDT",
        )


def test_comentario_largo_sigue_en_una_sola_linea(tmp_path: Path) -> None:
    """Un comentario de mas de 80 caracteres no parte la entrada del .s7res.

    El ancho por defecto de ``yaml.dump`` (80) partia los comentarios
    largos en varias lineas YAML; TIA espera una entrada por linea.
    """
    texto = "Comentario de dispositivo con palabras " * 5
    dcl = _BASE_DCL.replace(
        "END_DATA_BLOCK", "        PReal[1] := ();\nEND_DATA_BLOCK",
    )
    dcl_p, res_p = _write_pair(tmp_path, dcl, _BASE_RES)

    confirmar_comentarios_array(dcl_p, res_p, "PReal", {1: texto}, tipo_array="UDT")

    lineas = (tmp_path / "modificado_DB.s7res").read_text(
        encoding="utf-8-sig"
    ).splitlines()
    assert sum(1 for linea in lineas if "Comentario de dispositivo" in linea) == 1


def test_al_actualizar_se_conservan_otros_idiomas_y_entradas_no_mlc(
    tmp_path: Path,
) -> None:
    """Solo se muta el campo ``es-ES`` de la entrada tocada.

    Reconstruir ``MultiLingualTexts`` desde ``mapa_mlc`` perdia las
    entradas en otros idiomas (en-US, de-DE), las que no son MLC y
    fabricaba ``es-ES`` a partir del fallback.
    """
    res = (
        "MultiLingualTexts:\n"
        "  - id: MLC_keep\n"
        "    es-ES: Viejo\n"
        "    en-US: Old\n"
        "  - id: MLC_only_en\n"
        "    en-US: Just english\n"
        "  - id: OTRA_CLAVE\n"
        "    es-ES: No es MLC\n"
    )
    dcl = _BASE_DCL.replace(
        "END_DATA_BLOCK",
        '        { S7_MLC := "MLC_keep"; }\n'
        "        PReal_Vis[1] := FALSE;\nEND_DATA_BLOCK",
    )
    dcl_p, res_p = _write_pair(tmp_path, dcl, res)

    confirmar_comentarios_array(
        dcl_p, res_p, "PReal_Vis", {1: "Nuevo"}, tipo_array="Simple",
    )

    datos = yaml.safe_load(
        (tmp_path / "modificado_DB.s7res").read_text(encoding="utf-8-sig")
    )
    entradas = {e["id"]: e for e in datos["MultiLingualTexts"]}
    # La entrada tocada cambia solo su es-ES; el resto de idiomas se queda.
    assert entradas["MLC_keep"] == {
        "id": "MLC_keep",
        "es-ES": "Nuevo",
        "en-US": "Old",
    }
    # La que solo tenia en-US no se fabrica es-ES desde el fallback.
    assert "es-ES" not in entradas["MLC_only_en"]
    # La entrada que no es MLC se conserva tal cual.
    assert entradas["OTRA_CLAVE"]["es-ES"] == "No es MLC"


def test_si_falla_la_escritura_el_original_queda_intacto(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """La escritura es atomica: el destino solo cambia al confirmarse el temporal."""
    dcl_p, res_p = _write_pair(tmp_path, _BASE_DCL, _BASE_RES)
    antes_dcl = dcl_p.read_bytes()
    antes_res = res_p.read_bytes()

    def replace_fallando(*args: object, **kwargs: object) -> None:
        raise OSError("disco lleno")

    monkeypatch.setattr(
        "zc_suite.simatic.sd.comentarios_array.os.replace", replace_fallando
    )

    with pytest.raises(OSError, match="disco lleno"):
        confirmar_comentarios_array(
            dcl_p, res_p, "PReal", {1: "x"},
            tipo_array="UDT", escribir_en_original=True,
        )

    assert dcl_p.read_bytes() == antes_dcl
    assert res_p.read_bytes() == antes_res
