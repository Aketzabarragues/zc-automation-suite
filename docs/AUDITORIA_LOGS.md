# Auditoría del sistema de logs

Auditoría de extremo a extremo del uso y la arquitectura del sistema de logs de
`zc-automation-suite`: backend (doble canal `logging` + SSE), puente SSE, stores
y consola visual del frontend.

Alcance: 6 lotes, auditoría de solo lectura. Cada lote se ejecuta con un
subagente Qwen local, estrictamente secuencial (una GPU, nunca en paralelo).

Contexto verificado durante la auditoría:

- El puente `logging` → SSE se engancha al logger `zc_suite` (no al root) en
  `backend/zc_suite/nucleo/web/app.py:303-307`, y `HandlerEventos` publica desde
  INFO en `backend/zc_suite/nucleo/tia/eventos.py:329`.
- Consecuencia: **todo** `logger.*` de la app llega a `zc.log` **y** a la
  consola del operario (una vez calling `crear_app()`), y **nada** de lo que
  solo va a `job.log` llega al fichero.
- El vocabulario cerrado de la UI es `info` / `success` / `warning` / `error`.
  `normalizar_nivel` mapea `critical` → `error`; DEBUG nunca llega a SSE.

---

## Resumen ejecutivo

### Cómo funciona hoy

Hay **dos canales** que nunca se cruzan:

| Canal | Ruta | Llega a `zc.log` | Llega a la consola | Lo usa |
|---|---|---|---|---|
| `logging` | logger → handler de fichero + `HandlerEventos` | Sí | Sí (desde INFO) | Casi todo el backend |
| `job.log` | `Job.log` → `tia.publicar` → SSE | **No** | Sí | Los FBs del área |

El puente `logging` → SSE funciona bien: es thread-safe, no recursiona, tiene
backpressure acotado (`max_eventos=100` por suscriptor, con descarte solo de
`log`→`progress`) y el DEBUG nunca sale a la consola. El bus y el endpoint SSE
están sólidos.

El problema es de **disciplina de emisión**, no de arquitectura: el sistema
tiene tres rutas de salida que se solapan y nadie gobierna cuál usar.

1. **Duplicación.** La causa raíz es que `Job.log` (`job.py:291-299`) salta
   `logging` y va directo a SSE, mientras que el logger del área ya publica
   al mismo bus a través del puente. Los FBs hacen las dos cosas con el mismo
   texto: **15 pares** `logger.warning(aviso)` + `job.log(aviso)` en el área
   (`generar_prevision` y `sincronizar` de dispositivos, entidades y procesos,
   más `_recalcular.py`). Cada aviso sale **dos veces** en la consola del
   operario.

2. **Pérdida.** Lo que sale solo por `job.log` nunca llega a `zc.log`: el
   soporte no puede reconstruir lo que vio el operario. Casos: los avisos del
   Excel (`excel/cargar.py:87`), los avisos de edición de entidades
   (`entidades/sincronizar.py:172`) y la importación de bloques
   (`tia_ops/importar.py:81` a nivel INFO, que además enseña una ruta del
   disco al operario).

3. **Ruido.** El banner de arranque (8-10 líneas), el menú de la bandeja, la
   doble línea "servidor escuchando" y la línea de `tia_ops/importar.py:81`
   llegan a la consola del operario porque están en INFO y el bridge publica
   desde INFO. En paralelo, lo que de verdad importa (el fallo de un job)
   se registra **tres veces** (`job.paso` + `servicio._ejecutar` +
   `Job.finalizar`) y el traceback **dos**.

4. **Traza diagnóstica perdida.** `except Exception` en
   `_recalcular.py:47-55` y `sincronizacion_comun.py:229-233` degrada bugs
   inesperados a avisos de una línea sin `exc_info`: el traceback no queda en
   ningún canal. Y en dev (`iniciar.py`) el logging ni siquiera está
   configurado: los INFO se descartan en silencio.

5. **Frontend.** El store está acotado (`MAXIMO_MENSAJES=500`) y no tiene
   fuga. Los problemas son de UX: tras una reconexión no hay marca de que se
   perdieron logs; el nivel se señala solo por color, con contraste por
   debajo de AA; y la consola no se ve en la pantalla de bienvenida.

### Diagnóstico

El puente `logging` → SSE es la pieza acertada: un solo punto de entrada al
bus, thread-safe, con backpressure. El fallo es que existe un **segundo
punto de entrada al bus** (`Job.log` → `tia.publicar`) que se salta el
`logging`, y que la documentación de cada FB escribe "log + job.log" sin
saber que el `logger` ya publica.

**La regla que falta:** un aviso no fatal se emite **una sola vez** por
`logger.warning` (el bridge ya lo lleva a la consola y al fichero), y
`job.log` queda reservado para lo que el bridge no cubre. Eso elimina los 15
pares duplicados de una pasada de borrado, sin añadir ninguna capa.

### Plan de refactorización

#### P1 — Corregir el contrato de emisión (borra duplicados y ruido) — [RESUELTO]

Aplicado en `feature/ui-shadcn-puro`. Verificación: `pytest tests/` 1382
pasados, `ruff check .` limpio, `npm test` 304 pasados.

1. **Unificar el canal de los FBs** (L2-A1, L5-M1, L4-M1) **[RESUELTO]**: los
   15 `job.log` emparejados, borrados; `Job.log` ahora emite con
   `logger.log(_NIVELES_LOG.get(nivel, logging.INFO), mensaje)`, así que el
   bus SSE y `zc.log` reciben la misma línea por un único punto de entrada.
   `excel/cargar.py:87` pasa a `logger.warning(aviso)`.
2. **Bajar a DEBUG el ruido que llega a la consola** (L1-M1, L3-M1,
   L1-B8) **[RESUELTO]**: banner de arranque a `logger.debug` (y fuera el
   bucle "Area registrada" con su parámetro `ids_areas`), `main.py:361`
   ("ZC Automation Suite escuchando") fuera — queda `servidor.py:130` — y
   `tia_ops/importar.py:81` a `logger.debug`.
3. **Registrar el fallo del job una sola vez** (L2-M1) **[RESUELTO]**:
   `Job.finalizar(estado, error)` ya no lleva `traza` ni `nivel` ni registra
   el fallo; `_ejecutar` lo hace una vez con `job.id` y `logger.exception`
   para lo inesperado.
4. **Restaurar la traza de lo inesperado** (L4-M2, L4-M3) **[RESUELTO]**:
   `_recalcular.py` separa `(ZCError, TIAError)` (warning sin traza) del
   fallo inesperado (`logger.error` con `exc_info=True` y `extra={"detalle":
   ...}` corto: la traza queda en `zc.log` y el bridge no vuelca el traceback
   crudo a la consola). `sincronizacion_comun.py` idem.
5. **Marcar los fallos esperados sin traceback** (L1-M3) **[RESUELTO]**:
   `recargar_config_app` distingue `ConfigError` (warning de una línea) del
   resto (`logger.exception`).
