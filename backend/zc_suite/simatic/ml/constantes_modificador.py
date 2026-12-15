"""Modificador SimaticML para PlcUserConstant (Siemens TIA Scripting).

Carga un XML SimaticML exportado, permite anadir / eliminar
``<SW.Tags.PlcUserConstant>`` clonando de una plantilla, y guarda el
resultado para importacion posterior via ``import_plc_tags_xml``.

Convenciones del modelo PlcUserConstant:
  - ``<Name>``    <-- ``plc_tag`` (texto, unico por tabla)
  - ``<Value>``   <-- el valor de la constante (entero)
  - ``<Comment>`` <-- descripcion humana (multilingual es-ES)

Restriccion arquitectonica: este modulo es OFFLINE; no importa
``siemens_tia_scripting``. Usa exclusivamente ``xml.etree.ElementTree``.
"""
from __future__ import annotations

import io
import logging
import os
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, cast

from zc_suite.errores import OperacionError
from zc_suite.simatic.ml.rutas_xml import (
    ATTRIBUTE_LIST_TAG,
    MULTI_LINGUAL_TEXT_ITEM_TAG,
    MULTI_LINGUAL_TEXT_TAG,
    NAME_TAG,
    OBJECT_LIST_TAG,
    TEXT_TAG,
    USER_CONSTANT_TAG,
    VALUE_TAG,
)

_logger = logging.getLogger(__name__)


