# Changelog

Formato Keep a Changelog. Fechas en `YYYY-MM-DD`.

## [No publicado]

### Added

- 2026-12-02 — Tokens de color centralizados en `frontend/src/assets/tokens.css` como unica fuente de color, con guard que rechaza cualquier color suelto fuera de el. shadcn-vue como base de los controles: 13 primitivos en `frontend/src/components/ui/` mapeados a los tokens, y guard de controles nativos con lista de excepciones por elemento.
- 2026-11-20 — Edición de las propiedades de cabecera de un bloque (`Title`, `Comment`, `Author`, `Version`): el bloque se exporta a SimaticSD, se edita en disco y se reimporta en TIA (match UPDATE por nombre). El editor de bloques habilita los cuatro campos; solo en TIA Portal V21 o superior.
- 2026-11-19 — Nivel de log propio `OK` (26) en el núcleo y `normalizar_nivel`: el evento `log` publica un `nivel` cerrado (`info`, `success`, `warning`, `error`) y el trabajo terminado se registra en `OK`, que la consola web pinta en verde.
- 2026-11-17 — Módulo común de sincronización en `areas/alimentacion/sincronizacion_comun.py`: estado de transacciones, `compilar_con_aviso`, `datos_compilacion`, `mensaje_corto` y `localizar_xml`, reutilizados por los cuatro FB.

### Changed

- 2026-12-03 — Minimo de 14rem en las tablas: el contenedor de cada tabla lleva `min-h-[14rem]`, el scroll pasa a la tabla y la pagina no scrollea.
- 2026-11-28 — `docs/NUEVA_AREA.md` refleja la firma real de `catalogo` (con `ruta_config`), el prefijo real `/api/v1/areas/<id>` y el formato real de `frontend/src/areas/<id>/index.js`. El mensaje del editor de bloques ya no dice "transacción atómica": un lote que mezcla Name/Number con Title/Comment/Author/Version abre dos transacciones. El Lote 14 (fusionar las parejas previsualizar/aplicar) queda superado. Hay CI en GitHub Actions con ruff y pytest, y con vitest y build del frontend.
- 2026-11-19 — Menú del área de alimentación: Entidades va antes que Procesos. El inicio del área añade la tarjeta de Entidades, que en `main` no tenía.
- 2026-11-17 — Dispositivos, Entidades y Procesos usan el módulo común; el resultado `compilacion` de los tres sync pasa a detalle string y Crear conserva el shape `{ok, error, detalle}`.
- 2026-11-17 — Los cuatro FB se dividen en pasos y helpers con responsabilidad única; ninguna función de los cuatro ficheros supera 100 líneas.
- 2026-11-17 — `ConfigError` hereda de `ZCError`; las respuestas HTTP de la ruta de plantillas (200/400/500) no cambian.
- 2026-11-17 — Textos de la web alineados con `main`: botón y mensaje de éxito de Crear proceso, `Parametros Reales` en Definición, título de la pantalla de inicio y descripción del área.
- 2026-11-17 — Documentación de reescritura actualizada: forma real de `compilacion` y lista de textos nuevos deliberados.

### Fixed

- 2026-12-03 — El boton de cerrar el aviso de error del Excel y los cuatro links del editor de bloques quedaban con el radio y la fuente heredados del primitivo `Button` de shadcn-vue (radio 6px, 14px, peso 500) en vez de los valores de `main` (radio 0, 12px, peso 400).
- 2026-11-19 — Los errores de compilación de TIA se registran en nivel `error` y llevan en `detalle` todos los mensajes de cada bloque: antes la consola web solo recibía un resumen en ámbar con el primer mensaje de cada bloque, y el resto se perdía en el DEBUG que el bus no publica.
- 2026-11-19 — La consola web vuelve a tener colores: el verde, el ámbar y el rojo salían de un nivel `success` que el backend ya no publicaba.
- 2026-11-19 — Los avisos del Excel maestro y el aviso de cancelación se pintan en ámbar en vez de en neutro.
- 2026-11-19 — Los textos de la SPA ya no mandan al operario a pulsar un botón "Actualizar" que no existe: el Excel se sube al elegir el fichero en "Carga excel" (Definición programación, Procesos) y la referencia de UI se alinea.
- 2026-11-17 — La tarjeta "Crear proceso" de Procesos hace scroll vertical; el botón de aplicar es alcanzable a 900 y 1080 px y las tablas no se aplastan.
- 2026-11-17 — La compilación de Crear proceso solo se muestra cuando falla; en caso contrario ya no aparece el detalle técnico.
- 2026-11-17 — La nota de TIA V21 solo aparece cuando la versión conectada es anterior a V21.
- 2026-11-17 — El test de unicidad de IDs MLC actualiza el conjunto `used` como exige el contrato de `siguiente_id_mlc`.