6. **Configurar el logging en dev** (L1-M4) **[RESUELTO]**: `arrancar()`
   llama a `logs.configurar_logging()` y `logs.instalar_hooks_de_excepcion()`
   al principio, y `instalar_hooks_de_excepcion()` pasa a ser idempotente
   (`_hooks_hecho`), de modo que el flujo de `main()` no encadena los hooks
   dos veces.

Tests nuevos: `test_el_log_del_trabajo_queda_en_el_log_de_fichero`,
`test_el_fallo_del_trabajo_se_registra_una_sola_vez`,
`test_el_banner_de_arranque_no_se_publica_en_el_bus_sse`,
`test_el_area_registrada_se_publica_una_sola_vez`,
`test_cada_aviso_se_publica_una_sola_vez_en_el_bus`,
`test_el_recalculo_con_fallo_esperado_no_lleva_traza`.

Fuera de P1, pendiente en P2: `procesos/generar_prevision.py:319-321` y
`:327-329` conservan su par `logger.warning` + `job.log` (fichero fuera de
los lotes auditados), y `entidades/sincronizar.py:172` sigue igual.

#### P2 — Consolidar convenciones y limpiar el código muerto — [RESUELTO]

Aplicado en `feature/ui-shadcn-puro`. Verificación: `pytest tests/` 1388
pasados, `ruff check .` limpio.

7. **Fijar la convención de niveles y prefijos entre los FBs gemelos**
   (L5-M3, L2-B3) **[RESUELTO]**: fuera los prefijos `[disp sync]`,
   `[ent sync]` y `[proc sync]` de los tres FBs. `Job.log` tipada con
   `Literal["info", "success", "warning", "error"]`; `cancelar()` usa
   `nivel="warning"`.
8. **Resolver la desviación entre gemelos** (L5-M2, L5-M4) **[RESUELTO]**:
   `entidades/sincronizar.py:172` → `logger.warning`. El texto canónico del
   aviso de XML ausente/corrupto vive ahora en
   `sincronizacion_comun.aviso_xml_ausente` / `aviso_xml_corrupto`, y lo
   usan dispositivos y entidades.
9. **Separar el `detail` del paso del texto de aviso** (L3-M2)
   **[RESUELTO]**: `preparar.py` deja el `detail` solo con los contadores;
   los avisos salen solo por `logger.warning`.
10. **Nivel de arranque y mensaje de operario** (L1-B10, L2-B2)
    **[RESUELTO]**: "Config incompatible" pasa a `warning`; la rama `ZCError`
    de `servicio._ejecutar` usa `str(exc)`, así el mensaje ya no antepone el
    nombre de la clase.
11. **Borrar código muerto** (L3-B1, L4-B1, L4-B2, L5-B4) **[RESUELTO]**:
    loggers declarados sin usar en `listar_plcs.py`, `tia_ops/exportar.py` y
    `sincronizacion_comun.py`; `"asyncio"` fuera de `LOGGERS_RUIDOSOS`; el
    `logger.info` de éxito duplicado fuera de `procesos/crear.py`.
12. **Higiene de texto** (L1-B7, L2-B4, L3-B5) **[RESUELTO]**: "cleanly" →
    "de forma ordenada", los dos espacios de los logs de paso fuera, "No se
    pudieron importar". L1-B6 (el mensaje multilínea de la bandeja) queda
    pendiente: es cosmético y no bloquea.

Fuera de P2, pendiente: los prefijos de los módulos de dominio
(`entidades/sincronizacion.py`, `dispositivos/sincronizacion.py`,
`procesos/sincronizacion.py`) se conservan; y `procesos/generar_prevision.py`
sigue acumulando sus avisos en el payload `warnings` (lo consume el frontend
de procesos, a diferencia de dispositivos).

#### P3 — Frontend: señal y contexto — [RESUELTO]

Aplicado en `feature/ui-shadcn-puro`. Verificación: `npm test` 315 pasados
(26 ficheros, los 3 guards incluidos), `npm run build` correcto.

13. **Marcar la pérdida de logs tras reconexión** (L6-M1) **[RESUELTO]**:
    `arrancarEventos` pasa `onEstado`; al estado `"reconectando"` registra
    una línea de aviso en la consola. Un flag local evita repetirla hasta
    que el stream vuelve a conectar. Sin buffer ni replay.
14. **Señalizar el nivel con texto además de color** (L6-M2)
    **[RESUELTO]**: etiqueta `INFO`/`OK`/`AVISO`/`ERROR` junto a la hora,
    `aria-live="polite"` en el contenedor de mensajes y `:aria-expanded` en
    el botón de detalle. Tokens semánticos nuevos `--success` y `--warning`
    que varían por modo: **5.68:1** y **5.61:1** en claro, **8.06:1** y
    **8.35:1** en oscuro (medido; los `green-500`/`amber-500` anteriores se
    quedaban en 2.3:1 y 2.1:1 en modo claro).
15. **Podar `desplegados` y ajustar la cota** (L6-B2, L6-B1)
    **[RESUELTO]**: un `watch` poda del `Set` los ids que el store ya
    expulsó; `MAXIMO_MENSAJES` baja de 500 a 250 con un `shortcut:` que
    nombra el techo. Sin virtualización.
16. **Consola visible en la pantalla de bienvenida** (L6-B3)
    **[RESUELTO]**: `ConsolaLogs` se monta también en la rama de
    bienvenida. No se movió a ancho completo (fuera del `v-else`) porque el
    `Sidebar` es `fixed inset-y-0 z-10 h-svh` y la habría tapado: hay una
    instancia por rama, nunca dos a la vez.
17. **El demo ejercita el nivel `success`** (L6-B4) **[RESUELTO]**: un
    evento de log `success` en el `ESCENARIO` del demo.

Tests nuevos de P2: `test_un_nivel_fuera_del_vocabulario_cae_a_info`,
`test_el_mensaje_de_un_fallo_esperado_no_lleva_el_nombre_de_la_clave`,
`test_la_config_incompatible_se_registra_como_warning`,
`test_preparar_en_v18_el_aviso_del_comentario_va_al_log`,
`test_cada_aviso_se_publica_una_sola_vez_en_el_bus` (procesos),
`test_los_avisos_de_xml_no_se_repiten_en_el_payload`.

Tests nuevos de P3: etiqueta de nivel, `aria-expanded` false→true,
`aria-live="polite"`, poda del `Set` de desplegados, aviso de corte del
stream (y que no se repite), consola en bienvenida, `logs.spec.js` (tope,
expulsión, `limpiar`) y `demo.spec.js` (`success` en el escenario).

### Nota de alcance

- No se ha verificado en vivo contra TIA Portal (esta máquina no tiene SDK de
  Siemens). El análisis es estático: lectura del código y de los logs
  existentes.
- El smoke en vivo contra un proyecto de PRUEBA de TIA lo corre el
  operario: el refactor toca el núcleo y los FB del área.
- No se han auditado, por quedar fuera de los 6 lotes: `funciones/_pasos.py`
  (helper compartido de las previsiones),
  `funciones/procesos/generar_prevision.py` (parcialmente citado) y
  `areas/alimentacion/excel/parser.py` (solo citado).

---

## Lote 1 — Logging de fichero y arranque

Ficheros: `nucleo/app/logs.py`, `main.py`, `servidor.py`, `bandeja.py`.

### Media