class ModificadorConstantesUsuario:
    """Carga un XML SimaticML y permite mutar PlcUserConstants.

    Inyeccion idempotente: si un PlcUserConstant con el mismo
    ``<Name>`` ya existe, no se vuelve a insertar.

    Convenciones:
      - ``Name``    <-- ``constante.plc_tag``
      - ``Value``   <-- ``constante.valor`` (mapeo IT para diff)
      - ``Comment`` <-- descripcion humana opcional
    """

    def __init__(self, ruta_xml: str | Path) -> None:
        self._path = Path(ruta_xml)
        if not self._path.is_file():
            raise OperacionError(f"No se encontro el archivo XML: '{self._path}'")
        # ``ET.parse`` esta tipado como ``ElementTree[Element | None]`` por
        # invariancia de generics; en la practica nunca devuelve None con
        # un archivo XML valido. Usamos Any para silenciar el warning sin
        # perder el tipado fuerte del ``_root``.
        # Un export truncado o ilegible es fallo esperado (warning sin
        # traceback), no un error interno con traceback crudo.
        try:
            self._tree: Any = ET.parse(str(self._path))
        except (OSError, ET.ParseError) as exc:
            raise OperacionError(f"XML ilegible '{self._path.name}': {exc}") from exc
        self._root: ET.Element = cast(ET.Element, self._tree.getroot())
        self._modified: bool = False
        # La plantilla se guarda al cargar: si despues se borran todas las
        # constantes de la tabla, sigue habiendo una con la que clonar las
        # nuevas. Sin esto, un alta sobre una tabla vacia se pierde.
        self._plantilla: ET.Element | None = self._constante_de_plantilla()
        # El padre de las constantes (el ``ObjectList`` de la ``PlcTagTable``)
        # se guarda al cargar: si la tabla se queda vacia, el alta tiene que
        # insertarse ahi y no en la raiz del documento, que TIA rechaza.
        self._padre_constantes: ET.Element | None = self._padre_de_constantes()

    def guardar(self, ruta_salida: str | Path) -> None:
        """Escribe el arbol XML modificado en ``ruta_salida``.

        Los saltos de linea son ``\\r\\n`` siempre. ``ElementTree.write(ruta)``
        abre el fichero en modo texto y mete el salto de la plataforma: en
        Windows ``\\r\\n`` (lo que hacia main y lo que recibe TIA), en Linux
        ``\\n``. Se fija aqui para no depender del sistema.

        La escritura es atomica (temporal + ``os.replace``): un proceso que
        muera a mitad no deja un XML truncado en ``modified/`` que el import
        posterior rechace sin causa obvia.
        """
        ruta_salida = Path(ruta_salida)
        ruta_salida.parent.mkdir(parents=True, exist_ok=True)
        # Registrar el namespace del root como predeterminado: sin el,
        # ElementTree escribe todos los tags con el prefijo inventado
        # ``ns0:``. La lectura es namespace-agnostica; la escritura debe
        # preservar el formato del original.
        uri = self._root.tag.split("}", 1)[0][1:] if "}" in self._root.tag else ""
        if uri:
            ET.register_namespace("", uri)
        buffer = io.BytesIO()
        self._tree.write(buffer, encoding="utf-8", xml_declaration=True)
        datos = buffer.getvalue().replace(b"\n", b"\r\n")
        temporal = ruta_salida.with_suffix(ruta_salida.suffix + ".tmp")
        temporal.write_bytes(datos)
        os.replace(temporal, ruta_salida)

    def modificado(self) -> bool:
        """Devuelve ``True`` si anadir o eliminar mutaron el DOM."""
        return self._modified

    # =================================================================
    # PlcUserConstant: anadir y eliminar constantes
    # =================================================================
    #
    # Las constantes de usuario viven como PlcUserConstant en las tag tables
    # (p.ej. 2000_Disp_ED, 0_Config_Dispositivos). El esquema es:
    #   <SW.Tags.PlcUserConstant ID="...">
    #     <AttributeList>
    #       <Name>...</Name>           (plc_tag)
    #       <DataTypeName>Int</DataTypeName>
    #       <Value>5</Value>           (valor)
    #     </AttributeList>
    #   </SW.Tags.PlcUserConstant>

    def leer_constantes_con_valores(self) -> dict[str, str]:
        """Itera PlcUserConstants y devuelve ``{value_str: plc_tag}``.

        Shape invertido vs ``ParserConstantesUsuario.leer_constantes``
        (que devuelve ``{name: value_int}``): aqui la clave es el
        ``<Value>`` (string) y el valor es el ``<Name>`` (plc_tag).
        El caller (preview de constantes) necesita este shape
        para hacer el diff contra el el libro maestro.

        Solo incluye constantes casteables a int (igual que el
        parser).
        """
        resultado: dict[str, str] = {}
        for const in self._root.findall(f".//{USER_CONSTANT_TAG}"):
            name_el = const.find(f".//{NAME_TAG}")
            value_el = const.find(f".//{VALUE_TAG}")
            if name_el is None or value_el is None:
                continue
            name = (name_el.text or "").strip()
            value = (value_el.text or "").strip()
            if not name or not value:
                continue
            try:
                int(value)
            except ValueError:
                continue
            resultado[value] = name
        return resultado

    def leer_constantes_con_comentarios(self) -> dict[str, dict[str, str | None]]:
        """Itera PlcUserConstants y devuelve ``{value_str: {"name", "comment"}}``.

        Igual que ``leer_constantes_con_valores`` pero captura
        tambien el ``<Comment>`` per-constant (primer
        ``<MultilingualTextItem>/<Text>``). ``comment`` es ``None`` si
        la constant existe sin comment inicializado o con texto vacio.

        Usado por el preview de entidades: el comment per-constant
        tiene prioridad sobre el comment del indice del DB a la hora de
        comparar TIA vs el libro maestro en el diff unificado. El operario suele
        configurar el comment en la tabla de constantes, no en el indice
        del array del DB.
        """
        resultado: dict[str, dict[str, str | None]] = {}
        for const in self._root.findall(f".//{USER_CONSTANT_TAG}"):
            name_el = const.find(f".//{NAME_TAG}")
            value_el = const.find(f".//{VALUE_TAG}")
            if name_el is None or value_el is None:
                continue
            name = (name_el.text or "").strip()
            value = (value_el.text or "").strip()
            if not name or not value:
                continue
            try:
                int(value)
            except ValueError:
                continue
            comment: str | None = None
            mlti = const.find(".//{*}MultilingualTextItem")
            if mlti is not None:
                text_el = mlti.find(".//{*}Text")
                if text_el is not None and text_el.text:
                    stripped = text_el.text.strip()
                    if stripped:
                        comment = stripped
            resultado[value] = {"name": name, "comment": comment}
        return resultado

    def _constante_de_plantilla(self) -> ET.Element | None:
        """Devuelve el primer PlcUserConstant del documento como plantilla."""
        tags = self._root.findall(f".//{USER_CONSTANT_TAG}")
        return tags[0] if tags else None

    def _padre_de_constantes(self) -> ET.Element | None:
        """El padre de las constantes: el ``ObjectList`` de la ``PlcTagTable``.

        Es donde tienen que vivir los ``PlcUserConstant``. Si el documento no
        tiene ninguna constante, se devuelve el ``ObjectList`` que contenga
        el resto del contenido de la tabla (para el alta sobre una tabla
        vacia).
        """
        tags = self._root.findall(f".//{USER_CONSTANT_TAG}")
        if tags:
            return self._padre_de(tags[0])
        # Sin constantes: el ``ObjectList`` de la tabla. Se busca el primer
        # ``ObjectList`` del documento que contenga algo (la tabla con sus
        # tags), que es donde las nuevas constantes deben ir.
        for object_list in self._root.findall(f".//{OBJECT_LIST_TAG}"):
            return object_list
        return None

    def _nombres_de_constantes_existentes(self) -> set[str]:
        """Devuelve el conjunto de ``<Name>`` ya presentes."""
        resultado: set[str] = set()
        for const in self._root.findall(f".//{USER_CONSTANT_TAG}"):
            name_el = const.find(f".//{NAME_TAG}")
            if name_el is not None and name_el.text:
                resultado.add(name_el.text.strip())
        return resultado

    def anadir_constantes_de_tabla(
        self,
        table_name: str,
        constantes: list[dict[str, str]],
    ) -> int:
        """Anade PlcUserConstants a la tabla cuyo stem coincide con ``table_name``.

        Convencion: el archivo XML se llama igual que la tabla TIA
        (p.ej. ``2000_Disp_ED.xml`` para la tabla ``2000_Disp_ED``).
        Si el stem no coincide, no se hace nada (devuelve 0).

        Cada dict debe contener ``plc_tag`` (el Name) y ``valor`` (el Value).
        ``comment`` es opcional (default: vacio).

        Returns:
            Numero de PlcUserConstants anadidos.
        """
        stem_match = self._path.stem == table_name
        _logger.debug(
            f"ModificadorConstantesUsuario.anadir_constantes_de_tabla: "
            f"table={table_name!r} ({len(constantes)} disp, "
            f"stem_match={stem_match}, file={self._path.name})"
        )
        if not stem_match:
            return 0
        template = self._plantilla
        if template is None:
            _logger.warning(
                f"ModificadorConstantesUsuario: no template PlcUserConstant "
                f"encontrado en '{self._path.name}', 0 anadidos"
            )
            return 0
        existing_names = self._nombres_de_constantes_existentes()
        added = 0
        skipped: list[tuple[str, str]] = []
        # max_id se actualiza despues de CADA add, para que el siguiente
        # nuevo constant empiece DESPUES de los IDs ya asignados. Sin
        # esto, dos adds consecutivos comparten los mismos IDs y TIA V21
        # rechaza el import con "Duplicate Simatic ML ID".
        max_id = self._id_maximo_del_documento()
        for dto in constantes:
            name = dto.get("plc_tag", "").strip()
            if not name:
                skipped.append((dto.get("valor", "").strip(), "plc_tag vacio"))
                continue
            if name in existing_names:
                # El diff razona por valor y el modificador por nombre: un
                # add cuyo nombre ya existe en la tabla (con otro valor) no
                # se puede escribir. Sin avisar, el preview (que cuenta
                # por valor) promete mas tags de los que acaban en TIA.
                skipped.append((name, "el nombre ya existe en la tabla"))
                continue
            value_str = dto.get("valor", "").strip()
            comment = dto.get("comment", "").strip()
            new_const = self._copiar_elemento(template)
            # CRITICO: renumerar TODOS los IDs del subtree del nuevo
            # constant. Si no, los nuevos elementos tienen los mismos
            # IDs que el template (p.ej. "1", "2", "3"...) y TIA V21
            # rechaza el import con "Duplicate Simatic ML ID".
            ids_in_subtree = sum(
                1 for sub in new_const.iter() if "ID" in sub.attrib
            )
            self._renumerar_ids(new_const, inicio=max_id + 1)
            max_id += ids_in_subtree
            name_el = new_const.find(f".//{NAME_TAG}")
            if name_el is not None:
                name_el.text = name
            value_el = new_const.find(f".//{VALUE_TAG}")
            if value_el is not None:
                value_el.text = value_str
            if comment:
                self._inyectar_comentario_multilingue(new_const, comment)
            self._anadir_despues_de_la_ultima(new_const)
            existing_names.add(name)
            added += 1
        if added > 0:
            self._modified = True
        _logger.debug(
            f"ModificadorConstantesUsuario: +{added} anadidos en '{table_name}' "
            f"(de {len(constantes)} solicitados)"
        )
        if skipped:
            detalle = "; ".join(
                f"'{nombre}' ({motivo})" for nombre, motivo in skipped[:20]
            )
            if len(skipped) > 20:
                detalle += f"; ... y {len(skipped) - 20} mas"
            _logger.warning(
                f"ModificadorConstantesUsuario: +{added} anadidos en "
                f"'{table_name}' (de {len(constantes)} solicitados); "
                f"{len(skipped)} omitidos: {detalle}"
            )
        return added

    def _id_maximo_del_documento(self) -> int:
        """Devuelve el maximo ID numerico usado en el documento.

        Recorre todos los elementos y devuelve el maximo valor del
        atributo ``ID`` que sea convertible a int. Si no hay IDs
        numericos, devuelve -1.

        IMPORTANTE: Siemens exporta los IDs en hexadecimal MAYUSCULA sin
        prefijo (``"0"``, ``"1"``, ``"A"``, ``"FF"``...). Usar
        ``int(id_str, 0)`` es un BUG porque solo acepta hex con prefijo
        ``0x``; los IDs ``"A"``/``"B"``/``"C"`` se ignoran y el calculo
        se queda corto, colisionando con los nuevos constants.
        """
        max_id = -1
        for elemento in self._root.iter():
            id_str = elemento.get("ID", "")
            if not id_str:
                continue
            try:
                # Siemens siempre emite hex mayuscula sin prefijo.
                # ``int(x, 16)`` acepta tanto ``"0"`` (decimal==hex==0) como
                # ``"A"``/``"FF"``. Si el esquema cambiase a decimal/otro,
                # el ``except`` lo descartaria silenciosamente.
                id_int = int(id_str, 16)
                if id_int > max_id:
                    max_id = id_int
            except (ValueError, TypeError):
                continue
        return max_id

    @staticmethod
    def _renumerar_ids(elemento: ET.Element, inicio: int) -> None:
        """Renumera todos los atributos ``ID`` del subtree de ``elemento``.

        Asigna IDs correlativos empezando en ``inicio`` (inicio, inicio+1,
        inicio+2, ...) en orden de documento. Esto evita colisiones
        con los IDs existentes cuando se inserta un nuevo constant
        clonado del template.
        """
        next_id = inicio
        for sub in elemento.iter():
            if "ID" in sub.attrib:
                sub.set("ID", f"{next_id:x}".upper())  # hex mayusculas (formato Siemens)
                next_id += 1

    def eliminar_constantes_por_valor(self, valores_a_eliminar: set[str]) -> int:
        """Elimina PlcUserConstants cuyo ``<Value>`` esta en ``valores_a_eliminar``.

        Returns:
            Numero de PlcUserConstants eliminados.
        """
        if not valores_a_eliminar:
            return 0
        _logger.debug(
            f"ModificadorConstantesUsuario.eliminar_constantes_por_valor: "
            f"{len(valores_a_eliminar)} valores a eliminar de '{self._path.name}'"
        )
        removed = 0
        for const in list(self._root.findall(f".//{USER_CONSTANT_TAG}")):
            value_el = const.find(f".//{VALUE_TAG}")
            if value_el is None or value_el.text is None:
                continue
            if value_el.text.strip() not in valores_a_eliminar:
                continue
            parent = self._padre_de(const)
            if parent is not None:
                parent.remove(const)
                removed += 1
        if removed > 0:
            self._modified = True
        _logger.debug(
            f"ModificadorConstantesUsuario: -{removed} eliminados de "
            f"'{self._path.name}' (de {len(valores_a_eliminar)} solicitados)"
        )
        return removed

    def eliminar_constantes_por_nombre(self, nombres_a_eliminar: set[str]) -> int:
        """Elimina PlcUserConstants cuyo ``<Name>`` esta en ``nombres_a_eliminar``.

        Variante de ``eliminar_constantes_por_valor`` (que opera por <Value>):
        aqui el match es por el plc_tag canonico del el libro maestro. Usado por
        el sync de entidades (D.2) para borrar las PlcConstants
        marcadas como ``eliminar`` en el diff unificado.

        Returns:
            Numero de PlcUserConstants eliminados.
        """
        if not nombres_a_eliminar:
            return 0
        _logger.debug(
            f"ModificadorConstantesUsuario.eliminar_constantes_por_nombre: "
            f"{len(nombres_a_eliminar)} names a eliminar de '{self._path.name}'"
        )
        removed = 0
        for const in list(self._root.findall(f".//{USER_CONSTANT_TAG}")):
            name_el = const.find(f".//{NAME_TAG}")
            if name_el is None or name_el.text is None:
                continue
            if name_el.text.strip() not in nombres_a_eliminar:
                continue
            parent = self._padre_de(const)
            if parent is not None:
                parent.remove(const)
                removed += 1
        if removed > 0:
            self._modified = True
        _logger.debug(
            f"ModificadorConstantesUsuario.eliminar_constantes_por_nombre: "
            f"-{removed} eliminados de '{self._path.name}'"
        )
        return removed

    def actualizar_comentario(self, nombre_plc: str, comentario: str) -> bool:
        """Actualiza el ``<Comment>`` per-constant del PlcUserConstant.

        True si encontro y modifico la constant. False si no existe.
        Wrapper publico de ``_inyectar_comentario_multilingue`` para uso
        desde los FBs de sync (D.2).

        Args:
            nombre_plc: ``<Name>`` de la PlcUserConstant a actualizar.
            comentario: nuevo texto (string vacio ``""`` = limpiar comment).

        Returns:
            True si modifico la constant, False si no la encontro.
        """
        for const in self._root.findall(f".//{USER_CONSTANT_TAG}"):
            name_el = const.find(f".//{NAME_TAG}")
            if name_el is None or name_el.text is None:
                continue
            if name_el.text.strip() != nombre_plc:
                continue
            self._inyectar_comentario_multilingue(const, comentario)
            self._modified = True
            _logger.debug(
                f"ModificadorConstantesUsuario.actualizar_comentario: "
                f"'{nombre_plc}' comment actualizado en '{self._path.name}'"
            )
            return True
        _logger.warning(
            f"ModificadorConstantesUsuario.actualizar_comentario: "
            f"'{nombre_plc}' no encontrado en '{self._path.name}'"
        )
        return False

    @staticmethod
    def _copiar_elemento(elemento: ET.Element) -> ET.Element:
        """Devuelve una copia profunda de un Element."""
        from copy import deepcopy
        return deepcopy(elemento)

    def _inyectar_comentario_multilingue(
        self, const: ET.Element, text: str
    ) -> None:
        """Inyecta/actualiza el comment per-constant en la jerarquia canonica Siemens.

        TIA V21 espera el comment DENTRO del ``<ObjectList>`` del
        ``PlcUserConstant``, NO como hijo directo. Estructura canonica:

            <PlcUserConstant>
              <AttributeList>...</AttributeList>
              <ObjectList>
                <MultilingualText CompositionName="Comment">
                  <ObjectList>
                    <MultilingualTextItem>
                      <AttributeList>
                        <Culture>es-ES</Culture>
                        <Text>{text}</Text>
                      </AttributeList>
                    </MultilingualTextItem>
                  </ObjectList>
                </MultilingualText>
              </ObjectList>
            </PlcUserConstant>

        Antes del fix, el helper creaba un ``<Comment>`` hermano
        de ``<AttributeList>`` y ``<ObjectList>`` — eso es XML
        estructuralmente invalido para V21, que rechaza con
        ``OpennessAccessException: CommitOnDispose`` al hacer el
        ``import_plc_tags_xml``.

        Comportamiento:
          - Si el constant ya tiene un ``<MultilingualText
            CompositionName="Comment">`` dentro de su ``<ObjectList>``:
            reemplaza el ``<Text>`` del primer
            ``<MultilingualTextItem>`` (preserva el resto de la
            estructura).
          - Si no lo tiene: crea la estructura canonica DENTRO del
            ``<ObjectList>`` existente.
          - ``text`` vacio ``""``: deja ``<Text />`` (vacio, no elimina
          la entrada).

        Raises:
          RuntimeError: si el constant no tiene ``<ObjectList>``
            (estructura corrupta del template).
        """
        object_list = self._asegurar_object_list(const)
        mlt = self._localizar_multilingual_text(object_list)
        text_el = self._asegurar_multilingual_text(object_list, mlt)
        # Actualizar el texto (string vacio = limpiar).
        text_el.text = text if text else None

    def _asegurar_object_list(self, const: ET.Element) -> ET.Element:
        """Devuelve el ``<ObjectList>`` hijo directo de ``const``.

        Crearlo si no existe: en TIA real los constants SIEMPRE tienen
        ObjectList; la creacion es solo defensa contra templates corruptos
        (e.g. tests).
        """
        object_list_local = OBJECT_LIST_TAG.split("}", 1)[-1]

        # Buscar <ObjectList> hijo directo. element.find() requiere el
        # nombre con namespace completo; usamos XPath wildcard para
        # soportar tanto ``{*}ObjectList`` como ``{ns}ObjectList``.
        object_list = const.find(f"./{OBJECT_LIST_TAG}")
        if object_list is not None:
            return object_list
        name_text = ""
        name_el = const.find(NAME_TAG)
        if name_el is not None:
            name_text = str(name_el.text or "")
        # Usar el mismo namespace que el padre.
        local_ns = (
            const.tag.split("}", 1)[0] + "}"
            if "}" in const.tag else ""
        )
        object_list = ET.SubElement(const, local_ns + object_list_local)
        _logger.debug(
            f"ModificadorConstantesUsuario._inyectar_comentario_multilingue: "
            f"constant '{name_text}' no tenia <ObjectList>; creado"
        )
        return object_list

    @staticmethod
    def _localizar_multilingual_text(object_list: ET.Element) -> ET.Element | None:
        """El ``<MultilingualText CompositionName="Comment">`` de ``object_list``.

        ``None`` si no existe. child.tag incluye el namespace completo
        (e.g. ``{http://...}MultilingualText``); se compara solo el local
        name (parte tras ``}``).
        """
        multi_text_local = MULTI_LINGUAL_TEXT_TAG.split("}", 1)[-1]
        for child in object_list:
            local = child.tag.split("}", 1)[-1] if "}" in child.tag else child.tag
            if local == multi_text_local and child.get(
                "CompositionName", ""
            ) == "Comment":
                return child
        return None

    def _asegurar_multilingual_text(
        self, object_list: ET.Element, mlt: ET.Element | None
    ) -> ET.Element:
        """El elemento ``<Text>`` donde inyectar el comentario, creandolo si no existe.

        Si ``mlt`` es ``None`` crea la estructura canonica DENTRO de
        ``<ObjectList>``; si existe, reusa su primer
        ``<MultilingualTextItem>`` (o lo crea si falta).
        """
        object_list_local = OBJECT_LIST_TAG.split("}", 1)[-1]
        text_local = TEXT_TAG.split("}", 1)[-1]
        if mlt is None:
            # Crear la estructura canonica DENTRO de <ObjectList>.
            # Usar el mismo namespace que el padre para consistencia.
            local_ns = (
                object_list.tag.split("}", 1)[0] + "}"
                if "}" in object_list.tag else ""
            )
            mlt = ET.SubElement(
                object_list,
                local_ns + MULTI_LINGUAL_TEXT_TAG.split("}", 1)[-1],
                {"CompositionName": "Comment"},
            )
            mlt_inner_ol = ET.SubElement(mlt, local_ns + object_list_local)
            mlti = ET.SubElement(
                mlt_inner_ol,
                local_ns + "MultilingualTextItem",
                {"CompositionName": "Items"},
            )
            mlti_al = ET.SubElement(mlti, local_ns + "AttributeList")
            ET.SubElement(mlti_al, local_ns + "Culture").text = "es-ES"
            return ET.SubElement(mlti_al, local_ns + text_local)
        # Reusar el primer <MultilingualTextItem> existente.
        # Todos los segmentos llevan el comodin de namespace: uno sin
        # cualificar solo matchea tags sin namespace, y con un XML que
        # declare ``xmlns=`` la reutilizacion no encontraba el item y
        # creaba un segundo dentro del mismo MultilingualText.
        mlti = mlt.find(f"{OBJECT_LIST_TAG}/{MULTI_LINGUAL_TEXT_ITEM_TAG}")
        if mlti is None:
            # Tag local: usar el mismo namespace que mlt (heredado).
            local_ns = mlt.tag.split("}", 1)[0] + "}" if "}" in mlt.tag else ""
            mlt_inner_ol = ET.SubElement(mlt, local_ns + object_list_local)
            mlti = ET.SubElement(
                mlt_inner_ol,
                local_ns + "MultilingualTextItem",
                {"CompositionName": "Items"},
            )
            mlti_al = ET.SubElement(mlti, local_ns + "AttributeList")
            ET.SubElement(mlti_al, local_ns + "Culture").text = "es-ES"
            return ET.SubElement(mlti_al, local_ns + text_local)
        text_el = mlti.find(f"{ATTRIBUTE_LIST_TAG}/{TEXT_TAG}")
        if text_el is None:
            text_el = ET.SubElement(
                mlti.find(ATTRIBUTE_LIST_TAG),
                text_local,
            )
        return text_el

    def _anadir_despues_de_la_ultima(self, new_const: ET.Element) -> None:
        """Inserta ``new_const`` tras el ultimo PlcUserConstant hermano si existe.

        Si la tabla se ha quedado sin constantes, se inserta en el
        ``ObjectList`` que se guardo al cargar: en la raiz del documento TIA
        rechazaria el XML.
        """
        consts = self._root.findall(f".//{USER_CONSTANT_TAG}")
        last = consts[-1] if consts else None
        if last is not None and last is not new_const:
            parent = self._padre_de(last)
            if parent is not None:
                idx = list(parent).index(last)
                parent.insert(idx + 1, new_const)
                return
        # Tabla vacia: el padre guardado es el sitio correcto. Sin el, el
        # constante queda colgando de la raiz y TIA no lo acepta.
        if self._padre_constantes is not None:
            self._padre_constantes.append(new_const)
            return
        self._root.append(new_const)

    def _padre_de(
        self, target: ET.Element
    ) -> ET.Element | None:
        """Busca el elemento padre de ``target`` recorriendo el arbol."""
        for parent in self._root.iter():
            for child in list(parent):
                if child is target:
                    return parent
        return None