#### L1-M1 — El banner de arranque inunda la consola del operario **[RESUELTO]** **[RESUELTO]**
`backend/zc_suite/nucleo/app/main.py:91-108`

- **Qué es:** `log_de_arranque()` escribe 8-10 líneas informative (versión,
  Python, rutas, config, áreas) a nivel `logger.info`.
- **Problema:** `crear_app()` (`:136`) engancha el puente antes de
  `log_de_arranque()` (`:164`), así que el banner completo se publica en la
  consola SSE del operario en cada arranque. La consola es para el operario,
  no para rutas del sistema.
- **Propuesta:** bajar esas líneas a `logger.debug`. El fichero conserva DEBUG
  (el handler de fichero está en DEBUG); la consola deja de ensuciarse.
- **Si se ignora:** cada arranque llena la consola de ruido técnico antes de
  que el operario vea nada útil.

#### L1-M2 — "Area registrada" se emite dos veces por arranque
`backend/zc_suite/nucleo/app/main.py:107` y `backend/zc_suite/nucleo/app/main.py:211`

- **Qué es:** el bucle del banner (`:106-107`) y `_montar_areas` (`:211`) loguean
  la misma línea.
- **Problema:** duplicado en fichero y consola, sin información nueva.
- **Propuesta:** borrar `:106-107` (quedarse con `:211`, que está junto al
  `register_blueprint` real).
- **Si se ignora:** ruido duplicado en `zc.log` y consola.

#### L1-M3 — `logger.exception` captura un error esperado con traceback completo **[RESUELTO]**
`backend/zc_suite/nucleo/app/main.py:301-304`

- **Qué es:** el `except Exception` broad usa `logger.exception`, que adjunta
  traceback.
- **Problema:** `ConfigError` (`ZCError`, `backend/zc_suite/nucleo/app/config.py:61`)
  es un fallo esperado de configuración, pero entra por el `except` broad y sale
  a `zc.log` **y** a la consola del operario como `detalle` con traceback.
  Viola el contrato "fallo esperado: una línea clara, sin traza".
- **Propuesta:** añadir `except ConfigError as exc: logger.warning("%s", exc)`
  antes del `except Exception` broad.
- **Si se ignora:** el operario ve una traza Python por un problema de
  configuración que se corrige desde la UI.

#### L1-M4 — En modo desarrollo el logging no está configurado: los INFO se pierden **[RESUELTO]**
`backend/zc_suite/nucleo/app/main.py:419-421` + `iniciar.py:62`

- **Qué es:** `configurar_logging()` solo se llama en `main()`;
  `arrancar()` (la entrada de dev que usa `iniciar.py`) asume que ya está.
- **Problema:** en dev el root logger no tiene handlers, así que todo INFO de
  estos 4 módulos (banner, "Servidor web escuchando", menú de bandeja, "Hilo
  de TIA parado") se descarta silenciosamente (`lastResort` solo maneja
  WARNING+). Los hooks de excepción tampoco se instalan.
- **Propuesta:** llamar `logs.configurar_logging()` y
  `logs.instalar_hooks_de_excepcion()` al principio de `arrancar()`. Ambas
  funciones ya son idempotentes (`logs.py:153-155`).
- **Si se ignora:** en desarrollo desaparecen justamente los mensajes que
  sirven para depurar el arranque.

### Baja

#### L1-B1 — Avisos de degradación del logging emitidos antes de existir destino
`backend/zc_suite/nucleo/app/logs.py:110-118`, `backend/zc_suite/nucleo/app/logs.py:183`

- **Qué es:** los warnings de "no se pudo crear la carpeta de reserva" y "no se
  pudo abrir el fichero de log" se emiten antes de que exista el handler de
  fichero y antes de que el puente SSE se enganche.
- **Problema:** en `.exe` (sin consola) esos avisos no llegan a ningún sitio:
  el operario no tiene forma de saber que el logging se degradó.
- **Propuesta:** no resoluble desde estos ficheros sin añadir capas. Aceptable
  como pérdida; queda documentado.

#### L1-B2 — `ruta_log()` recalcula (y reintenta `mkdir`) en cada llamada
`backend/zc_suite/nucleo/app/logs.py:133-135`, `backend/zc_suite/nucleo/app/logs.py:155`, `backend/zc_suite/nucleo/app/main.py:100`

- **Qué es:** cada llamada a `ruta_log()` vuelve a resolver `carpeta_de_logs()`,
  que reintenta el `mkdir`.
- **Problema:** trabajo repetido y avisos repetidos; el banner consume una
  cuarta resolución.
- **Propuesta:** cachear la ruta resuelta en una global de módulo que fije
  `configurar_logging`.

#### L1-B3 — `"asyncio"` en `LOGGERS_RUIDOSOS` es código muerto **[RESUELTO]**
`backend/zc_suite/nucleo/app/logs.py:60`

- **Qué es:** el proyecto no usa asyncio (regla explícita del repo).
- **Problema:** entrada muerta que sugiere una dependencia que no existe.
- **Propuesta:** borrar la entrada.

#### L1-B4 — `ZC_STDOUT_LEVEL` inválido cae silenciosamente a DEBUG
`backend/zc_suite/nucleo/app/logs.py:160-161`

- **Qué es:** un nombre de nivel desconocido o un valor numérico no válido
  resuelve por `getattr` al default DEBUG.
- **Problema:** el operario cree que.stdout está en WARNING y en realidad
  escoge DEBUG, sin ninguna pista.
- **Propuesta:** avisar una vez si el nombre no es un nivel conocido.

#### L1-B5 — El hook de hilo no encadena el `threading.excepthook` anterior
`backend/zc_suite/nucleo/app/logs.py:223-229` (comparar con `:218-219`)

- **Qué es:** `sys.excepthook` sí guarda y llama al hook previo; el de hilo no.
- **Problema:** en dev se suprime el informe por stderr de una excepción en
  hilo.
- **Propuesta:** guardar y llamar al `threading.excepthook` original.

#### L1-B6 — Mensaje multilínea rompe el formato de un registro por línea
`backend/zc_suite/nucleo/app/bandeja.py:98`

- **Qué es:** `logger.info("Menu -> Estado:\n%s", texto)`.
- **Problema:** rompe el formato "una línea por registro" de `zc.log` y se
  renderiza multilínea en la consola SPA. El globo (`:100`) ya muestra el texto.
- **Propuesta:** quitarlo del log o dejarlo en una línea.

#### L1-B7 — Anglicismo en mensaje de usuario **[RESUELTO]**
`backend/zc_suite/nucleo/app/bandeja.py:114`

- **Qué es:** `"No se pudo parar todo cleanly; se continua con stop: %s"`.
- **Problema:** el repo exige español en identificadores y mensajes.
- **Propuesta:** reescribir la frase. Mismo categoría: docstring en
  `logs.py:209` que mezcla "disappears" en el texto español.

#### L1-B8 — Doble línea "servidor escuchando" en modo bandeja **[RESUELTO]**
`backend/zc_suite/nucleo/app/main.py:361` vs `backend/zc_suite/nucleo/app/servidor.py:130`

- **Qué es:** dos mensajes de escucha con los mismos datos (`url` vs
  `host:port`).
- **Problema:** duplicado en fichero y consola.
- **Propuesta:** borrar `main.py:361` (quedarse con `servidor.py:130`, que está
  junto al bind real).

#### L1-B9 — El warning de desconexión no dice que el hilo se para igualmente
`backend/zc_suite/nucleo/app/bandeja.py:207`, `backend/zc_suite/nucleo/app/bandeja.py:213`, `backend/zc_suite/nucleo/app/bandeja.py:235-238`

- **Qué es:** `_encolar_desconexion` devuelve `False` y el llamante lo ignora;
  si no se pudo encolar, `servicio.parar()` para el hilo de TIA igualmente,
  que es justo lo que el docstring (`:220-223`) dice querer evitar.
- **Problema:** el warning (`:236`) no dice que el proceso va a parar el hilo
  con un trabajo en curso.
- **Propuesta:** ampliar el mensaje del warning para que nombre esa
  consecuencia.

#### L1-B10 — "Config incompatible" se reporta como error en cada arranque **[RESUELTO]**
`backend/zc_suite/nucleo/app/main.py:154-156`

- **Qué es:** se emite a nivel `error`.
- **Problema:** es un estado esperado (config formateado antiguo), no un fallo;
  el `motivo` ya se muestra en el banner de la UI (`:153`).
- **Propuesta:** nivel `warning`.

---

## Lote 2 — Bus de eventos SSE, jobs y servicio TIA

Ficheros: `nucleo/tia/eventos.py`, `nucleo/tia/job.py`, `nucleo/tia/servicio.py`,
`nucleo/web/app.py`.

### Alta

#### L2-A1 — `job.log` publica solo a SSE y los FB duplican cada aviso **[RESUELTO]**
`backend/zc_suite/nucleo/tia/job.py:291-299`

- **Qué es:** `Job.log` va directo a `tia.publish("log", ...)`, saltándose
  `logging` por completo.
- **Problema:** dos consecuencias. (1) Los FB del área emiten el mismo aviso
  por las dos vías — `logger.warning(aviso)` + `job.log(aviso)` — y como el
  logger del área propaga al handler enganchado en `zc_suite`
  (`web/app.py:303-307`), el bus publica **dos veces**: cada aviso sale
  duplicado en la consola del operario. Pares confirmados en
  `areas/alimentacion/funciones/entidades/generar_prevision.py:134/136`,
  `:142/144`, `:162/164`, `:184/186`;
  `areas/alimentacion/funciones/entidades/sincronizar.py:316/317`, `:326/327`;
  `areas/alimentacion/funciones/procesos/sincronizar.py:478/479`, `:482/483`;
  `areas/alimentacion/funciones/dispositivos/generar_prevision.py:111/112`,
  `:146/147`;
  `areas/alimentacion/funciones/_recalcular.py:54/55`. (2) Las líneas de
  `job.log` **nunca llegan a `zc.log`**: el diagnóstico del trabajo es
  invisible en el fichero.
- **Propuesta:** en `Job.log`, sustituir `tia.publish` por
  `logger.log(nivel_mapeado, mensaje)` (info→INFO, warning→WARNING,
  error→ERROR, success→NIVEL_OK) y **borrar** las llamadas `logger.*`
  emparejadas de los FB. Un canal, una línea, dos destinos.
- **Si se ignora:** la consola del operario ve cada aviso dos veces y el
  fichero de soporte no tiene rastro de los avisos que sí vio el operario.

### Media

#### L2-M1 — Un job fallido se registra tres veces y el traceback dos **[RESUELTO]**
`backend/zc_suite/nucleo/tia/job.py:212-217`, `backend/zc_suite/nucleo/tia/servicio.py:556`, `backend/zc_suite/nucleo/tia/servicio.py:561`, `backend/zc_suite/nucleo/tia/job.py:257-265`

- **Qué es:** la ruta de fallo pasa por tres puntos que escriben la misma
  información: `job.paso` ("Paso 'X' fallo: ..."), `servicio._ejecutar`
  ("Trabajo <id> fallo: ...") y `Job.finalizar` ("Trabajo '<título>' fallo:
  ...").
- **Problema:** tres líneas casi idénticas en fichero y consola. El traceback
  sale dos veces: `servicio.py:561` (`logger.exception` → `detalle` del
  evento SSE vía `events.py:368-369`) y `job.py:264-265` (traza como línea
  `logger.error` suelta). La cancelación también se duplica:
  `servicio.py:549` (info) + `job.py:249-255` (warning).
- **Propuesta:** borrar el parámetro `traza` y su log en `finalizar`
  (`job.py:227`, `job.py:264-265`) y dejar el log de fallo en un solo sitio:
  `_ejecutar` (que ya trae `job.id`) o `finalizar`, no ambos.
- **Si se ignora:** cada fallo ocupa tres líneas en la consola y el traceback
  aparece dos veces, lo que entierra el mensaje útil.

### Baja

#### L2-B1 — Los logs emitidos sin cliente SSE conectado se pierden del canal
`backend/zc_suite/nucleo/tia/eventos.py:250-255`, `backend/zc_suite/nucleo/web/app.py:150`

- **Qué es:** la hidratación al suscribirse cubre solo el último
  `progress`/`tia`/`job`; no hay buffer de logs. `app.py:150` no usa campo
  `id:` ni maneja `Last-Event-ID`.
- **Problema:** los logs emitidos con la SPA cerrada, recargada o
  reconectada se pierden del canal SSE (quedan solo en `zc.log`, que hoy
  tampoco los tiene: ver L2-A1).
- **Propuesta:** aceptable para app local de un operario. Si se quiere cubrir:
  `deque` acotado de los últimos N logs en el bus, reenviado en `suscribir()`.

#### L2-B2 — El mensaje de operario incluye el nombre de la clase de excepción **[RESUELTO]**
`backend/zc_suite/nucleo/tia/servicio.py:554`

- **Qué es:** en la rama `ZCError`, `error = texto_error(exc)`, que antepone
  `type(exc).__name__` (`nucleo/tia/errores.py:51-62`).
- **Problema:** el operario ve "SinPortalError: No hay conexión...", pero el
  mensaje de `ZCError` ya es texto de operario; el prefijo de clase es ruido
  técnico.
- **Propuesta:** usar `str(exc)` en la rama `ZCError`; `texto_error` solo para
  lo inesperado.

#### L2-B3 — Vocabulario de nivel inconsistente: `"aviso"` frente a `"warning"` **[RESUELTO]**
`backend/zc_suite/areas/alimentacion/funciones/excel/cargar.py:87`

- **Qué es:** `job.log(aviso, nivel="aviso")` frente a ~20 llamadas con
  `nivel="warning"`.
- **Problema:** `normalizar_nivel` (`eventos.py:60`) acepta ambos, pero el
  vocabulario cerrado debería usar un único token. Además `Job.log`
  (`job.py:291`) acepta cualquier string: uno desconocido cae a `info` en
  silencio (`eventos.py:57-64`), y no admite `extra`/`detalle`, así que sus
  líneas nunca llevan detalle del bus.
- **Propuesta:** unificar el token y validar el nivel en `Job.log` (o tiparlo
  como `Literal["info","success","warning","error"]`).

#### L2-B4 — Prefijo con doble espacio en los logs de paso **[RESUELTO]**
`backend/zc_suite/nucleo/tia/job.py:214`, `backend/zc_suite/nucleo/tia/job.py:221`

- **Qué es:** `"  Paso '%s' fallo: %s"` y `"  Paso '%s': %s"` empiezan con dos
  espacios.
- **Problema:** ningún otro mensaje del núcleo los lleva; se ven como
  sangría en la consola.
- **Propuesta:** borrar los dos espacios.

#### L2-B5 — El docstring de `_detalle` no cuadra con el código
`backend/zc_suite/nucleo/tia/eventos.py:361-366`

- **Qué es:** el docstring dice que el detalle "puede ser la lista de errores de
  TIA", pero el código solo acepta `str` no vacío; una lista se descartaría
  en silencio.
- **Propuesta:** alinear el docstring con lo que el código acepta.

#### L2-B6 — Dos dueños del registro de nivel 26
`backend/zc_suite/nucleo/tia/eventos.py:44` y `backend/zc_suite/nucleo/app/main.py`

- **Qué es:** `logging.addLevelName(26, "OK")` se registra en `eventos.py` y
  también en `main.py` (Lote 1).
- **Problema:** idempotente pero duplicado: dos sitios pueden divergir.
- **Propuesta:** dejarlo solo en `eventos.py`, que define `NIVEL_OK`.

### Verificado sin problema (Lote 2)

- **Recursión de logs:** no hay. Guarda de nombre de logger propio
  (`eventos.py:338-339`) + guarda de reentrada por hilo (`:336-337`, `:349-355`).
- **Thread-safety:** correcta. El lock del handler serializa `emit`;
  `_encolar` no bloquea (deque + notify); orden de locks bus→cond consistente;
  `Suscripcion.cerrar` (`eventos.py:117-122`) suelta el cond antes de `retirar`.
- **Backpressure:** acotado, `max_eventos=100` por suscriptor
  (`eventos.py:177`); el descarte solo afecta a `log`→`progress`, nunca a
  `job`/`tia` (`:155-166`); los `progress` se fusionan (`:143-153`).
- **DEBUG no llega a SSE:** el handler está en nivel INFO
  (`eventos.py:329-330`).
- **Endpoint SSE:** la suscripción se abre antes de iterar (`app.py:128-139`),
  sin ventana de pérdida entre petición y primer yield; keep-alive en timeout;
  limpiar en `finally` (`:153-154`).
- **Contexto de excepción:** las líneas de fallo llevan `job.id`
  (`servicio.py:549/556/561/570`) y label de paso (`job.py:214`).
- **Fallo esperado vs inesperado:** `ZCError` → una línea sin traceback
  (`servicio.py:551-556`); inesperado → traceback real en `zc.log`
  (`servicio.py:561`).

---

## Lote 3 — Emisión de logs en núcleo y `tia_ops`

Ficheros: `nucleo/funciones/plc/{escanear,listar_plcs}.py`,
`nucleo/funciones/bloques/{preparar,aplicar}.py`,
`tia_ops/{importar,exportar,compilar}.py`.

### Media

#### L3-M1 — `tia_ops` emite a INFO: la ruta del disco llega a la consola del operario **[RESUELTO]**
`backend/zc_suite/tia_ops/importar.py:81`

- **Qué es:** `logger.info("Importados %d bloques desde '%s'.", bloques, carpeta)`.
- **Problema:** el puente SSE publica desde INFO, así que este mensaje llega a
  la consola del operario con la **ruta completa del disco**. `tia_ops` no
  debe emitir logs de usuario. Además duplica lo que ya reporta el llamador
  (`nucleo/funciones/bloques/aplicar.py:254` pone
  `paso["detail"] = "N bloques importados"`), y es asimétrico:
  `importar_tablas`, en la misma capa, no loguea nada.
- **Propuesta:** borrar la línea, o bajarla a `logger.debug` (queda en
  `zc.log`, fuera de la consola).
- **Si se ignora:** cada importación muestra al operario una ruta del disco
  que no le sirve, y repite un dato que ya tiene en el timeline del paso.

#### L3-M2 — El mismo aviso se escribe en el `detail` del paso y en el log **[RESUELTO]**
`backend/zc_suite/nucleo/funciones/bloques/preparar.py:64-65` y `backend/zc_suite/nucleo/funciones/bloques/preparar.py:82-83`

- **Qué es:** el `aviso` va a `paso["detail"]` y a `logger.warning`.
- **Problema:** el operario lee la misma frase dos veces: en el timeline del
  paso y en la consola (el bridge publica warning). Variante de la
  duplicación del L2-A1, pero por `detail` en vez de `job.log`.
- **Propuesta:** dejar un solo canal. Recomiendo conservar
  `logger.warning` (queda en `zc.log`) y reducir el `detail` a los contadores,
  sin el aviso.

### Baja

#### L3-B1 — Logger declarado y nunca usado (código muerto) **[RESUELTO]**
`backend/zc_suite/nucleo/funciones/plc/listar_plcs.py:8`, `backend/zc_suite/nucleo/funciones/plc/listar_plcs.py:15`, `backend/zc_suite/tia_ops/exportar.py:26`, `backend/zc_suite/tia_ops/exportar.py:38`

- **Qué es:** `import logging` + `logger = logging.getLogger(__name__)` sin
  ningún uso.
- **Propuesta:** borrar ambos.

#### L3-B2 — Excepciones tragadas sin dejar detalle en el log
`backend/zc_suite/tia_ops/compilar.py:81-84` y `backend/zc_suite/tia_ops/compilar.py:91-93`

- **Qué es:** `except Exception:` sin binding; la excepción se traga y el
  debug de `:83` no dice el motivo. `:91-93` no loguea nada.
- **Problema:** en `zc.log` no queda rastro de por qué falló la lectura del
  resultado de compilar.
- **Propuesta:** `except Exception as exc:` e incluir `{exc}` en el debug de
  `:83`; añadir un debug equivalente en `:91-93`.

#### L3-B3 — Contrato de errores inconsistente dentro de `compilar.py`
`backend/zc_suite/tia_ops/compilar.py:137-142` vs `backend/zc_suite/tia_ops/compilar.py:218-228`

- **Qué es:** `compilar_plc` aborta cuando `leido["legible"]` es `False`
  (`:137-142`, "sin lectura no se puede afirmar que está limpia"), pero
  `compilar_bloques` no comprueba `legible`.
- **Problema:** con resultado ilegible y bloque consistente después,
  `compilar_bloques` reporta OK sin poder confirmarlo.
- **Propuesta:** comprobar `leido["legible"]` en `compilar_bloques` (o
  documentar la divergencia en el docstring si es deliberada).

#### L3-B4 — El wrap del fallo de import no incluye el tipo de excepción
`backend/zc_suite/nucleo/funciones/bloques/aplicar.py:249-253`

- **Qué es:** el mensaje no incluye `type(exc).__name__`, al contrario que
  el patrón del propio repo (`tia_ops/importar.py:76`).
- **Problema:** como `OperacionError` se registra en una línea sin traceback
  (`servicio.py:550-556`), un fallo inesperado queda ambiguo.
- **Propuesta:** añadir el tipo de excepción al mensaje, una palabra.

#### L3-B5 — Concordancia verbal en los mensajes de error **[RESUELTO]**
`backend/zc_suite/tia_ops/importar.py:75` y `backend/zc_suite/tia_ops/importar.py:126`

- **Qué es:** "No se pudo importar los bloques" / "las tablas" en lugar de
  "No se pudieron importar".
- **Propuesta:** concordancia verbal.

### Verificado sin hallazgo (Lote 3)

- Los `logger.debug` de `nucleo/funciones/plc/escanear.py:41-66` y
  `nucleo/funciones/bloques/aplicar.py:275-277` solo llegan a `zc.log` (el
  handler de fichero está en DEBUG); nunca a la consola web (el bridge
  publica desde INFO). No ensucian al operario.
- Ninguno de los 7 ficheros llama a `job.log`: no hay pares
  `logger`+`job.log` duplicados ni mensajes SSE huérfanos de `zc.log` en este
  lote.
- Ningún nivel fuera del vocabulario cerrado ("aviso"/"ok" ausentes).
- Los `except Exception` de `tia_ops/compilar.py:207-209` y `:225-227` son
  fallbacks defensivos documentados (asumen el peor caso), no un hallazgo.

---

## Lote 4 — Emisión de logs en área `alimentacion`

Ficheros: `areas/alimentacion/sincronizacion_comun.py`,
`areas/alimentacion/funciones/_transaccion.py`,
`areas/alimentacion/funciones/_recalcular.py`,
`areas/alimentacion/funciones/excel/cargar.py`.

### Media

#### L4-M1 — Los avisos del Excel no llegan a `zc.log` **[RESUELTO]**
`backend/zc_suite/areas/alimentacion/funciones/excel/cargar.py:87`

- **Qué es:** `job.log(aviso, nivel="aviso")` es el único canal del aviso.
- **Problema:** el operario lo ve (SSE directo), pero no queda en `zc.log`
  (`job.log` no pasa por `logging`). Los avisos del Excel (hojas que faltan,
  etc.) son operativamente relevantes y desaparecen del log persistente.
- **Propuesta:** sustituir por `logger.warning(aviso)`: el bridge publica desde
  INFO, así que una sola emisión llega a los dos canales. Sustituye, no
  añade. De paso el `logger` de `:32` deja de estar muerto.
- **Si se ignora:** el soporte no puede reconstruir qué avisa el Excel.

#### L4-M2 — `_recalcular` degrada un bug inesperado a aviso y pierde la traza **[RESUELTO]**
`backend/zc_suite/areas/alimentacion/funciones/_recalcular.py:47-55`

- **Qué es:** `except Exception` captura cualquier fallo de
  `generar_prevision` (incluidos bugs) y lo baja a `logger.warning(aviso)` +
  `job.log(aviso, nivel="warning")`.
- **Problema:** el aviso lleva `str(exc)` pero no `exc_info`, así que el
  traceback se pierde en **los dos** canales. La doctrina exige traza para lo
  inesperado; aquí un bug real queda como un simple aviso de una línea.
- **Propuesta:** `logger.warning(aviso, exc_info=True)`. Comprobar que el
  bridge no reenvía la traza como `detalle` a la consola del operario; si lo
  hace, estrechar el `except` a `(ZCError, TIAError)`.
- **Si se ignora:** un bug de la previsión que solo se manifiesta en
  producción es indetectable.

#### L4-M3 — El fallo del compilador se registra sin traza **[RESUELTO]**
`backend/zc_suite/areas/alimentacion/sincronizacion_comun.py:229-233`

- **Qué es:** el `except Exception` del compilador registra `logger.error`
  sin `exc_info`.
- **Problema:** un bug inesperado del compilador pierde el traceback. Las
  ramas de `:237` y `:244` sí llevan `extra={"detalle": ...}` y están bien.
- **Propuesta:** añadir `exc_info=True` en el `logger.error` de `:231`.

### Baja

#### L4-B1 — Logger de módulo muerto en `sincronizacion_comun.py` **[RESUELTO]**
`backend/zc_suite/areas/alimentacion/sincronizacion_comun.py:41`

- **Qué es:** `logger = logging.getLogger(__name__)` sin uso; las funciones
  reciben el `logger` por parámetro (`:144`, `:201`).
- **Propuesta:** borrar la línea; conservar `import logging` (la anotación
  `logging.Logger` de `:144`/`:201` lo necesita).

#### L4-B2 — Logger declarado y nunca usado en `cargar.py`
`backend/zc_suite/areas/alimentacion/funciones/excel/cargar.py:32`

- **Qué es:** `logger` definido, sin ninguna llamada `logger.*` en el
  fichero.
- **Propuesta:** queda resuelto si se aplica L4-M1; si no, borrar.

#### L4-B3 — Token `"aviso"` fuera del vocabulario cerrado
`backend/zc_suite/areas/alimentacion/funciones/excel/cargar.py:87`

- **Qué es:** `nivel="aviso"` frente a `nivel="warning"` en el resto de FBs.
- **Problema:** funcionalmente correcto (`normalizar_nivel` mapea
  `aviso`→`warning`, `eventos.py:60`), pero divergente. El propio núcleo usa
  `"aviso"` en `job.py:135`, así que la divergencia no es solo del área.
- **Propuesta:** unificar el token en `warning` (o tipar `Job.log` con
  `Literal`, ver L2-B3).

### Verificado sin hallazgo (Lote 4)

- **`sincronizacion_comun.py` centraliza bien la parte que le toca:** los
  avisos de compilación pasan por `datos_compilacion` /
  `compilar_con_aviso`, consumidos por los 4 FBs
  (`dispositivos/sincronizar.py:405`, `entidades/sincronizar.py:495`,
  `procesos/sincronizar.py:621`, `procesos/crear.py:550`). No duplica
  internamente: cada rama emite una vez (`:231`/`:237`/`:244`) y
  `compilar_con_aviso` delega sin reemitir. El contrato (registra con el
  logger del FB, que le llega por parámetro, y devuelve `ok`/`error`/`detalle`)
  está documentado y es coherente: el FB pone `detalle` en
  `paso["detail"]` sin republicar, así que no hay doble SSE.
- **`_transaccion.py` está limpio:** sin `logger` ni `job.log`; distingue
  "no se pudo abrir" (`:49-60`) de "rollback" (`:69-73`); `CanceladoError`
  sale tal cual (`:64-68`); relanza como `OperacionError` con el resumen de
  la transacción; no traga nada ni duplica el `detail` del paso.
- No hay niveles fuera del vocabulario cerrado en estos 4 ficheros aparte de
  `"aviso"`.

---

## Lote 5 — Emisión de logs en FBs de dispositivos, entidades y procesos

Ficheros: `areas/alimentacion/funciones/dispositivos/{generar_prevision,sincronizar}.py`,
`areas/alimentacion/funciones/entidades/{generar_prevision,sincronizar}.py`,
`areas/alimentacion/funciones/procesos/{crear,sincronizar}.py`.

Inventario: 21 `logger.*` (20 warning + 1 info) y 17 `job.log` (todos
`nivel="warning"`).

### Media

#### L5-M1 — Cinco pares duplicados más, no detectados en lotes anteriores **[RESUELTO]**
`backend/zc_suite/areas/alimentacion/funciones/dispositivos/generar_prevision.py:171-172`, `backend/zc_suite/areas/alimentacion/funciones/dispositivos/generar_prevision.py:178-179`, `backend/zc_suite/areas/alimentacion/funciones/dispositivos/sincronizar.py:512-513`, `backend/zc_suite/areas/alimentacion/funciones/dispositivos/sincronizar.py:520-521`, `backend/zc_suite/areas/alimentacion/funciones/procesos/crear.py:589-594`

- **Qué es:** el mismo aviso va por `logger.warning(aviso)` y por
  `job.log(aviso, nivel="warning")`.
- **Problema:** con los 10 pares ya confirmados, son **15 pares duplicados** en
  el área. Cada aviso sale dos veces en la consola del operario. En
  `procesos/crear.py:594-598` el `job.log` además repite el texto con
  f-string cuando el `logger` de `:589` ya lo hace con `%s`.
- **Propuesta:** borrar el `job.log` de los 15 pares; el `logger.warning`
  basta (el bridge cubre SSE).

#### L5-M2 — Desviación entre gemelos: un FB loguea por un canal que no persiste **[RESUELTO]**
`backend/zc_suite/areas/alimentacion/funciones/entidades/sincronizar.py:171-172`

- **Qué es:** los avisos de edición de ficheros offline se emiten solo con
  `job.log(aviso, nivel="warning")`.
- **Problema:** es el **único** `job.log` huérfano de `zc.log` del área: el
  operario lo ve, el fichero de soporte no. Los gemelos no emiten avisos ahí
  (`dispositivos/sincronizar.py:185-186`, `procesos/sincronizar.py:221-225`),
  y su caso equivalente ("bloque no encontrado en la exportación") va por
  `logger` solo (`dispositivos/sincronizar.py:665`,
  `procesos/sincronizar.py:854`), que sí llega a los dos canales.
- **Propuesta:** `entidades/sincronizar.py:172` → `logger.warning(aviso)`.
- **Si se ignora:** los avisos de edición de constantes de entidades son los
  únicos del área que no dejan rastro en el fichero de soporte.

#### L5-M3 — Prefijos y formato inconsistentes entre los tres gemelos **[RESUELTO]**
`backend/zc_suite/areas/alimentacion/funciones/dispositivos/sincronizar.py:665-666`, `backend/zc_suite/areas/alimentacion/funciones/entidades/sincronizar.py:596-597`, `backend/zc_suite/areas/alimentacion/funciones/procesos/sincronizar.py:854-855`

- **Qué es:** tres avisos con prefijos de dominio (`[disp sync]`, `[ent sync]`,
  `[proc sync]`) y el resto de warnings del lote sin prefijo; los tres
  prefijos usan `%s`, los demás f-string.
- **Problema:** el operario no puede filtrar por dominio en la consola, y el
  estilo diverge dentro del mismo conjunto de FBs gemelos.
- **Propuesta:** fijar una convención única y aplicarla. **Borrar los
  prefijos** es la opción más corta: el mensaje ya dice el dominio.

#### L5-M4 — El mismo aviso tiene tres tratamientos distintos **[RESUELTO]**
`backend/zc_suite/areas/alimentacion/funciones/dispositivos/sincronizar.py:506-521` vs `backend/zc_suite/areas/alimentacion/funciones/dispositivos/sincronizar.py:473-478` vs `backend/zc_suite/areas/alimentacion/funciones/entidades/sincronizar.py:310-327`

- **Qué es:** el aviso "tabla/bloque no está en la exportación" está inline
  en `dispositivos/sincronizar.py:506-521` (logger + job.log), tiene helpers
  `_aviso_xml_ausente`/`_aviso_xml_corrupto` en
  `entidades/sincronizar.py:310-327` (par idéntico), y en
  `dispositivos/sincronizar.py:473-478` el mismo caso va **solo** por logger.
- **Problema:** tres tratamientos del mismo aviso en FBs que deberían ser
  gemelos.
- **Propuesta:** usar un helper común (ya existe en entidades) en los tres;
  bajo la convención, solo `logger.warning`.

### Baja

#### L5-B1 — `except Exception` que degrada a aviso (documentado, sin tragar bugs)
`backend/zc_suite/areas/alimentacion/funciones/entidades/sincronizar.py:593-600`, `backend/zc_suite/areas/alimentacion/funciones/procesos/crear.py:588-599`

- **Qué es:** ambos capturan fallos y los degradan a aviso sin tumbar el
  trabajo.
- **Problema:** ninguno traga el error sin registrar, pero `procesos/crear.py`
  incurre en el par duplicado de L5-M1.
- **Propuesta:** mantener el comportamiento; aplicar el canal único.

#### L5-B2 — Desviación entre gemelos: un preview acumula avisos, el otro no **[RESUELTO]**
`backend/zc_suite/areas/alimentacion/funciones/entidades/generar_prevision.py:135`, `:143`, `:163`, `:185`, `:199` vs `backend/zc_suite/areas/alimentacion/funciones/dispositivos/generar_prevision.py:185`

- **Qué es:** `entidades/generar_prevision` acumula los avisos en `avisos` y
  los pasa a `componer_respuesta` (`:199`), de modo que el aviso llega
  también al payload de la SPA; `dispositivos/generar_prevision` no los
  acumula.
- **Problema:** mismo aviso, dos destinos según el dominio. La SPA muestra
  el aviso dos veces (payload + consola) en entidades.
- **Propuesta:** decidir uno. El aviso ya va por log: no hace falta
  duplicarlo en el payload.

#### L5-B3 — Fallback silencioso que corrompe un dato de la vista
`backend/zc_suite/areas/alimentacion/funciones/dispositivos/generar_prevision.py:270-273`

- **Qué es:** si `int(numero)` falla, `numero_int = 0` sin registrar nada.
- **Problema:** corrupción silenciosa de datos mostrados al operario: un
  número inválido se presenta como 0.
- **Propuesta:** registrar el motivo en `logger.debug`, o dejar un
  `shortcut:` que nombre el límite y la vía de mejora.

#### L5-B4 — `logger.info` de éxito que duplica el resultado del trabajo **[RESUELTO]**
`backend/zc_suite/areas/alimentacion/funciones/procesos/crear.py:226-231`

- **Qué es:** `"Proceso X creado en 'plc': N archivos"`.
- **Problema:** no es ruido técnico, pero duplica lo que el resultado del
  trabajo ya devuelve a la SPA, y llega a la consola del operario por el
  bridge.
- **Propuesta:** borrar la línea; el `job` ya reporta fin + resultado.

### Verificado sin hallazgo (Lote 5)

- **Contrato `paso["detail"]`: correcto.** Todos los pasos con `as paso`
  fijan `detail` y llevan contadores útiles ("N agregados, N eliminados…");
  ningún `detail` repite texto de logs; ningún `job.log` dentro de un paso
  duplica su `detail`.
- **Errores relanzados: correctos.** Los `OperacionError` llevan mensaje de
  una línea con contexto (nombre de tabla, `proc_uid`, `plc`, versión TIA):
  `procesos/crear.py:264-284`, `procesos/sincronizar.py:487-490`, `:522-530`.
- **Los `except Exception` que relanzan** en `dispositivos/sincronizar.py:203`,
  `entidades/sincronizar.py:194` y `procesos/sincronizar.py:233` convierten en
  `OperacionError` con `resumen_transacciones`: no degradan nada.
- Fuera del alcance de este lote, pendiente de revisar en otro:
  `funciones/_pasos.py` (helper compartido de las previsiones) y
  `funciones/procesos/generar_prevision.py`.

---

## Lote 6 — Consumo, store, demo y consola visual en frontend

Ficheros: `frontend/src/nucleo/eventos.js`,
`frontend/src/nucleo/stores/logs.js`, `frontend/src/nucleo/demo.js`,
`frontend/src/nucleo/componentes/ConsolaLogs.vue`, `frontend/src/App.vue`.

### Media

#### L6-M1 — Hueco de logs tras reconexión SSE, sin ninguna marca **[RESUELTO]**
`frontend/src/nucleo/eventos.js:131-148` + `frontend/src/nucleo/stores/logs.js:32-44`

- **Qué es:** `arrancarEventos` crea el cliente sin pasar `onEstado` (solo
  `crearFuente` y `onEvento`), así que `reconectando`/`conectado` no llega a
  ningún sitio. El backend no bufferiza logs.
- **Problema:** tras un corte, la consola muestra historia antigua seguida de
  nueva sin indicar que hubo pérdida. El operario no puede distinguir "no
  pasó nada" de "se perdieron logs". El salto de `hora` (`:39`, sintetizada en
  cliente al recibir) disfraza el hueco de tiempo ocioso.
- **Propuesta:** pasar `onEstado` y, en `reconectando`, emitir una sola línea
  `logs.aplicar({nivel:"warning", mensaje:"Stream de eventos perdido: los logs
  emitidos durante el corte no se recuperan."})`. Sin buffer ni capa de
  replay: no hacen falta para un operario único.

#### L6-M2 — El nivel se señala solo por color, con contraste insuficiente **[RESUELTO]**
`frontend/src/nucleo/componentes/ConsolaLogs.vue:48-53` + `frontend/src/nucleo/componentes/ConsolaLogs.vue:87-94`

- **Qué es:** `claseNivel` pinta con `text-green-500` / `text-amber-500` /
  `text-destructive`, sin etiqueta textual ni atributo `aria`.
- **Problema:** (1) WCAG 1.4.1: la información se transmite solo por color.
  (2) WCAG 1.4.3: en tema claro, `green-500` y `amber-500` sobre `bg-card`
  rondan 2.2-2.8:1, por debajo del mínimo AA de 4.5:1. (3) El contenedor no
  lleva `aria-live`, así que un lector de pantalla no anuncia las líneas
  nuevas; el botón de detalle tampoco lleva `aria-expanded`.
- **Propuesta:** token textual corto por nivel (`OK` / `AVISO` / `ERROR`)
  junto a la hora + `aria-live="polite"` en el `ScrollArea` interno; los
  colores quedan como refuerzo, no como única señal.

### Baja

#### L6-B1 — Render de hasta 500 filas sin virtualizar **[RESUELTO]**
`frontend/src/nucleo/componentes/ConsolaLogs.vue:88` + `frontend/src/nucleo/stores/logs.js:11`

- **Qué es:** el `v-for` sobre `logs.invertidos` pinta hasta 500 filas (cada
  una con su `Button` si trae detalle) en un `ScrollArea` no virtualizado, y
  el getter crea un array nuevo en cada log.
- **Problema:** degradación, no fuga: está acotado por
  `MAXIMO_MENSAJES=500`.
- **Propuesta:** bajar la cota (p. ej. 200) o dejar un `shortcut:` que nombre
  el límite ("sin virtualizar, 500 filas; subir solo con medición"). No
  meter virtualización ahora.

#### L6-B2 — `desplegados` no se poda al expulsar filas **[RESUELTO]**
`frontend/src/nucleo/componentes/ConsolaLogs.vue:19` + `frontend/src/nucleo/stores/logs.js:41-43`

- **Qué es:** `shift()` descarta la entrada más antigua, pero los ids abiertos
  permanecen en el `Set` (solo `limpiar()` lo resetea,
  `ConsolaLogs.vue:40`).
- **Problema:** fuga acotada: ids de detalles abiertos manualmente.
- **Propuesta:** podar en `shift`, una línea.

#### L6-B3 — La consola no se ve en la pantalla de bienvenida **[RESUELTO]**
`frontend/src/App.vue:97-99` (+ `:61`, `:65`)

- **Qué es:** `ConsolaLogs` solo se renderiza dentro del `v-else` de
  `areas.area`. El aviso de arranque de `eventos.js:161-165` ("El backend no
  responde…") se acumula en el store pero el operario en `Bienvenida` no lo ve
  hasta que elige área.
- **Propuesta:** montar la consola también fuera del `v-else`, o lanzar ese
  warning como toast en vez de solo a la consola.

#### L6-B4 — El demo nunca ejercita el nivel `success` **[RESUELTO]**
`frontend/src/nucleo/demo.js:13-145` (concretamente `:27-31`, `:76-80`, `:85-93`)

- **Qué es:** los tres logs del escenario son `info` / `warning` / `error`.
- **Problema:** el camino verde de `claseNivel` (`ConsolaLogs.vue:49`) no se
  ve nunca en el modo demo.
- **Propuesta:** añadir una línea `success` al `ESCENARIO`.

### Verificado sin hallazgo (Lote 6)

- **Forma del payload del demo:** coincide con la del backend
  (`{type, nivel, mensaje, detalle}`, con `detalle: null` cuando no hay; el
  store lo normaliza con `evento.detalle || null`, compatible con la ausencia
  de la clave).
- **Reparto de eventos:** sin duplicados (`log` → `logs.aplicar`,
  `eventos.js:144-145`); una sola suscripción global (`main.js:17`), sin fuga
  de listeners (`soltar()` anula los handlers antes de `close()`,
  `eventos.js:55-62`); no se reinicia al cambiar de área o PLC, y no hace
  falta.
- **Estructura de la entrada del store:** `{id, nivel, mensaje, detalle, hora}`
  (`logs.js:34-40`). No existe `origen` ni en el store ni en el backend; todos
  los campos almacenados se usan. `hora` es local del cliente, no dato del
  backend.
- **Autoscroll:** innecesario: el orden es más-reciente-arriba (`invertidos`,
  `logs.js:23`).
- **Sin acciones que falten:** el backend no soporta filtrado ni pausa más
  allá de los 4 niveles; la única acción es "Limpiar".
- **`App.vue`:** sin listener de logs propio; la consola cuelga del shell con
  alto fijo `h-36` (`App.vue:97-99`).
- `eventos.js:90-92`: el JSON malformado se descarta en silencio. Defendible
  en SSE; no requiere cambio.
