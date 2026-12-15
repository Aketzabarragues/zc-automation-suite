# Auditoria del backend (`backend/zc_suite/`)

Auditoria de solo lectura del codigo funcional del backend. Reglas de referencia:
`.operator-shared/operator.md` (arquitectura) y `.operator/operator.md` (reglas privadas).

Criterios: (1) concurrencia, hilo unico COM de TIA y estado compartido; (2) validacion
de entrada y manejo de errores; (3) arquitectura, separacion de capas y DRY.

Severidad: `Alta` (bug, perdida de datos, violacion de contrato), `Media` (riesgo
sin test, duplicacion, codigo muerto), `Baja` (mejora menor).

## Resumen ejecutivo

**118 hallazgos** en 73 ficheros funcionales, en 17 lotes auditados de forma
estrictamente secuencial (un subagente por vez). Ningun fichero `.py` se modifico
durante la auditoria.

**Estado de la correccion**: los bloques P1 (12 puntos), P2 (8), P3 (15) y el
bloque P4 (P4-A: 20, P4-B: 54) estan resueltos en la rama
`feature/ui-shadcn-puro`, cada correccion con su test. Quedan dos puntos
**por decision del operario**: **L7-5** (`abrir_proyecto` sin llamador en
produccion; el fallo de TIA ya sale tipado) y **L2-7** (dos instancias
compartiendo el `zc.log`, que pide un mutex o un log por PID). **L11-2** es
una desviacion documentada: la compilacion post-commit devuelve
`{"ok": False}` a proposito, porque va despues de la transaccion confirmada.

| Severidad | Count | Que significa |
|---|---|---|
| Alta | 11 | Bug con perdida de datos o violacion de contrato, alcanzable hoy |
| Media | 30 | Riesgo sin cobertura, duplicacion, codigo muerto, senal engañosa |
| Baja | 77 | Mejora menor, codigo muerto, docstring caducado |
| **Total** | **118** | |

### Por categoria

| Categoria | Alta | Media | Baja | Total |
|---|---|---|---|---|
| A. Concurrencia, hilo STA y estado compartido | 2 | 5 | 7 | 14 |
| B. Validacion de entrada y manejo de errores | 4 | 10 | 16 | 30 |
| C. Arquitectura, capas y DRY | 3 | 6 | 26 | 35 |
| D. Integridad de los ficheros de TIA (SimaticML/SD) | 2 | 4 | 22 | 28 |
| E. Logica de dominio (diff, mapas, Excel) | 0 | 5 | 6 | 11 |

### Recuento por lote

| Lote | Ficheros | Hallazgos |
|---|---|---|
| 1. Errores, sesion, arranque | 4 | 5 |
| 2. Bandeja, config, icono, logs | 4 | 7 |
| 3. Motor TIA (errores, eventos, job, servicio) | 4 | 5 |
| 4. Transaccion, workdir, funciones PLC | 4 | 2 |
| 5. Funciones bloques y web app | 4 | 6 |
| 6. Rutas Flask del nucleo | 4 | 6 |
| 7. tia_ops 1/2 | 4 | 5 |
| 8. tia_ops 2/2 | 4 | 7 |
| 9. Simatic ML (XML) | 3 | 10 |
| 10. Simatic SD (texto) | 4 | 12 |
| 11. Area alimentacion (base y rutas) | 4 | 10 |
| 12. Excel maestro | 5 | 11 |
| 13. Dispositivos y entidades | 5 | 10 |
| 14. Procesos 1/2 | 3 | 4 |
| 15. Procesos 2/2 y transaccion | 4 | 5 |
| 16. FBs dispositivos y entidades | 4 | 6 |
| 17. FBs procesos | 4 | 7 |

### Los tres defectos con mayor daño

1. **L13-1 + L4-1** — el sync de dispositivos puede **borrar un dispositivo de
   TIA** (alta antes que borrado) y el workdir puede **importar bloques de una
   ejecucion anterior** (borrado silencioso). Ambos confirmarian datos ajenos en
   el PLC del operario.
2. **L12-1 + L14-1 + L17-1** — una celda vacia del Excel se interpreta como
   **0** y se escribe en TIA (N_MAX), y una ruta de sync deja **comentarios
   obsoletos sin borrar** informando que no habia nada que aplicar. El Excel es
   la entrada del operario: un hueco se convierte en una escritura.
3. **L5-1 + L10-1** — un `Name` nulo produce un bloque renombrado a `"None"` y
   **se confirma** (el `str(None)` pasa la verificacion del SDK), y un valor con
   un salto de linea **rompe el `.s7dcl`** dejandolo inservible para el import.

### Plan de accion

#### P1 - Correccion inmediata (dano a datos o al proyecto del operario)

Ninguno requiere refactor: son cambios de una o dos lineas en el sitio
correcto, y todos estan cubiertos por el patron que el repo ya usa.

| # | Hallazgo | Correccion | Fichero | Estado |
|---|---|---|---|---|
| 1 | L13-1 | Invertir el orden: borrar por valor **antes** de anadir | `dispositivos/sincronizacion.py:188-189` | `[RESUELTO]` |
| 2 | L4-1 | Propagar el fallo de `rmtree` en vez de `ignore_errors=True` | `nucleo/tia/workdir.py:301` | `[RESUELTO]` |
| 3 | L12-1 | Saltar la celda N_MAX vacia en vez de convertirla en 0 | `excel/parser.py:213` | `[RESUELTO]` |
| 4 | L14-1 | Avisar cuando el N_MAX del Excel viene a 0 | `procesos/mapa.py:217` | `[RESUELTO]` |
| 5 | L5-1 | Rechazar `Name` que no sea `str` no vacia, en la frontera del SDK | `tia_ops/bloques.py:264-270` | `[RESUELTO]` |
| 6 | L10-1 | Rechazar valores con `\r`, `\n` o caracteres de control | `simatic/sd/propiedades.py:85-87` | `[RESUELTO]` |
| 7 | L13-2 | Emitir el `add` tambien cuando la clave esta en `renombrados_tia` | `entidades/diferencias.py:283-284` | `[RESUELTO]` |
| 8 | L17-1 | Devolver los textos del export original cuando no hubo N_MAX | `procesos/sincronizar.py:649-650` | `[RESUELTO]` |
| 9 | L9-1 | Insertar la constante en el `ObjectList`, no en la raiz | `simatic/ml/constantes_modificador.py:579-589` | `[RESUELTO]` |
| 10 | L10-2 | No inyectar `:= ()` en arrays que no sean UDT | `simatic/sd/comentarios_array.py:338-341` | `[RESUELTO]` |
| 11 | L2-1 | Reintentar la desconexion cuando hay trabajo en curso | `nucleo/app/bandeja.py:206-215` | `[RESUELTO]` |
| 12 | L3-1 | Comprobar el hilo vivo antes del check de ocupado en `lanzar` | `nucleo/tia/servicio.py:373-378` | `[RESUELTO]` |

Los 12 puntos del bloque P1 estan resueltos (rama `feature/ui-shadcn-puro`). Cada
correccion lleva su test. Tres hallazgos necesitan un ajuste de contrato que se
aprobo con el cambio:

- **L10-2**: el tipo del array se deduce ahora de su **declaracion** en el
  ``.s7dcl`` (`tipo_del_array`), no del parametro `tipo_array` que pasa el
  llamador. El parametro seguia siendo erroneo en dispositivos (passaba
  `Simple` para un array que es UDT) y por ahi `:= ()` se colaba en un
  array Simple.
- **L3-1**: el trabajo **encolado** no se pierde (lo toma el hilo nuevo); solo se
  libera el que estaba **en ejecucion**. El test que codificaba el bug del
  caso B (el segundo `lanzar` sobrescribia el primero) se reescribio.
- **L10-1**: los caracteres de control se rechazan solo en las propiedades que
  van a la **cabecera** del ``.s7dcl`` (``Author``, ``Version``). Las MLC
  (``Title``, ``Comment``) van al YAML del ``.s7res``, que si tolera el salto
  de linea y tiene un test que lo fija.

#### P2 - Correccion de contrato (el operario recibe informacion falsa)

Todos son el mismo patron: el trabajo dice "no habia nada que aplicar" o
"revertida" cuando en realidad no se verifico nada o el rollback fallo.

- L16-1, L16-2 `[RESUELTO]`: avisar cuando la tabla de N_MAX no existe en TIA, en vez de
  reportar "no habia nada que aplicar" (`dispositivos/sincronizar.py:507-519`,
  `entidades/sincronizar.py:282-286`).
- L15-1 `[RESUELTO]`: `estado_no_ejecutada` cuando la transaccion ni se abrio
  (`funciones/_transaccion.py:47-59`).
- L17-2 `[RESUELTO]`: no anteponer "revertida" cuando el rollback fallo
  (`procesos/crear.py:511-516`).
- L5-2 `[RESUELTO]`: el mensaje de la verificacion offline debe decir que las propiedades
  **si** se importaron (`aplicar.py:128-132`).
- L5-4 `[RESUELTO]`: el fallo del import lleva la misma nota de estado que los demas
  (`aplicar.py:222-225`).
- L17-6 `[RESUELTO]`: envolver los pasos 6-9 del sync para que el error incluya
  `resumen_transacciones` (`procesos/sincronizar.py:189-215`).
- L11-3, L11-4 `[RESUELTO]`: distinguir "XML corrupto" de "XML ausente", y alinear el aviso
  del FB con el resumen (`diferencias.py:83-92`, `:117-121`).
- L3-2 `[RESUELTO]`: exponer `POST /api/trabajos/<job_id>/cancelar`, o documentar que la
  cancelacion queda pendiente (`servicio.py:383-403`).

Los 8 puntos del bloque P2 estan resueltos (rama `feature/ui-shadcn-puro`). Cada
correccion lleva su test. Tres ajustes de alcance que se hicieron con el cambio:

- **L15-1**: la entrada al contexto y el cuerpo van por separado con
  `contextlib.ExitStack` (no con `transaccion(...).__enter__()` a pelo: el
  `@contextmanager` devuelve un manager que hay que entrar una sola vez).
- **L11-3**: `DiffNMax` lleva un campo propio `xml_corrupto` (XOR con
  `xml_ausente`). Como `proc_calcular_diff_n_max` y `ent_calcular_diff_n_max`
  reutilizan `disp_calcular_diff_n_max`, la rama corrupto se anadio tambien en
  los consumidores de procesos y entidades (sync y prevision), si no el cambio
  los dejaba en silencio ante un XML truncado. `nmax_error` (el campo que ve la
  SPA) tambien cubre el caso corrupto.
- **L3-2**: la ruta nueva es `nucleo/web/rutas/trabajos.py`
  (`POST /api/v1/trabajos/<job_id>/cancelar`, 200/404) y se registra en `main`.
  La SPA puede enlazarse a ella en un bloque futuro; el servicio ya tenia
  `cancelar(job_id)` cubierto por tests.

Decisiones documentadas (no son bugs, son decisiones de contrato):

- **L11-2** (compilacion post-commit con `{"ok": False}`): se **mantiene** la
  desviacion a proposito. La compilacion va despues de la transaccion ya
  confirmada: lanzar excepcion perderia el sync ya aplicado. El `{"ok": False}`
  no es control de flujo, es la forma observable del resultado, y se registra
  en el log. La norma 4 de `.operator-shared/operator.md` deberia exceptuar
  explicitamente la compilacion post-commit cuando se toque el doc.
- **L7-1** (`tia_ops` importa `nucleo`): **resuelto en P4-A** (`c755cb3`).
  Se hizo con su propia entrega, como se planeo aqui: `proyecto_activo`
  (~15 lineas) vive en `tia_ops/_resolver.py` y lanza `OperacionError`;
  `nucleo/tia/transaccion.py` lo importa de alli y lo traduce a
  `SinProyectoError` en su borde. La comprobacion `tia_ops -> nucleo` esta
  en `tests/test_fronteras.py`.

#### P3 - Correccion de validacion (entradas que llegan sin filtrar)

- L6-1 `[RESUELTO]`: un cuerpo JSON que no es objeto da 500 en vez de 400
  (`nucleo/web/rutas/plc.py:49-50, 87-88`).
- L6-2 `[RESUELTO]`: `bloques` se itera sin comprobar que es lista (`plc.py:88`).
- L6-3 `[RESUELTO]`: validar el parametro de ruta `<plc>` en las tres rutas que lo usan
  (`plc.py:81, 91, 98`).
- L4-2 `[RESUELTO]`: la ruta de escaneo valida el PLC contra `sesion.plcs`
  (`nucleo/funciones/plc/escanear.py:20`).
- L11-1 `[RESUELTO]`: `isdigit()` acepta digitos unicode que `int()` no parsea
  (`areas/alimentacion/rutas.py:408-409`).
- L11-5 `[RESUELTO]`: `_plc()` no valida el tipo (`areas/alimentacion/rutas.py:393-394`).
- L12-2 `[RESUELTO]`: las celdas de error de Excel (`#N/A`, `#REF!`) pasan como texto real
  (`excel/parser.py:370-385`).
- L12-3 `[RESUELTO]`: un decimal con separador de miles se convierte en 0.0
  (`excel/parser.py:413-425`).
- L12-4 `[RESUELTO]`: un Excel corrupto lanza excepcion no tipada (`excel/parser.py:65`).
- L15-2 `[RESUELTO]`: `minimos` del manifest sin validar (`procesos/plantillas.py:141-145`).
- L1-3 `[RESUELTO]`: el puerto no se valida por rango (`nucleo/app/main.py:403`).
- L1-2 `[RESUELTO]`: el config se escribe en disco antes de validar
  (`nucleo/app/main.py:274`).
- L9-3, L12-4 `[RESUELTO]`: `ParseError`/`OSError` crudos donde deberia haber
  `OperacionError` (`simatic/ml/constantes_modificador.py:50, 57`,
  `constantes_parser.py:55, 58`).
- L2-2 `[RESUELTO]`: `cargar_config` duplica la lectura y pierde el tipado de `OSError`
  (`nucleo/app/config.py:379-386`).
- L11-9 `[RESUELTO]`: el modelo de config no rechaza cadenas vacias
  (`areas/alimentacion/config.py:75-99`).

Los 15 puntos del bloque P3 estan resueltos (rama `feature/ui-shadcn-puro`).
Cada correccion lleva su test. Cuatro ajustes de alcance que se hicieron con
el cambio:

- **L6-1/L6-3/L4-2**: la validacion de `<plc>` que tenia `seleccionar` se
  extrajo a `_plc_desconocido()` y se aplico a las tres rutas con `<plc>` en
  la URL; el cuerpo se lee con `_cuerpo()` (400 si no es objeto). El mismo
  patron (`get_json(silent=True) or {}`) se repetia en las rutas de
  `alimentacion` (`_plc`, `_proc_uid`, `_dir_plantilla`): tambien ahi se
  corrigio en la misma pasada.
- **L11-5**: `_dir_plantilla()` rechaza tambien lo que no es cadena (mismo
  defecto que `_plc`, misma linea).
- **L12-3**: solo se acoto `_decimal`. `_entero("1.234")` sigue leyendo el
  punto como decimal: sin coma no hay forma de saber si es 1234 o 1.234, y
  la auditoria no prescribe fix para el.
- **L11-9**: `min_length=1` en los ocho campos de nombre que lista la
  auditoria (los nombres se repiten en `ConfigDispositivo` y
  `ConfigEntidades`). `plantillas_procesos` y `comentario` conservan su
  default vacio (valido por diseno).

#### P4 - Limpieza (DRY, codigo muerto, robustez)

- **DRY** `[RESUELTO]` (P4-B): L16-3 (`_recalcular_prevision` en 3 dominios) y
  L16-6 (`_paso` en 3 dominios) viven ahora en `funciones/_recalcular.py` y
  `funciones/_pasos.py`; L17-7 (logica de crear duplicada) en
  `proc_datos_manifest` y `proc_copiar_carpeta`; L11-8 + L13-8 + L13-10
  (localizador de XML triplicado) en `sincronizacion_comun.localizar_xml`, con
  `EXTENSION_XML` en un solo sitio; L7-3 (`_propiedad` y `_ruta` duplicados) en
  `tia_ops/_resolver.py`; L10-12 (`textos_mlc` duplica `mapa_mlc`;
  constantes de encoding en triplicado) con `textos_mlc` delegando en
  `mapa_mlc` y las constantes en `simatic/sd/_constantes.py`; L9-8 (recorrido
  Name/Value en 4 sitios) en `simatic/ml/_constantes.py`; L13-4
  (`COMENTARIO_SLOT_CERO`) y L13-7 (`TIPO_ARRAY`, `ENCODING_SD`) con una sola
  fuente de verdad; L15-5 (`PREFIJO_TEMPORAL`) con la constante del nucleo.
- **Capas**: L7-1 `[RESUELTO]`: `tia_ops` ya no importa del nucleo —
  `proyecto_activo` se movio a `tia_ops/_resolver.py` (lanza `OperacionError`)
  y `nucleo/tia/transaccion.py` lo importa de alli, traduciendolo a
  `SinProyectoError` en el borde. La comprobacion `tia_ops -> nucleo` esta en
  `tests/test_fronteras.py`. `SinProyectoError` se queda en el nucleo:
  moverlo a `zc_suite.errores` romperia la jerarquia `TIAError`.
- **Codigo muerto** `[RESUELTO]` (P4-B): L1-4, L2-4, L2-5, L2-6, L3-4, L3-5,
  L5-5, L7-2, L7-4, L8-1..L8-7, L9-6, L9-7, L9-9, L9-10, L10-7, L12-8, L12-10,
  L12-11, L13-5, L13-6, L14-4, L16-4, L16-5, L17-3, L17-5.
- **Robustez** `[RESUELTO]` (P4-A): escrituras no atomicas (L5-3 resuelto por
  efecto del fix de L4-1, L6-6, L9-5, L10-6, L10-9), namespaces sin registrar
  (L9-4), segmentos XML sin cualificar (L9-2), estado compartido sin lock
  (L12-5, L12-6), y la race del servidor (L1-5).

El sub-lote P4-A (robustez, concurrencia y capas) esta resuelto en la rama
`feature/ui-shadcn-puro` (13 commits, `d65754d`..`c755cb3`). Cada correccion
lleva su test. Ademas de lo que listan los bullets, cubre la race de
cancelacion del hilo de TIA (L3-3), el check-then-act de `seleccionar`
(L6-4), el YAML de comentarios sin `width` y sus excepciones crudas (L10-3,
L10-4), el `re.escape` del identificador (L10-5), la perdida de otros idiomas
al reconstruir el `.s7res` (L10-8), la lectura de la cabecera (L10-10,
L10-11) y el `Num.DB` vacio del Excel que producia nombres `DB0` (L14-2).

El sub-lote P4-B (DRY y codigo muerto) esta resuelto tambien en la rama
`feature/ui-shadcn-puro` (19 commits, `2c54f12`..`ee9f9be`). Cada correccion
lleva su test. Los hallazgos que no son solo limpieza, y que por eso se
anotan aparte:

- **L14-4** (`current_count`): el campo contaba los slots del mapa de
  comentarios, que trae una entrada por cada slot del Excel **y** de TIA.
  Con el Excel pidiendo mas slots de los que hay, el conteo daba igual
  que el deseado y la prevision tapaba los slots que faltaban. Ahora
  cuenta los indices del `.s7dcl`.
- **L16-4**: dos tipos del config con la misma `tabla_tags` se pisaban
  (los diffs se indexaban por tabla): el segundo reemplazaba al primero y
  sus datos se perdian sin aviso. Los diffs se indexan por `(tipo, tabla)`
  y el tipo lo da el config.
- **L16-5**: los slots que anade el Excel no estan en `slots_tia`, asi que
  la vista unificada no los pintaba y el resumen no cuadraba con lo que
  veia el operario.
- **L17-5**: los FB de procesos declaraban cinco y ocho pasos y, sin
  escaneo fresco, no ejecutaban ninguno: el trabajo terminaba "ok" con
  todos en "pending" y el faceplate al 0%.
- **L5-5**: un cambio con las props vacias terminaba "ok" sin aplicar
  nada: un no-op con estado ok engana a la SPA.
- **L8-1**, **L8-2**, **L8-5**, **L8-7**: el SDK dejaba de tragarse sus
  fallos (un `Name` indescodificable tumbaba el sync; una lectura del
  resultado de compilar fallida se leia como "compilacion limpia"; un
  filtro de exportacion vacio y una carpeta de importacion vacia eran
  no-ops silenciosos).
- **L2-6**: un `OSError` al crear la carpeta de reserva de los logs
  tumbaba `main()` antes de instalar el handler: en el `.exe`, sin
  `sys.stderr`, era una muerte silenciosa.

Quedan **L7-5** (`abrir_proyecto` en `tia_ops/proyecto.py`, sin llamador en
produccion) y **L2-7** (dos instancias comparten el `zc.log`): ambos son
**decision del operario**, no codigo muerto por descuido. En L7-5 el fallo
de TIA al abrir el proyecto ya sale tipado; lo que queda es cablear una ruta
o borrar la funcion. En L2-7 hace falta un mutex de instancia unica o un
log por PID, y eso cambia como arranca la app en la maquina del operario.

### Cobertura y limites de esta auditoria

- Los 73 ficheros funcionales de `backend/zc_suite/` estan cubiertos. Los
  `__init__.py` se revisaron solo donde contienen logica.
- Ningun hallazgo se apoya en una suposicion: cada uno se verifico releyendo
  las lineas citadas y comprobando los llamadores con `rg` sobre `backend/` y
  `tests/`. Los de mayor impacto (L13-1, L13-2, L17-1, L12-1) se reprodujeron
  ejecutando el codigo.
- **No verificado en vivo contra TIA Portal**: el entorno de auditoria no tiene
  TIA ni el SDK de Siemens. Los hallazgos L10-2 (inyeccion `:= ()` en arrays
  Simple) y L9-1 (constante fuera del `ObjectList`) deducen el rechazo de TIA V21
  del esquema y del precedente del bug ya conocido del `Comment`; confirmarlos
  exige un smoke del operario.
- **No ejecutada la suite** durante la auditoria (modo solo lectura). Los
  hallazgos L4-2, L6-1, L6-2, L12-1, L12-2, L12-3, L12-4, L13-1, L13-2, L14-1,
  L14-2, L17-1 y L17-7 no estan cubiertos por tests existentes: la correccion
  deberia anadir uno. Todas las correcciones de P1, P2, P3, P4-A y P4-B llevan
  test cada una.
- El L11-2 (`{"ok": False}` en la compilacion post-commit) es una **decision
  de arquitectura pendiente**, no un bug: necesita una regla escrita, no un
  cambio de codigo. (Esta linea citaba antes "L2-3" para el import de
  `tia_ops` del nucleo: era el L7-1, resuelto con codigo y test en P4-A.)

---

## Lote 1 - Errores, sesion y arranque

Ficheros: `errores.py`, `nucleo/sesion.py`, `nucleo/app/main.py`, `nucleo/app/servidor.py`.
Verificados releyendo las lineas citadas y comprobando los llamadores con `rg`.

### L1-1 `[RESUELTO]` `sesion.py:231-244` y `sesion.py:271-281` — codigo duplicado y docstring que miente
**Severidad: Media** — regla: DRY / contrato de la sesion.

`perder_tia()` y `vaciar()` tienen cuerpo identico (los cinco campos: `_plcs`,
`_proyecto`, `_seleccionado`, `_escaneos`, `_datos_area`). Dos consecuencias:

- Si se anade un campo al estado y se limpia en `vaciar()` pero no en
  `perder_tia()`, al perder el portal ese campo sobrevive con datos de la
  conexion vieja.
- El docstring de `perder_tia()` afirma "Lo que cada area guarda por su cuenta
  (lo que no depende de TIA) no se toca", pero `_datos_area.clear()` si vacia
  los datos de las areas. El texto describe un comportamiento que el codigo no
  tiene.

**Correccion:** que `perder_tia()` delegue en `vaciar()` (ya toma su propio
lock) y corregir el docstring para que describa lo que hace.

### L1-2 `[RESUELTO]` `main.py:274` — el config en disco se escribe antes de validar
**Severidad: Media** — regla: manejo de errores / integridad de datos.

`recargar_config_app` llama a `escribir_config(ruta, datos)` (linea 274) y solo
despues recarga y valida (275-292). El `except` (289-306) restaura el estado
anterior **en memoria** (`CLAVE_CONFIG`, `CLAVE_ESTADO_CONFIG`) pero no el
fichero.

Caso concreto: si `cargar_config(ruta)` o `_refrescar_areas` lanza (hoy
`alimentacion` traga `ConfigInvalidoError` dentro de `_modelo`, asi que es
latente, pero cualquier area nueva que no lo haga lo dispara), el `config.json`
queda con el valor rechazado mientras la memoria vuelve atras. Al reiniciar la
app carga un config que la propia app rechazo, contradiciendo el docstring
(259-260) y el comentario del `except` ("no dejar la app a medio recargar").

**Correccion:** escribir el disco solo despues de que la recarga valide; si se
quiere mantener el orden actual, re-escribir los `datos` anteriores en el
`except`.

### L1-3 `[RESUELTO]` `main.py:403` — el puerto no se valida por rango
**Severidad: Baja** — regla: validacion de entrada.

`if not host or not puerto_texto.isdigit()` acepta `0` y cualquier valor
mayor de 65535. `--web 127.0.0.1:99999` pasa la validacion y llega a
`puerto=int(puerto_texto)` (linea 417): en modo consola, `app.run` revienta con
`OSError` sin capturar; en modo bandeja, `_servir` loguea el error y la web
nunca bindea, y el `wait_until_alive` de la bandeja caduca a los 10 s.

**Correccion:** `if not host or not puerto_texto.isdigit() or not 0 < int(puerto_texto) < 65536`.

### L1-4 `[RESUELTO]` `main.py:208, 286, 302` — literal `"ZC_CATALOGO"` en vez de la constante
**Severidad: Baja** — regla: DRY / constantes.

El literal aparece en 3 sitios de `main.py` mientras existe `CLAVE_CATALOGO`
(`nucleo/web/rutas/catalogo.py:14`), que el propio `catalogo.py` ya usa. Renombrar
la clave obliga a tocar 4 sitios, y `main.py` ya importa el resto de `CLAVE_*`.

**Correccion:** importar `CLAVE_CATALOGO` y usarlo en los 3 sitios.

### L1-5 `[RESUELTO]` `servidor.py:57-75` frente a `servidor.py:100-117` — race entre `stop()` y el bind
**Severidad: Baja** — regla: concurrencia.

`stop()` lee `_servidor` (aun `None`, el hilo no ha bindeado) → no hace
`shutdown()` → `hilo.join(5 s)` caduca porque el hilo ya esta en
`serve_forever()` → `stop()` pone `_hilo = None`, `_servidor = None` y limpia
`_vivo`. Despues `_servir` asigna `_servidor`, pone `_vivo` y sigue sirviendo.

Caso concreto: `start(); stop()` dentro de la ventana de bind deja un servidor
invisible atendiendo peticiones con `is_alive() == False`; un `start()` posterior
falla en `_puerto_disponible()` porque el puerto sigue en uso y la web no
reinicia. No es alcanzable desde el menu de bandeja (solo llama `stop()` con
`is_alive()`), pero rompe el contrato documentado de `stop()` ("apaga el
servidor y espera al hilo").

**Correccion:** un `threading.Event` que `stop()` activa y `_servir` comprueba
antes de `serve_forever()`, cerrando el servidor si ya estaba activado.

### Sin hallazgos

`backend/zc_suite/errores.py` — `ZCError` y `OperacionError` son contrato vivo
(usados por lanzadores en `tia_ops/`, `simatic/` y las areas); sin codigo muerto.

## Lote 2 - App escritorio y bandeja

Ficheros: `nucleo/app/bandeja.py`, `nucleo/app/config.py`, `nucleo/app/icono.py`,
`nucleo/app/logs.py`.

### L2-1 `[RESUELTO]` `bandeja.py:206-215` — "Salir" descarta la desconexion si hay trabajo en curso
**Severidad: Alta** — regla: concurrencia / contrato de "Salir: desconecta limpio".

El callback de "Salir" encola `tia.desconectar` con `servicio.lanzar(...)` dentro
de un `try/except Exception` que solo loguea un `warning` (208-209). Si hay un
trabajo en curso, `lanzar` levanta `OcupadoError` y **la desconexion nunca se
encola**.

Consecuencias encadenadas:

- El bucle de espera (210-214) agota los 5 s y `servicio.parar()` (215) hace
  `join(5)`. Si el trabajo sigue vivo, `servicio.py:261-263` deja `_hilo = None`
  con el hilo aun vivo: el proceso termina matando el hilo de TIA en mitad de una
  llamada COM, sin cerrar el portal.
- Variante sin `OcupadoError`: si vencen los 5 s con el trabajo aun en cola,
  `_bucle` comprueba `_parar` **antes** de coger el pendiente
  (`servicio.py:281-286`) y el trabajo de desconexion se descarta igualmente.
- `desconectar_y_parar` no tiene ningun test (0 resultados en `tests/`).
- Efecto colateral: el callback puede congelar la UI de la bandeja hasta ~15 s
  (`web.stop` 5 s + espera 5 s + `join` 5 s).

**Correccion:** en `OcupadoError`, esperar con cota a que `servicio.ocupado` sea
`False` y reintentar `lanzar` antes de pasar a la espera y a `parar()`.

### L2-2 `[RESUELTO]` `config.py:379-386` frente a `config.py:311-316` — lectura duplicada que pierde el tipado de `OSError`
**Severidad: Media** — regla: DRY / "fallos esperados = subclases de `ZCError`".

`cargar_config` reimplementa la lectura y el parseo en vez de reutilizar
`leer_datos`, y solo captura `JSONDecodeError`. `leer_datos` si captura `OSError`
y lo convierte en `ConfigError`.

Caso concreto: `config.json` bloqueado por un editor o por una sincronizacion en
Windows → `PermissionError` (subclase de `OSError`) escapa de `cargar_config` sin
tipar. `recargar_config_app` (`main.py:275`) lo propaga, y la ruta HTTP solo
captura `ConfigError` → 500 generico sin mensaje para el operario.

**Correccion:** que `cargar_config` reutilice `leer_datos(destino)` tras la
comprobacion `is_file()`.

### L2-3 `[RESUELTO]` `config.py:317-318` — `leer_datos` no exige que el JSON sea un objeto
**Severidad: Baja** — regla: validacion de entrada.

`leer_datos` devuelve cualquier JSON de primer nivel. Si el `config.json` se
queda como `[1,2,3]` (JSON valido) y el operario pulsa guardar plantillas,
`recargar_config_app` ejecuta `datos.get("areas", {})` (`main.py:267`) →
`AttributeError` → 500 generico en vez de `ConfigError`. El arranque no alcanza
este estado (ahi `cargar_config` valida), asi que solo queda expuesto el dato
crudo.

**Correccion:** `isinstance(datos, dict)` en `leer_datos`, y `ConfigError` si no.

### L2-4 `[RESUELTO]` `config.py:116-118` — `ruta_config_usuario()` sin ningun llamador
**Severidad: Baja** — regla: codigo muerto.

`rg` sobre `backend/`, `tests/`, `build_exe.py` y `scripts/`: solo aparece su
definicion. `resolver_config` inlinea la misma expresion en la linea 187.

**Correccion:** borrarla, o llamar a `ruta_config_usuario()` desde
`resolver_config` y eliminar la duplicacion de la expresion.

### L2-5 `[RESUELTO]` `config.py:65-72, 83` — `ConfigRutas` y el campo `paths` sin consumidor
**Severidad: Baja** — regla: codigo muerto / superficie de config sin uso.

Ni `ConfigRutas` ni `Config.paths` los consume codigo de produccion: `rg` solo
encuentra la definicion, el `Field` y un assert de test
(`tests/nucleo/app/test_config.py:194`, `model_dump() == {}`). La conservacion
de las claves que pone el operario viaja por los datos crudos
(`leer_datos`/`escribir_config`), no por el modelo.

**Correccion:** borrar la clase y el campo, y retirar el assert del test.

### L2-6 `[RESUELTO]` `logs.py:100-101` — la carpeta de reserva puede fallar sin proteccion
**Severidad: Baja** — regla: manejo de errores / contrato del docstring.

El docstring de `carpeta_de_logs` promete que la carpeta "siempre existe tras la
llamada", pero el `reserva.mkdir(...)` final (linea 100) no va protegido: si
falla (perfil de dominio bloqueado), el `OSError` sale de `carpeta_de_logs` →
`configurar_logging` revienta **antes** de instalar el handler de fichero →
`main()` muere sin log (los hooks de excepcion se instalan despues,
`main.py:407-408`; en el `.exe` `sys.stderr` es `None`, luego muerte silenciosa).

**Correccion:** envolver en `try/except OSError` y caer a
`tempfile.gettempdir()`.

### L2-7 `logs.py:152-158` — dos instancias comparten el mismo `zc.log`
**Severidad: Baja** — regla: concurrencia / streams compartidos.

Un unico `zc.log` con `RotatingFileHandler` y dos procesos vivos: el codigo ya
anticipa "otra instancia funcionando" (`servidor.py:96-103`, doble clic en el
`.exe`; la segunda no bindea el puerto pero la bandeja la mantiene viva). Ambos
procesos escriben el mismo fichero. En Windows la rotacion (`os.replace` sobre
`zc.log`) falla con `PermissionError` mientras el otro proceso lo tiene abierto →
`handleError` → lineas de log perdidas en silencio (sin consola en el `.exe`).

**Correccion:** mutex de instancia unica al arrancar, o un log por PID. Si se
acepta el riesgo, documentarlo explicitamente.

**Estado: NO resuelto (decision del operario).** Un mutex de instancia unica
o un log por PID cambian como arranca la app en la maquina del operario
(el doble clic en el `.exe` es el caso real). Es decision suya, no un fix
mecanico.

### Sin hallazgos

`backend/zc_suite/nucleo/app/icono.py` — `imagen_del_icono` la usa
`bandeja.py:181`; `generar_ico` la usa `build_exe.py:939`; el fallback de fuentes
ante `OSError` es correcto.

## Lote 3 - Motor TIA y concurrencia

Ficheros: `nucleo/tia/errores.py`, `nucleo/tia/eventos.py`, `nucleo/tia/job.py`,
`nucleo/tia/servicio.py`. Lote mas critico: es el motor de concurrencia y el
corazon del contrato de ejecucion.

### L3-1 `[RESUELTO]` `servicio.py:373-378` con `servicio.py:342-359` — la recuperacion del hilo muerto esta rota en los dos sentidos
**Severidad: Alta** — regla: contrato de ejecucion (`202` encolado / `409` ocupado)
y el intento explicito del modulo de recuperarse de un hilo muerto.

`_asegurar_hilo()` es el unico sitio que reinicia `_ocupado = False` (linea 356),
`_trabajo_actual = None` y publica el aviso de que el trabajo en curso se ha
perdido. Su unico llamador es `lanzar`, en la linea 378, **despues** del check de
ocupado.

- **Caso A (app zombi permanente).** El hilo de TIA muere con `_ocupado=True`
  (trabajo en curso o encolado en el instante de la muerte). Todo `lanzar`
  posterior lanza `OcupadoError` en la linea 375 y nunca llega a
  `_asegurar_hilo()`. `_ocupado` solo se reinicia en el `finally` de `_ejecutar`
  (linea 564, exige hilo vivo) o en `_asegurar_hilo` (linea 356,
  inalcanzable). Resultado: **409 para siempre** hasta reiniciar la app. Ningun
  test lo cubre: el test `test_servicio.py:762` mata el hilo con `_ocupado=False`.
- **Caso B (trabajo perdido).** Hilo muerto con `_ocupado=False`. `lanzar#1`
  reclama `_ocupado=True` (376) y pone `_pendiente=J1` (377); `_asegurar_hilo`
  detecta el hilo muerto y **deshace la reclamation** (`_ocupado=False`, 356),
  pero `_pendiente` sigue siendo J1. Un `lanzar#2` antes de que `_bucle` consuma
  J1 pasa el check de ocupado y **sobrescribe `_pendiente` con J2** (377): J1 se
  pierde en silencio, nunca emite evento `job` y el faceplate queda colgado;
  ademas `ocupado` devuelve `False` mientras hay trabajo en cola. El test
  existente (`test_servicio.py:762-774`) solo.await J2, asi que pasa aunque J1 se
  pierda.

**Correccion:** en `lanzar`, dentro del `with self._lock:` y **antes** del check de
`_ocupado`, comprobar `_hilo_vivo()`; si el hilo murio, reiniciar
`_ocupado`/`_pendiente`/`_job_actual`/`_trabajo_actual` y publicar el aviso ahi
(mover la logica de recuperacion de `_asegurar_hilo` dentro de la seccion
bloqueada).

### L3-2 `[RESUELTO]` `servicio.py:383-403` — la cancelacion no tiene via de acceso desde la SPA
**Severidad: Media** — regla: "La cancelacion es cooperativa: `tia.cancelar(job_id)`
y el siguiente `job.paso()` aborta con `CanceladoError`".

El mecanismo es correcto y cubre tanto el trabajo pendiente como el en curso
(lineas 392-403), pero `rg` de `cancel|cancelar|abort|detener` sobre
`backend/zc_suite/nucleo/web/` y `frontend/src/nucleo/api.js` da 0
coincidencias: no hay ruta HTTP ni llamada del frontend. Los unicos llamadores
son tests (`test_servicio.py:436`, `test_crear.py:311`).

Caso concreto: una sincronizacion larga no se puede cancelar desde la SPA; el
contrato de cancelacion es inoperante en produccion.

**Correccion:** exponer `POST /api/trabajos/<job_id>/cancelar` que llame a
`servicio.cancelar`, o documentar explicitamente que la cancelacion queda
pendiente.

### L3-3 `[RESUELTO]` `servicio.py:284-286` frente a `servicio.py:501-502` — ventana donde la cancelacion se pierde
**Severidad: Baja** — regla: concurrencia.

`_bucle` retira `_pendiente` bajo lock (285-286) y lo suelta; `_job_actual` solo
se asigna en `_ejecutar` (502), dentro de otro `with self._lock`. `cancelar` lee
ambos bajo lock (393-394): en esa ventana los dos son `None` y devuelve `False`
(400-401).

Caso concreto: el operario cancela justo en la transicion encolado→ejecutando; la
peticion se pierde en silencio y el trabajo se ejecuta entero.

**Correccion:** asignar `_job_actual` dentro del mismo bloque `with self._lock:`
donde `_bucle` retira el pendiente.

### L3-4 `[RESUELTO]` `servicio.py:709` y `servicio.py:713` — `conectar` salta `pid_del_portal`
**Severidad: Baja** — regla: DRY / manejo de errores del SDK.

`conectar` llama a `portal.get_process_id()` en crudo (dos llamadas COM, lineas
709 y 713) en vez del envoltorio `pid_del_portal` (lineas 150-166), que aplica la
receta de errores .NET pendientes de `docs/TIA_OPENNESS.md` y comprueba `None`.
Ese envoltorio ya se usa en las lineas 576 y 661.

Caso concreto: si el portal muere tras el attach, el detalle queda como
`"PID None"` y el resultado es `{"conectado": True, "pid": None}`.

**Correccion:** `pid = pid_del_portal(portal)` una vez, y reutilizar la variable
en el `detail` y en el resultado.

### L3-5 `[RESUELTO]` `eventos.py:394-409` — `eventos_de()` sin ningun llamador
**Severidad: Baja** — regla: codigo muerto.

`rg` sobre `backend/`, `tests/` y `scripts/` no encuentra ningun import de
`eventos_de` desde `zc_suite.nucleo.tia.eventos`. Los `eventos_de` de los tests
son fixtures distintos, con otra firma (`eventos_de(eventos, "progress")`), en
`tests/nucleo/tia/test_job.py`. El docstring dice "Pensado para tests" pero
`test_eventos.py:13-23` no lo importa.

**Correccion:** borrarlo, o usarlo en `test_eventos.py`.

### Verificado y correcto (sin hallazgos)

- `eventos.py`: colas acotadas (`max_eventos=100`, politica de descarte), publicar
  nunca bloquea al hilo de TIA (cada suscriptor tiene su `Condition` propia), la
  hidratacion al conectar entrega el ultimo `progress`/`tia`/`job` como exige el
  contrato, y `normalizar_nivel` mantiene el vocabulario cerrado (`info`,
  `success`, `warning`, `error`).
- `job.py`: el estado del job solo se muta desde el hilo de TIA, salvo `cancelar`
  (hilo web), que solo toca un `threading.Event` y publica al bus (thread-safe);
  `paso()` comprueba la cancelacion antes de empezar; `texto_error` y
  `normalizar_nivel` se reutilizan desde fuente unica.
- `errores.py`: las seis clases de excepcion y `texto_error` tienen llamadores
  reales (`OcupadoError`, `SinPortalError`, `SinProyectoError`, `CanceladoError`,
  `TransaccionError`, `FueraDelHiloError`).

## Lote 4 - Transacciones y funciones nucleo

Ficheros: `nucleo/tia/transaccion.py`, `nucleo/tia/workdir.py`,
`nucleo/funciones/plc/escanear.py`, `nucleo/funciones/plc/listar_plcs.py`.

### L4-1 `[RESUELTO]` `workdir.py:301` — el borrado silencioso deja bloques viejos listos para importar
**Severidad: Alta** — regla: contrato de limpieza del propio modulo
(`workdir.py:239-241` y `249-251`).

`_borrar` hace `shutil.rmtree(carpeta, ignore_errors=True)`: borra parcialmente y
**falla en silencio** si algo esta bloqueado.

Cadena real, alcanzable: en Windows un `.s7dcl` exportado en ejecuciones
anteriores puede estar bloqueado (antivirus, indexador, el operador con el
fichero abierto). `limpiar_edicion` (`workdir.py:249`) deja restos, y el import
recorre la carpeta **entera**: `importar.py:72` llama a
`objetivo.import_blocks(import_root_directory=str(carpeta))` sin destino, luego
importa tambien los ficheros de la ejecucion anterior. Lo mismo con
`limpiar_sincronizar` → import de `carpeta.bloques_modified`
(`dispositivos/sincronizar.py:222` y `:621`).

Consecuencia: **bloques de una ejecucion anterior se importan al PLC sin que
nadie se entere**. Los tests no lo pillan (Linux, `tmp_path`, sin bloqueos).

**Correccion:** `if carpeta.exists(): shutil.rmtree(carpeta)` — conserva
`test_limpiar_una_carpeta_inexistente_no_falla` (`test_workdir.py:249`) y hace
que un bloqueo tumbe el trabajo con error explicito en vez de contaminar TIA.

### L4-2 `[RESUELTO]` `escanear.py:20` y `rutas/plc.py:81` — la ruta no valida el PLC antes de encolar
**Severidad: Baja** — regla: validacion de entrada.

`POST /api/v1/tia/plcs/<plc>/escanear` ("Actualizar") con un nombre de PLC
caducado (proyecto renombrado en TIA) responde **202** y el fallo llega despues
por SSE: `escanear_bloques` (`escanear.py:40`) toca el portal
(`proyecto_activo`) y solo entonces `buscar_plc` (`_resolver.py:26-34`) lanza
`OperacionError`.

La misma entrada en `/plcs/seleccionar` si devuelve **400 inmediato**
(`rutas/plc.py:59-61`, con test en `test_rutas_plc.py:266`). El fallo es tipado
(`ZCError`, WARNING sin traceback), asi que el dano es de UX y consistencia, no
de integridad.

**Correccion:** en la ruta `escanear_plc`, replicar la validacion de
`seleccionar` contra `sesion.plcs` cuando la lista no este vacia.

### Observacion (no es hallazgo)

`WorkdirPreview.limpiar_todo` (`workdir.py:193`) solo lo llaman los tests
(`test_workdir.py:229,243,255`): API de produccion sin uso. No hay limpieza de
`.build_cache/` al arrancar, pero el crecimiento esta **acotado**: los contextos
son un conjunto fijo y cada consumidor limpia al empezar, no hay colisiones
(un solo job a la vez por `OcupadoError`) y todo el trabajo usa `pathlib.Path`.

### Verificado y correcto (sin hallazgos)

- `transaccion.py`: el contrato esta implementado y cubierto por tests bien
  hechos (`test_transaccion.py`): el rollback se ejecuta siempre
  (`except BaseException`, lineas 86-94); un commit fallido hace rollback y
  lanza `TransaccionError` distinguiendo el fallo de la operacion del fallo del
  commit y si el rollback cuajo (95-117); `start_transaction` fallido propaga
  sin rollback (no hay nada que revertir); las notas se anaden con `add_note`
  sin perder el mensaje original. No hay guarda de anidacion, pero ningun
  llamador anida y solo hay un job a la vez: riesgo latente, no caso real.
- `listar_plcs.py`: la doble resolucion de proyecto solo puede fallar a medias
  si el operador cierra el proyecto entre las dos llamadas, y entonces el job
  falla tipado **sin** escribir sesion (`listar_plcs.py:31` no se alcanza):
  el estado anterior queda intacto.

## Lote 5 - Funciones bloques y Web app

Ficheros: `nucleo/funciones/bloques/aplicar.py`,
`nucleo/funciones/bloques/preparar.py`, `nucleo/web/app.py`,
`nucleo/web/rutas/catalogo.py`.

### L5-1 `[RESUELTO]` `aplicar.py:166-171` y `rutas/plc.py:122-130` — `Name` no se valida, y el rename se confirma corrupto
**Severidad: Alta** — regla: validacion de entrada (criterio B).

`_validar` valida el tipo y el valor de `Number` pero **no los de `Name`**, y la
ruta tampoco: solo comprueba que `cambios` sea un dict no vacio y que las
propiedades sean editables.

Cadena real: POST `/api/v1/tia/plcs/<plc>/bloques/editar` con
`{"cambios": {"DB10": {"Name": null}}}` → la ruta pasa → `_validar` pasa →
`aplicar_cambios` → `cambiar_propiedad` hace `str(valor)`
(`tia_ops/bloques.py:270`), luego lee el valor de vuelta y compara
`"None" == "None"` (`bloques.py:276-282`): **da el rename por aplicado** y la
transaccion se confirma. El bloque queda renombrado a `"None"`.

El repo ya blinda exactamente este fallo para `Number`: `validar_numero`
(`bloques.py:202-208`) existe precisamente porque `str(None)` es `"None"` y la
verificacion lo daria por aplicado ("`"None" == "None"` pasa"). No hay
equivalente para `Name`.

**Correccion:** en `_validar`, rechazar un `Name` que no sea `str` no vacia, y
repetir la regla en la ruta como se hace con `Number`.

### L5-2 `[RESUELTO]` `aplicar.py:128-132` con `aplicar.py:314-317` — el mensaje de fallo de la verificacion miente
**Severidad: Media** — regla: el resultado debe decir que transacciones se
confirmaron.

`_verificar` se ejecuta **despues** de que la transaccion de importacion offline
se haya confirmado (`_fase_offline` solo retorna tras `end_transaction
(rollback=False)` exitoso, `aplicar.py:222-225`). Si la verificacion detecta
discrepancia, `_error_offline` dice unicamente "El nombre y el numero ya estan
confirmados en TIA", lo que sugiere que lo offline **no** se aplico; en realidad
el import tambien se confirmo, con valores distintos de los pedidos.

Caso concreto: TIA normaliza el `Title` (por ejemplo, recorta espacios) → el
import hace commit OK → verificar falla → el operario cree que las propiedades
no llegaron y que el proyecto quedo "a medias", cuando estan confirmadas con
otro valor. `test_aplicar_offline_verifica_el_resultado` no comprueba esta parte
del mensaje.

**Correccion:** en el fallo de `verificar`, usar un mensaje propio que distinga
"las propiedades se importaron y confirmaron, pero TIA no trae lo pedido", en
vez de reutilizar `_error_offline` a ciegas.

### L5-3 `[RESUELTO]` `aplicar.py:203-205` — la limpieza de la carpeta de edicion es silenciosa
**Severidad: Media** — regla: limpieza de temporales del workdir.

Misma causa raiz que **L4-1**: la limpieza usa `_borrar` =
`shutil.rmtree(ignore_errors=True)` (`workdir.py:299-301`). En Windows un
fichero bloqueado se queda silenciosamente, y `importar_bloques` importa la
carpeta raiz entera de forma recursiva (`tia_ops/importar.py:72`,
`import_root_directory` sin destino).

Consecuencia aqui: un `.s7dcl` viejo de una ejecucion anterior —por ejemplo,
editado en disco con un import anterior que hizo rollback— se reimporta,
aplicando ediciones de cabecera a bloques que el operario **no** selecciono en
esta ejecucion. El docstring de `limpiar_edicion` (`workdir.py:249-251`) promete
justo que eso no puede pasar; el test `test_aplicar_offline_solo_importa_la_
ultima_edicion` solo cubre el camino en que el `rmtree` tiene exito.

**Correccion:** propagar el fallo del `rmtree` (o comprobar que la carpeta quedo
vacia) y lanzar `OperacionError` si no. Es la misma correccion que L4-1.

**Resuelto (P4-A) por efecto del fix de L4-1 (bloque P1):** `_borrar` ya no usa
`ignore_errors=True`: el fallo del `rmtree` sale como `OperacionError` con el
motivo ("puede que un fichero este bloqueado"), y `limpiar_edicion` pasa por
ese mismo helper. Aqui no hizo falta codigo nuevo.

### L5-4 `[RESUELTO]` `aplicar.py:222-225` — el fallo del import no lleva el contexto de lo ya confirmado
**Severidad: Baja** — regla: el resultado debe decir que transacciones se
confirmaron.

El fallo del paso `importar` es el unico de la fase offline que **no** lleva la
nota "El nombre y el numero ya estan confirmados en TIA" que `_error_offline`
anade a compilar (239), exportar (280) y editar (315).

Caso concreto: la importacion falla → el operario ve solo "No se pudo importar...
[Rollback ejecutado.]" y puede creer que el trabajo no cambio nada en TIA,
cuando el rename y el numero de la transaccion online si quedaron confirmados.
El test de mensaje (`test_aplicar_offline_compilacion_fallida_aborta`) cubre
solo el caso de compilar.

**Correccion:** anadir al error de `importar` la misma nota de estado.

### L5-5 `[RESUELTO]` `aplicar.py:152-153` — un cambio vacio termina "ok" sin hacer nada
**Severidad: Baja** — regla: validacion de entrada.

`_validar` rechaza `cambios={}`, pero no los props internos vacios.

Caso concreto: `{"cambios": {"DB10": {}}}` pasa la ruta (`rutas/plc.py:100-103`
solo comprueba que sea un dict no vacio) y el FB: tras separar `online` y
`offline` (lineas 86-87) ambos quedan vacios, `con_online` y `con_offline` son
`False`, no se encola ninguna transaccion y el trabajo termina **ok** sin
aplicar nada ("0 bloques confirmados"). Un no-op con estado `ok` engaña a la SPA.

**Correccion:** tras separar `online`/`offline`, lanzar `OperacionError` si
`not con_online and not con_offline`.

### L5-6 `[RESUELTO]` `preparar.py:70-78` — se ignoran los bloques omitidos en la exportacion
**Severidad: Baja** — regla: DRY / el resultado debe reflejar lo exporting.

El resultado de `exportar_bloques` se ignora y el `detail` dice
`len(nombres)` "bloques exportados". `aplicar.py:281-284` si usa
`resultado["omitidos"]`.

Caso concreto: `nombres=["DB10","DB404"]` con DB404 inexistente en el PLC →
`leer_bloques` lo salta en silencio (`tia_ops/bloques.py:151-155`) → el detail
dice "2 bloques exportados" (falso) y el resultado no avisa de que un bloque
seleccionado desaparecio.

**Correccion:** usar `resultado["omitidos"]` en el `detail` o como aviso del paso.

### Verificado y correcto (sin hallazgos)

- `nucleo/web/app.py`: la suscripcion al bus se abre en la llamada a
  `stream_eventos` (no durante la iteracion); la cola por suscriptor esta
  acotada con descarte que nunca expulsa `job`/`tia`, luego un cliente lento no
  bloquea ni al publicador ni a otros clientes; el replay del ultimo
  `progress`, `tia` y `job` al suscribirse esta implementado y testeado; el
  chequeo de `Host`/`Origin` usa listas fijas, no derivadas de la cabecera
  `Host` (cubre DNS rebinding); el path traversal de `servir_spa` esta cubierto
  por `resolve()` y el chequeo de `parents`; los cuatro tipos de evento y el
  keep-alive como comentario SSE estan bien.
- `nucleo/web/rutas/catalogo.py`: es data-driven; el catalogo lo compone
  `main._montar_areas` desde `AREAS` (`main.py:201-208`) y la ruta solo lo
  sirve. El caso sin catalogo devuelve `{}` y esta testeado; un GET de solo
  lectura no requiere validacion de entrada.

## Lote 6 - Rutas Flask del nucleo

Ficheros: `nucleo/web/rutas/conexion.py`, `nucleo/web/rutas/config.py`,
`nucleo/web/rutas/plc.py`, `nucleo/web/rutas/sesion.py`. Es la frontera de
entrada: todo lo que entra por aqui puede acabar tocando TIA.

### L6-1 `[RESUELTO]` `plc.py:49-50, 87-88` — un cuerpo JSON que no es objeto da 500 en vez de 400
**Severidad: Media** — regla: contrato de codigos (400 entrada invalida, 500
error interno).

`datos = request.get_json(silent=True) or {}` y luego `datos.get(...)`: si el
cuerpo es una lista, `datos` es la lista y `.get` no existe.

Caso concreto: `POST /api/v1/tia/plcs/seleccionar` con `Origin` correcto y body
`[1,2,3]` → `AttributeError` → handler 500 de `app.py:345-347` → `500
{"error": "Error interno."}`. Lo mismo en `preparar` (`datos.get("bloques")`) y en
`editar` (`datos.get("cambios")`). Un body `"texto"` o `5` hace lo mismo.

**Correccion:** un helper unico que devuelva el cuerpo y lance
`HTTPError(..., 400)` si no es `dict`, reutilizado en las tres rutas. El patron
`get_json(silent=True) or {}` se repite ademas en
`areas/alimentacion/rutas.py:393,405,425`.

### L6-2 `[RESUELTO]` `plc.py:88` — `bloques` se itera sin comprobar que es una lista
**Severidad: Media** — regla: validacion del tipo del dato.

`nombres = [str(nombre) for nombre in (datos.get("bloques") or [])]` itera una
**cadena** caracter a caracter.

Caso concreto: `{"bloques": "OB1_MAIN"}` → `["O","B","1","_","M","A","I","N"]`
→ pasa el `if not nombres` → 202 → `leer_bloques` se salta en silencio los
bloques inexistentes (`tia_ops/bloques.py:144`, `152-155`) → el trabajo **termina
OK con `bloques: []`**: el operario recibe un editor vacio sin ningun error por
SSE. Un dict (`{"bloques": {"OB1": true}}`) itera claves.

**Correccion:** `if not isinstance(bloques, list) or not bloques or not
all(isinstance(n, str) and n.strip() for n in bloques): 400`.

### L6-3 `[RESUELTO]` `plc.py:81, 91, 98` — el parametro de ruta `<plc>` no se valida
**Severidad: Media** — regla: validacion de parametros de ruta / DRY.

La validacion **ya existe** en `seleccionar` (`plc.py:59-61`, con test
`test_seleccionar_plc_desconocido_responde_400`), pero las tres rutas con
`<plc>` en la URL no la aplican: el nombre viaja crudo hasta `buscar_plc` en TIA.

Caso concreto: `POST /api/v1/tia/plcs/PLC-inventado/escanear` → 202 → el
trabajo falla despues por SSE con error de TIA. El patron "202 y luego error
por SSE" solo es valido cuando la validacion no puede hacerse antes; aqui puede:
la lista vive en `sesion.plcs`, que es sincrono.

Este hallazgo **amplia L4-2** (misma familia: la ruta `escanear` no valida el
PLC; aqui se ve que faltan tres rutas mas).

**Correccion:** extraer el chequeo de `seleccionar` (59-61) a un helper y
aplicarlo a `escanear_plc`, `preparar_bloques` y `editar_bloques` cuando la
lista no este vacia.

### L6-4 `[RESUELTO]` `plc.py:63-70` — check-then-act en `seleccionar` entre dos locks
**Severidad: Baja** — regla: concurrencia.

`escaneo_fresco(plc)` (63) y `seleccionar(plc)` (66/70) no son atomicos frente
a las escrituras del hilo de TIA (`perder_tia` al desconectar).

Caso concreto: el operario selecciona el PLC B en el instante en que TIA pierde
el portal → `perder_tia` vacia plcs y escaneos entre las lineas 63 y 70 → la
respuesta es 200/202 y `sesion.seleccionado == "B"` con la sesion vacia: la SPA
se hidrata con una seleccion inexistente. Impacto cosmetico (se corrige en el
siguiente GET).

**Correccion:** un metodo unico de `Sesion` que haga chequeo y seleccion bajo un
solo lock, o documentar la ventana como aceptada.

### L6-5 `[RESUELTO]` `plc.py:135-144` y `sesion.py:35-44` — `_sesion()` duplicado literalmente
**Severidad: Baja** — regla: DRY (la norma 3 del repo prohibe copiar logica ya
existente).

`_sesion()` es copia literal, cuerpo y docstring incluidos, en los dos
blueprints. `web/app.py` ya tiene el patron para el mismo caso (`servicio()` en
la linea 89, `bus()` en la 101).

**Correccion:** mover `_sesion()` a `nucleo/web/app.py` junto a `servicio()` y
`bus()`, e importarla desde los dos routers.

### L6-6 `[RESUELTO]` `sesion.py:26-31` — el snapshot de hidratacion no es atomico
**Severidad: Baja** — regla: el estado que devuelve la ruta debe ser coherente.

Cada lectura esta lockeada por separado (`sesion.estado()` 26,
`servicio().estado()` 27, `datos_area()` 29) pero el conjunto no.

Caso concreto: `perder_tia()` del hilo de TIA entre la linea 26 y el bucle 28-31
→ la respuesta lleva `plc_seleccionado: "ZC_PLC_A"` con su `escaneo` **junto
a** `areas` ya vaciadas por la desconexion: un estado mixto que no existio
nunca. Impacto: SPA incoherente hasta el siguiente GET (monousuario, ventana
minima).

**Correccion:** un snapshot unico bajo `Sesion._lock` (por ejemplo
`estado_completo()` que incluya `datos_area`), o aceptar y documentar la ventana.

### Verificado y correcto (sin hallazgos)

- `nucleo/web/rutas/conexion.py` y `nucleo/web/rutas/config.py`: sin hallazgos.
- El chequeo de `Origin`/`Host` es global (`app.py:301-312`, `before_request`) y
  cubre todas las POST de todos los blueprints, incluida una ruta nueva de
  prueba (`test_una_ruta_post_nueva_rechaza_un_origen_ajeno`): sin agujeros.
- Ninguna ruta toca `job.tia.portal`: todo viaja encolado (`lanzar`) o es
  lectura cacheada (`servicio.estado()`, documentado thread-safe en
  `servicio.py:452-456`).
- `Number` se rechaza con 400 antes de encolar: `True`, `""`, `None`, `"abc"` y
  los floats (test parametrizado
  `test_editar_con_numero_invalido_responde_400_sin_encolar`). Coherente con el
  frontend.
- El 200 con `escaneo` en el body de `seleccionar` es una excepcion deliberada
  y testeada (no hay trabajo que encolar cuando el escaneo fresco vale): no
  viola el "resultado por SSE".
- Sin codigo muerto: los cinco `registrar()` se llaman en `main.py:155-159`;
  `CLAVE_ESTADO_CONFIG` se consume en `main.py:147-152,280,290,299`.
- Sin importaciones invertidas: ninguna de las cuatro rutas importa `areas`,
  `tia_ops` (solo `validar_numero` de `tia_ops.bloques`, capa permitida
  nucleo→tia_ops) ni `simatic`.

### Nota de consolidacion

El hallazgo **L6-1 (validacion de `Name` y de las propiedades offline)** ya fue
registrado como **L5-1**, que es el mismo defecto visto desde la capa de la
ruta. No se cuenta dos veces: la correccion es un unico guard en
`cambiar_propiedad` / `editar_propiedades` (la ultima frontera antes de
escribir), mas el 400 correspondiente en la ruta.

## Lote 7 - TIA Openness ops 1/2

Ficheros: `tia_ops/_resolver.py`, `tia_ops/proyecto.py`, `tia_ops/bloques.py`,
`tia_ops/tablas.py`.

### L7-1 `[RESUELTO]` `_resolver.py:15` y `proyecto.py:19` — `tia_ops` importa del nucleo
**Severidad: Media** — regla: separacion de capas (la direccion declarada es
`nucleo/` -> `tia_ops/`).

`tia_ops/_resolver.py:15` y `tia_ops/proyecto.py:19` importan
`zc_suite.nucleo.tia.transaccion` (para `proyecto_activo`): la capa del SDK
depende del nucleo, al reves de lo declarado.

`tests/test_fronteras.py` no lo pilla: solo prohibe `tia_ops -> areas` (linea
167) y `simatic -> nucleo` (linea 155), pero no `tia_ops -> nucleo`. El coste es
real: `tests/tia_ops/test_resolver.py:8` tiene que importar `SinProyectoError`
del nucleo para probar `tia_ops`.

**Correccion:** mover `proyecto_activo` (15 lineas, solo usa `portal`) a
`tia_ops/_resolver.py` y que `nucleo/tia/transaccion.py` lo importe de ahi
(direccion declarada). No hay ciclo: el nucleo ya puede importar `tia_ops`.

**Estado: resuelto (P4-A, `c755cb3`).** Se hizo con su propia entrega:
`proyecto_activo` vive en `tia_ops/_resolver.py` y lanza `OperacionError`
(ese modulo ya lo importaba); `nucleo/tia/transaccion.py` lo importa de alli y
lo traduce a `SinProyectoError` en el borde de la transaccion — el contrato
del nucleo no cambia. El smoke de exportar importa el helper de `tia_ops`.
`SinProyectoError` se queda en el nucleo: el resumen del bloque P4 propuso
moverlo a `zc_suite.errores`, pero dejaria de colgar de `TIAError`. La
comprobacion `tia_ops -> nucleo` esta en
`tests/test_fronteras.py::test_tia_ops_no_importa_nucleo`.

### L7-2 `[RESUELTO]` `bloques.py:218-219` — `validar_numero` acepta enteros negativos
**Severidad: Baja** — regla: validacion de entrada.

El mensaje de error del propio helper anuncia "Debe ser un numero entero (0,
1, 2, ...)", pero la rama `if isinstance(valor, int) ... return valor` no
comprueba el signo.

Caso concreto: `cambiar_propiedad(portal, plc, "DB10", "Number", -5)` pasa la
validacion y llega a `set_property`; la unica barrera queda en TIA. El test
parametrizado (`tests/tia_ops/test_bloques.py:540`) no incluye negativos.

**Correccion:** rechazar `< 0` con el mismo `OperacionError`.

### L7-3 `[RESUELTO]` `bloques.py:362-374`, `proyecto.py:90-98`, `tablas.py:40-49` — helpers duplicados
**Severidad: Baja** — regla: DRY.

`_propiedad` es identica en `bloques.py:362` y `proyecto.py:90` (mismo `getattr`
+ `try/except -> None`). `_ruta_corta` (en `bloques.py:456`) es identica a
`_ruta` (en `tablas.py:40`).

**Correccion:** mover ambos helpers a `_resolver.py`, que los dos modulos ya
importan.

### L7-4 `[RESUELTO]` `_resolver.py:93-109` — `buscar_bloque` no valida el nombre vacio
**Severidad: Baja** — regla: validacion de entrada.

Sus hermanos si validan: `buscar_plc` (`_resolver.py:26`) y `buscar_tabla_tags`
(`_resolver.py:43`), ambos con test (`test_resolver.py:71-75,111-113`).
`buscar_bloque` no.

Caso concreto: `cambiar_propiedad(portal, plc, "", "Name", "X")` recorre todos
los bloques y falla con "No se encontro el bloque '' en el PLC." (mensaje
confuso tras un escaneo O(n) entero); y si TIA expusiera algun bloque con
nombre vacio, `nombre_bloque` devolveria `""` -> match -> se operaria sobre el.

**Correccion:** el mismo `if not nombre: raise OperacionError(...)` que los
hermanos.

### L7-5 `[RESUELTO]` `proyecto.py:23-41` — `abrir_proyecto` sin llamador en produccion
**Severidad: Baja** — regla: codigo muerto.

`rg` sobre todo el repo: el unico llamador son los tests
(`tests/tia_ops/test_proyecto.py:65,75,82,91`); ninguna ruta HTTP ni smoke lo
llama. La cabecera del propio modulo menciona `close_project` como "no tiene
ningun llamador" motivo para no portarlo, pero `abrir_proyecto` esta en la misma
situacion y se testea como si fuera viva.

Extra latente: la linea 40, `portal.open_project(...)` sin conversion de
errores: un fallo .NET (version incompatible, proyecto ya abierto) escapa como
excepcion cruda en vez de `TIAError`, contra "los errores de TIA cuelgan de
`TIAError`".

**Correccion:** cablear una ruta o eliminar. Si se queda, envolver
`open_project` en `try/except` -> `TIAError`.

**Estado (P4-B): el fallo de TIA ya se tipa; el borrado queda para el
operario.** `abrir_proyecto` envuelve `open_project` y relanza
`OperacionError`, asi que un fallo .NET (version incompatible, proyecto
ya abierto) no sale crudo. Si la funcion se queda, el contrato de TIA
quedaria mejor con `TIAError` en vez de `OperacionError`: `TIAError` cuelga
de `ZCError`, asi que el cambio es compatible con quien la llama.
Cablear una ruta o borrar la funcion es decision del operario: es una
operacion del SDK, no codigo muerto por descuido.

### Verificado y correcto (sin hallazgos)

- El patron `set_property` -> comprobar codigo de retorno -> re-leer con
  `get_property` y comparar existe en `cambiar_propiedad:270-282`: es el
  antidoto exacto al fallo silencioso de Pythonnet/V21, con test
  (`test_cambiar_propiedad_detecta_el_fallo_silencioso`).
- Las funciones publicas devuelven solo primitivos (tests
  `test_lo_publico_devuelve_solo_primitivos` en ambos modulos).
- `buscar_plc` valida la existencia del PLC antes de operar en todos los
  escaneos.
- Los `except Exception -> None` de lectura de nombres y propiedades son
  tolerancia documentada y cubierta por tests
  (`test_una_propiedad_que_falla_no_tumba_el_escaneo`,
  `test_buscar_plc_tolera_un_nombre_ilegible`).
- Sin concatenacion de rutas ni encoding inseguro en estos cuatro ficheros.

### Nota de consolidacion

El hallazgo **L7-1 de validacion de `Name`** (la frontera del SDK,
`bloques.py:264-270`) es el mismo defecto que **L5-1** y **L6-1**. Se cuenta
una sola vez: la correccion es un guard en `cambiar_propiedad` (la ultima
frontera antes de escribir) mas el 400 en la ruta.

## Lote 8 - TIA Openness ops 2/2

Ficheros: `tia_ops/constantes.py`, `tia_ops/compilar.py`, `tia_ops/exportar.py`,
`tia_ops/importar.py`.

### L8-1 `[RESUELTO]` `constantes.py:48` y `constantes.py:159` — la lectura de `Name` no tolera `UnicodeDecodeError`
**Severidad: Media** — regla: manejo de errores del SDK / consistencia con el
propio paquete.

El resto del paquete si tolera ese fallo, porque es real en este SDK:
`_resolver.py:57-62,67-72,81-89` capturan `UnicodeDecodeError` y devuelven
`None` ("porque es real en este SDK"), con test en
`tests/tia_ops/test_exportar.py:282`. `constantes.py` lee
`get_property(name="Name")` en crudo, en dos sitios: la comprehension de
`leer_constantes` (48) y la comparacion de `_buscar_constante` (159).

Caso concreto: una sola constante con un nombre indescodificable tumba
`leer_constantes`, `cambiar_valor` y `renombrar` enteros con un
`UnicodeDecodeError` sin tipar: no es `ZCError`, luego sale como traceback de
fallo inesperado en vez de warning sin traceback.

**Correccion:** leer `Name` dentro de `try/except UnicodeDecodeError`; saltar
la constante en `leer_constantes` y tratarla como no encontrada en
`_buscar_constante`.

### L8-2 `[RESUELTO]` `compilar.py:73-85`, consumidas en `compilar.py:126` — la lectura del resultado falla en abierto
**Severidad: Media** — regla: manejo de errores del SDK.

`leer_resultado` traga cualquier excepcion de `get_errors()` y
`get_result_state()` y devuelve `[]`/`None`. Si TIA lanza al leer los mensajes
(por ejemplo un `UnicodeDecodeError` en el nombre de un bloque), `compilar_plc`
calcula `tiene_errores = bool([]) or bool(None)` → **falso "sin errores" sobre
una compilacion fallida**.

A diferencia de `compilar_bloques`, `compilar_plc` no tiene el respaldo de
`is_consistent()`: es un fail-open sin red.

Impacto acotado: `compilar_plc` solo se llama en `scripts/smoke/compilar.py:90`
(no hay llamador de produccion).

**Correccion:** que `_lista` y `get_result_state` propaguen la excepcion, o que
`compilar_plc` trate el fallo de lectura como error o estado desconocido.

### L8-3 `[RESUELTO]` `constantes.py:149` — `get_user_constants()` sin la guarda `or []`
**Severidad: Baja** — regla: consistencia con las guardas del propio paquete.

`list(buscar_tabla_tags(...).get_user_constants())` no lleva el `or []` que si
usan `_resolver.py:119` y `:123` (el SDK puede devolver `None` en colecciones
vacias).

Caso concreto: tabla de constantes vacia donde el wrapper devuelve `None` →
`TypeError: 'NoneType' is not iterable`, sin tipar.

**Correccion:** `list(...get_user_constants() or [])`.

### L8-4 `[RESUELTO]` `compilar.py:173` y `exportar.py:116` — `get_program_blocks()` en crudo
**Severidad: Baja** — regla: DRY / robustez.

Ambos recorren `objetivo.get_program_blocks()` en vez de reutilizar
`_resolver.bloques_del_plc()` (`_resolver.py:112-119`), que ya existe para
justo esto y trae la guarda `or []`.

Caso concreto: si el SDK devuelve `None` en un PLC sin bloques,
`bloques_del_plc` sobreviviría y estos dos bucles reventarían con
`TypeError`.

**Correccion:** `for bloque in bloques_del_plc(objetivo):` en ambos sitios.

### L8-5 `[RESUELTO]` `exportar.py:227-231` — `_filtro` acepta una whitelist que se vacia
**Severidad: Baja** — regla: validacion de entrada.

`_filtro` no distingue "sin filtro" (`None`) de "filtro que no deja nada":
`nombres=[]` o `[""]` → `pedidos=set()` → no se exporta nada, `cantidad=0`,
`omitidos=[]`, sin error ni aviso: un no-op silencioso.

Inconsistente con `compilar_bloques` (`compilar.py:163-167`), que si lanza
`OperacionError` con la lista vacia. Los llamadores actuales lo guardan
(`preparar.py:47-48`, `aplicar.py:152-153`), asi que el riesgo es de API, no de
ejecucion actual.

**Correccion:** lanzar `OperacionError` si la whitelist no vacia queda en
conjunto vacio.

### L8-6 `[RESUELTO]` `importar.py:78` — el log dice "bloques" y cuenta ficheros
**Severidad: Baja** — regla: el mensaje al operario debe ser honesto.

`logger.info("Importados %d bloques desde '%s'.", len(rutas), carpeta)` cuenta
**ficheros**. SimaticSD exporta dos ficheros por bloque (`.s7dcl` + `.s7res`,
`exportar.py:35-36`).

Caso concreto: importar 10 bloques desde `editor.edicion` (`aplicar.py:224`)
registra "Importados 20 bloques" al operario. El campo `num_ficheros` del
resultado si es honesto.

**Correccion:** decir "ficheros" en el mensaje.

### L8-7 `[RESUELTO]` `importar.py:134-147` — no se comprueba que la carpeta de origen no este vacia
**Severidad: Baja** — regla: validacion de entrada.

`_preparar_origen` comprueba que la carpeta existe (143) pero no que tenga
ficheros. Con origen vacio se invoca a TIA con un `import_root_directory` vacio
y el resultado se reporta como exito con `num_ficheros=0` (comportamiento de TIA
con raiz vacia sin documentar en `docs/TIA_OPENNESS.md`).
`tests/tia_ops/test_importar.py:185-193` documenta la entrada vacia pero no
afirma que se llama a TIA. Los llamadores actuales lo guardan
(`dispositivos/sincronizar.py:354`).

**Correccion:** decidir y documentar el contrato: lanzar si no hay ficheros, o
atajo sin llamada a TIA.

### Verificado y correcto (sin hallazgos)

- Sin path traversal: por HTTP solo llegan `plc`, `nombres` y `cambios`
  (`nucleo/web/rutas/plc.py:51-132`); `destino` y `origen` son siempre workdirs
  calculados en servidor (`.build_cache/...`, `workdir.py`).
- Encoding: `exportar.py` e `importar.py` no escriben contenido de fichero (lo
  escribe el wrapper del SDK); la regla `utf-8-sig` + CRLF aplica a `simatic/`,
  fuera del lote.
- `import_blocks` sin `target_folder_path` cuando va vacio se respeta en las dos
  ramas (`importar.py:66-72`).
- `compilar_plc` y `leer_constantes` no tienen llamador de produccion pero si
  smoke (`scripts/smoke/compilar.py:90`, `scripts/smoke/constantes.py:108`).

### Nota de consolidacion

El hallazgo transversal **L8-1 (`tia_ops` importa del nucleo)** es el mismo que
**L7-1**. El impacto es mayor de lo que parece: los cuatro ficheros del lote
alcanzan el nucleo a traves de `buscar_plc` (`constantes.py:148`,
`compilar.py:116`, `exportar.py:111`, `importar.py:56`), de modo que importar
`zc_suite.tia_ops.exportar` arrastra `nucleo.tia.transaccion` →
`nucleo.tia.job` → `nucleo.tia.eventos`, y `SinProyectoError` (tipo del nucleo)
escapa de `tia_ops`. La correccion es la de L7-1 (mover `proyecto_activo` y
`SinProyectoError` al lado de `zc_suite.errores`), mas anadir la comprobacion
`tia_ops -> nucleo` a `tests/test_fronteras.py`, que hoy solo prohibe
`tia_ops -> areas` (linea 167).

Ademas, el hallazgo **L8-6 (`preparar.py` ignora `omitidos`)** ya fue registrado
como **L5-6**; no se cuenta dos veces.

## Lote 9 - Simatic ML (XML de bloques)

Ficheros: `simatic/ml/constantes_modificador.py`, `simatic/ml/constantes_parser.py`,
`simatic/ml/rutas_xml.py`.

### L9-1 `[RESUELTO]` `constantes_modificador.py:579-589` — al anadir sobre una tabla vacia, la constante queda fuera de la tabla
**Severidad: Alta** — regla: fidelidad al esquema SimaticML (el propio docstring
de las lineas 88-95 define la estructura canonica: `PlcUserConstant` dentro del
`ObjectList` de la `PlcTagTable`).

`_anadir_despues_de_la_ultima` busca `consts = self._root.findall(f".//{USER_CONSTANT_TAG}")`;
si no hay ninguna, `last is None` y cae en `self._root.append(new_const)`: el
`PlcUserConstant` queda **hijo directo de `<Document>`**, fuera de
`<SW.Tags.PlcTagTable><ObjectList>`.

Salida real obtenida al reproducirlo:
`<Document>…</SW.Tags.PlcTagTable><SW.Tags.PlcUserConstant ID="1">…ENT_002…</Document>`.

El flujo que lo dispara esta documentado en
`areas/alimentacion/entidades/sincronizacion.py:234-269` ("El orden es borrar,
anadir y luego comentar"): si se borran todas las constantes de una tabla y
luego se anade una, la nueva queda colgando de la raiz. TIA V21 rechazaria ese
XML, con el mismo patron que el bug ya conocido del `Comment` fuera del
`ObjectList` (docstring 448-452).

El test que cubre el flujo (`tests/simatic/ml/test_constantes_modificador_plantilla.py:36-52`)
pasa porque solo comprueba `"<Name>ENT_002</Name>" in xml`, no la posicion.

La plantilla que lo resolveria ya existe: `self._plantilla` se guarda al cargar
(linea 63) precisamente para "un alta sobre una tabla vacia no se pierde", pero
`_anadir_despues_de_la_ultima` no la usa.

**Correccion:** guardar al cargar el padre de la primera constante (por ejemplo
`self._parente_constantes`) e insertar ahi, en vez de en la raiz, cuando no
haya constantes actuales.

### L9-2 `[RESUELTO]` `constantes_modificador.py:558, 571, 574` — segmentos con y sin namespace mezclados
**Severidad: Media** — regla: consistencia con el diseno `{*}` de
`rutas_xml.py:4-6` ("evita hardcodear el namespace… que cambia entre versiones
de TIA Portal").

Se mezclan segmentos cualificados y sin cualificar:
`mlt.find(f"{OBJECT_LIST_TAG}/MultilingualTextItem")` (558),
`mlti.find(f"AttributeList/{TEXT_TAG}")` (571) y `mlti.find("AttributeList")`
(574). Un segmento sin comodino solo matchea tags **sin** namespace.

Caso concreto, reproducido: con un XML que declare `xmlns="http://..."` y un
comment existente, la rama de reutilizacion no encuentra el
`MultilingualTextItem` existente y crea un `ObjectList`/`MultilingualTextItem`
nuevo dentro del mismo `MultilingualText` → salida con DOS items (uno con el
texto viejo, otro con el nuevo).

Hoy TIA exporta plano (docstring en
`tests/simatic/ml/test_constantes_modificador_comentario.py:9` y los fixtures),
asi que es riesgo latente de cambio de version, pero es justo lo que el `{*}`
dice proteger.

**Correccion:** cualificar todos los segmentos
(`f"{OBJECT_LIST_TAG}/{MULTI_LINGUAL_TEXT_ITEM}"`,
`f"{*_AL}AttributeList/{TEXT_TAG}"`), anadiendo las constantes que falten a
`rutas_xml.py`.

### L9-3 `[RESUELTO]` `constantes_modificador.py:50, 57` — excepciones crudas en vez de `OperacionError`
**Severidad: Media** — regla: "fallos esperados = subclases de `ZCError` (warning,
sin traceback)".

`FileNotFoundError` (50) y el `ParseError`/`OSError` de `ET.parse` (57) escapan
sin tipar. Precedente interno: `simatic/sd/propiedades.py:35,116` si lanza
`OperacionError` (importar `zc_suite.errores` no rompe
`tests/test_fronteras.py:155`, que solo prohibe `nucleo.tia` y `tia_ops`).

Caso concreto: un export de TIA truncado durante el sync → `ParseError` crudo
sale de `ModificadorConstantesUsuario(ruta)` en
`dispositivos/sincronizacion.py:184` y `entidades/sincronizacion.py:240`
(ninguno lo captura) → `nucleo/tia/job.py:211` lo clasifica como ERROR con
traceback, cuando los paths de diff lo tratan como fallo esperado con warning
(`dispositivos/diferencias.py:28-33`, `entidades/diferencias.py:164-168`).

**Correccion:** envolver el parse:
`try: self._tree = ET.parse(...) except (OSError, ET.ParseError) as exc: raise OperacionError(f"XML ilegible '{self._path.name}': {exc}") from exc`.

### L9-4 `[RESUELTO]` `constantes_modificador.py:76` — al guardar no se registran los namespaces
**Severidad: Baja** — regla: la escritura debe preservar el formato del
original.

Con namespace, `guardar` reescribe todo con prefijos `ns0:`:
`<?xml …?><ns0:Document xmlns:ns0="…"><ns0:Item …/>…`.

La lectura es namespace-agnostica, la escritura no. La equivalencia semantica
del XML se preserva; no hay evidencia en el repo de que TIA lo rechace (y hoy
exporta plano), asi que el riesgo es latente.

**Correccion:** antes de escribir, `ET.register_namespace("", uri)` con el
namespace del root (o de cada namespace presente).

### L9-5 `[RESUELTO]` `constantes_modificador.py:77` — escritura no atomica
**Severidad: Baja** — regla: evitar estado corrupto.

`ruta_salida.write_bytes(...)` escribe directamente: si el proceso muere a
mitad, queda XML truncado en `modified/` y el import posterior falla sin causa
obvia. Ficheros pequenos y app de escritorio, luego el riesgo es bajo.

**Correccion:** escribir a `ruta_salida.with_suffix(".xml.tmp")` y hacer
`os.replace` al final.

### L9-6 `[RESUELTO]` `constantes_modificador.py:123, 162` — los dicts por `<Value>` pierden duplicados
**Severidad: Baja** — regla: el resultado no debe perder datos en silencio.

El propio parser advierte de que esto ocurre en datos reales
(`constantes_parser.py:26-30`: "dos dimension con value=25 perderia una
entrada").

Caso concreto: tabla con `ED_001=25` y `ED_002=25` →
`leer_constantes_con_valores()` devuelve una sola entrada → el diff
(`dispositivos/diferencias.py:34`) cuenta menos tags existentes de los que hay
y propone re-agregar; el modificador lo omite por nombre (224-230) y el
preview promete mas de lo que se escribe. El dominio actual (numero de
dispositivo unico) lo hace improbable, pero la API pierde datos en silencio.

**Correccion:** documentar la limitacion en el docstring, o incluir tambien el
nombre en la clave o en el valor devuelto.

### L9-7 `[RESUELTO]` `constantes_modificador.py:491` — el log del comentario siempre dice nombre vacio
**Severidad: Baja** — regla: mensajes utiles al operario.

`const.find(NAME_TAG)` busca solo hijos directos, pero `<Name>` esta dentro de
`<AttributeList>` (nieto): `name_el` es siempre `None` → el warning de las
lineas 500-503 imprime `constant '' no tenia <ObjectList>` sin identificar la
constante. Solo impacto en el log.

**Correccion:** `const.find(f".//{NAME_TAG}")`.

### L9-8 `[RESUELTO]` `constantes_modificador.py:109-124, 140-163, 170-177` y `constantes_parser.py:70-91` — recorrido Name/Value duplicado
**Severidad: Baja** — regla: DRY.

El mismo recorrido ("find `.//Name`, find `.//Value`, strip, chequeo de vacio,
`int()`") esta copiado con leves variantes en cuatro sitios. Ya han divergido:
el modificador no valida `int` en escritura mientras el lector si filtra.

**Correccion:** un iterador privado unico
`_constantes_leidas(root) -> Iterator[tuple[str, str]]` usado por los cuatro.

### L9-9 `[RESUELTO]` `constantes_parser.py:55, 58` — excepciones crudas documentadas como API
**Severidad: Baja** — regla: "fallos esperados = subclases de `ZCError`".

Misma regla que L9-3, con menos impacto: su unico llamador en backend
(`areas/alimentacion/diferencias.py:87-92`) ya envuelve en `try/except
Exception` → warning, luego hoy no sale ningun traceback. Lo inconsistente es el
contrato del modulo, no el runtime.

**Correccion:** envolver y relanzar `OperacionError`, como en
`sd/propiedades.py`.

### L9-10 `[RESUELTO]` `rutas_xml.py:25, 32, 12` — `COMMENT_TAG` sin ningun llamador
**Severidad: Baja** — regla: codigo muerto (YAGNI; el repo prohibe shims,
re-exports y alias).

`rg` de `COMMENT_TAG` sobre `backend/`, `tests/` y `scripts/`: solo aparece su
definicion, su entrada en `__all__` y la linea 12 del docstring.

**Correccion:** borrar la constante, su entrada en `__all__` y la linea 12 del
docstring.

### Verificado y correcto (sin hallazgos)

- Sin XXE: `ET.parse` usa expat; no hay `resolve_entities` ni DTD loader
  (grep negativo) y expat no resuelve entidades externas por defecto. Queda
  teoricamente la expansion de entidades internas ("billion laughs"), pero la
  entrada es un export de TIA en `.build_cache` (fichero local del propio
  operador). No requiere `defusedxml`.
- Codificacion: `guardar()` produce salida sin BOM, con declaracion
  `<?xml version='1.0' encoding='utf-8'?>`, todo CRLF y cero LF sueltos, lo que
  coincide byte a byte con los fixtures `expected/*.xml` y con la regla del repo
  (BOM solo para `.s7dcl`/`.s7res`). Una entrada con BOM la descarta expat y la
  salida queda sin BOM, correcto para XML. El `.replace(b"\n", b"\r\n")` (77) es
  seguro: ET escapa los saltos dentro de atributos.
- XPath: ninguna ruta se construye por concatenacion con datos del usuario; los
  nombres se asignan como texto de elemento (ET escapa `&`, `<`, `>`) y los
  atributos son fijos. Sin inyeccion.
- Capas: `simatic/ml/` no importa `nucleo`, `tia_ops` ni Flask (coherente con
  `tests/test_fronteras.py:155-164`).
- Type hints completos en las firmas de los tres ficheros.

## Lote 10 - Simatic SD (bloques texto/STL/SCL)

Ficheros: `simatic/sd/cabecera.py`, `simatic/sd/comentarios_array.py`,
`simatic/sd/mlc.py`, `simatic/sd/propiedades.py`.

### L10-1 `[RESUELTO]` `propiedades.py:85-87` con `propiedades.py:306` — un salto de linea en un valor rompe el `.s7dcl`
**Severidad: Alta** — regla: validacion de entradas / contrato del formato (un
atributo por linea).

`_escapar_valor` solo escapa `\` y `"`. Un valor con `\n` o `\r` pasa crudo a la
linea de cabecera.

Caso verificado ejecutando el codigo:
`editar_propiedades(carpeta, "DB2000_ED", {"Author": "a\rb"})` escribe
`S7_Author := "a<CR>b";`; al releer, el `\r` suelto parte la linea (universal
newlines) y `leer_propiedades` devuelve `Author: ''`; un segundo
`editar_propiedades` no encuentra la clave, `_insertar_cabecera` inserta otra
linea y quedan fragmentos basura en la cabecera → `.s7dcl` inservible para el
import.

Nadie valida antes: `_validar` de `aplicar.py:145-178` solo mira `Number`.
Extra en la misma entrada: `str(valor)` en la linea 306 convierte `None` en
`"None"` en silencio (mismo defecto que L5-1, aqui en la frontera offline).

En `.s7res` el `\n` de un Title/Comment produce YAML multi-linea; PyYAML lo
re-parsea (lo blinda `test_round_trip_yaml_de_textos_raros`), pero TIA no es
verificable offline.

**Correccion:** al inicio de `editar_propiedades`, rechazar con
`OperacionError` los valores que contengan `\r`, `\n` u otros caracteres de
control, y distinguir `None` del resto.

### L10-2 `[RESUELTO]` `comentarios_array.py:338-341` — la inyeccion usa `:= ()` tambien en arrays Simple
**Severidad: Alta** — regla: el SCL inyectado tiene que ser valido para el tipo
del array.

La inyeccion hardcodea `Nombre[X] := ();` **independientemente de `tipo_array`**.
Para arrays Simple (Bool/Int/Real) eso es SCL invalido: la documentacion de
Siemens V21 reserva `()` para la inicializacion de STRUCT/UDT, y el fixture
propio del repo lo confirma: `DB55100_CPR_ALM.s7dcl:17` exporta `ALM[0] :=
FALSE;` para `Array[0..3] of Bool`.

Caso concreto: sync de procesos con `proc_tipo_array("ALM") == "Simple"` y un
slot de ALM en el Excel que TIA aun no tiene → se inyecta `ALM[4] := ();` →
import/compilacion falla en TIA. `test_caso_a_inyecta_slot_simple_en_seccion_a`
recorre exactamente esta ruta pero solo asserta `5 in result.injected`, nunca
mira la linea inyectada.

Caveat: sin TIA en este entorno no se puede confirmar contra el compilador real.

Relacionado, fuera del lote: `dispositivos/sincronizar.py:673` pasa
`tipo_array="Simple"` a arrays que son UDT
(`ED : Array of _.UDT_ZC_DISP_ED`); funciona de coincidencia porque `[^;]+`
matchea `()`, pero la etiqueta del contrato esta mal.

**Correccion:** en CASO A con `tipo_array != "UDT"`, pedir el valor por defecto
al llamador o lanzar error tipado en vez de inyectar `()`.

### L10-3 `[RESUELTO]` `comentarios_array.py:475` — el YAML se parte en varias lineas sin `width`
**Severidad: Media** — regla: el `.s7res` debe quedar con una entrada por
linea.

`yaml.dump(datos_res, allow_unicode=True, sort_keys=False)` sin `width`: un
comentario de mas de 80 columnas con espacios se parte en una entrada YAML de
varias lineas (verificado: `"Comentario de dispositivo con palabras " * 5` →
3 lineas).

El propio repo documenta que eso rompe: `propiedades.py:101-103` fija
`width=10**6` con el comentario "el ancho por defecto de 80 partia los
comentarios largos y rompe la entrada", y existe
`test_comentario_largo_sigue_en_una_sola_linea` para `propiedades`, pero
**ningun test equivalente para `comentarios_array`**.

Caso concreto: comentario largo de dispositivo via sync
(`dispositivos/sincronizar.py:668`, `escribir_en_original=True`) → entrada
multi-linea en el `.s7res` que se importa a TIA.

**Correccion:** anadir `width=10**6`, o compartir el helper de `_escapar_yaml`.

### L10-4 `[RESUELTO]` `comentarios_array.py:343, 308-310, 544-546` — `ValueError` y excepciones crudas
**Severidad: Media** — regla: "fallos esperados = subclases de
`ZCError`/`OperacionError`".

`raise ValueError(...)` sin `END_DATA_BLOCK` (343): el test
`test_error_si_no_hay_end_data_block` (linea 294) asserta
`pytest.raises(ValueError)` → el test cristaliza la violacion del contrato.

Misma familia: la linea 310 deja escapar `yaml.YAMLError` de `safe_load`, y las
lineas 308-309 dejan escapar `FileNotFoundError`/`OSError` sin comprobar la
existencia (hoy los llamadores lo guarnecen:
`dispositivos/sincronizar.py` comprueba `is_file()`, procesos usa
`proc_localizar_db`).

**Correccion:** `raise OperacionError(...)` en los tres puntos, y actualizar el
test.

### L10-5 `[RESUELTO]` `propiedades.py:255` — el identificador se interpola en el regex sin `re.escape`
**Severidad: Baja** — regla: robustez.

`_reemplazar_res` interpola `{identificador}` en el regex **sin `re.escape`**,
mientras `_existe_en_res` (165) si lo escapa: inconsistencia objetiva.

Caso: un `.s7dcl` con `S7_BlockTitle := "MLC_a.b"` (fichero raro o corrupto)
hace que `MLC_a.b` actue como patron y reescriba la entrada `MLC_axb`
equivocada del `.s7res`.

**Correccion:** `re.escape(identificador)`.

### L10-6 `[RESUELTO]` `propiedades.py:351-353` — escritura no atomica del par `.s7dcl`/`.s7res`
**Severidad: Baja** — regla: evitar referencias colgantes.

Se escribe primero el `.s7dcl` y luego el `.s7res`, truncando en el sitio. Si
el segundo `write_text` falla (disco lleno, lock de antivirus en Windows) se
lanza `OperacionError`, pero el `.s7dcl` ya quedo apuntando a un MLC nuevo
inexistente en el `.s7res` (referencia colgante).

Mitigacion real: el workdir es desechable (se re-exporta en cada ejecucion y el
import no llega a ejecutarse).

**Correccion:** escribir ambos a temporal y `os.replace`, o el `.s7res` primero.

### L10-7 `[RESUELTO]` `comentarios_array.py:129` y `:559` — el campo `ResultadoArray.reused` nunca se asigna
**Severidad: Baja** — regla: codigo muerto.

Declarado y logueado (siempre 0), **nunca asignado**: `rg` sobre `backend/`,
`tests/` y `scripts/` no encuentra ningun llamador que lo lea o lo asserte.

**Correccion:** borrar el campo y su mencion en el log.

### L10-8 `[RESUELTO]` `comentarios_array.py:311-315` y `:544-546` — al reconstruir el `.s7res` se pierden los otros idiomas
**Severidad: Baja** — regla: el resultado no debe perder datos en silencio.

El `.s7res` se reconstruye desde `mapa_mlc`, que solo conserva `id` + `es-ES`:
al re-dumplear se **pierden entradas en otros idiomas** (en-US/de-DE) y entradas
no-MLC de `MultiLingualTexts`.

Con los fixtures actuales no hay perdida (los 11 `.s7res` reales son solo es-ES
y solo `MLC_`), pero el formato si admite otros idiomas
(`test_cabecera.py:15-21` usa `en-US`).

**Correccion:** preservar las entradas originales del YAML y mutar solo el
campo `es-ES`.

### L10-9 `[RESUELTO]` `comentarios_array.py:473-478` — escritura no atomica del par
**Severidad: Baja** — regla: evitar estado medio sincronizado.

Con `escribir_en_original=True` el sync hace 6 llamadas consecutivas sobre el
mismo par: una muerte del proceso a mitad deja ficheros medio sincronizados.
Mitigacion: el siguiente sync re-exporta desde TIA y se cura solo.

**Correccion:** temporal + `os.replace`.

### L10-10 `[RESUELTO]` `cabecera.py:60-64` y `:88-92` — solo se captura `OSError`, no `UnicodeDecodeError`
**Severidad: Baja** — regla: el docstring promete `{}` "si no se puede leer".

Un `.s7dcl` o `.s7res` con bytes no UTF-8 (por ejemplo latin-1) hace escapar
`UnicodeDecodeError` de `leer_cabecera` y `textos_mlc`. Como
`preparar.py:81` usa `titulo_y_comentario` dentro del job, un fichero raro tumba
el trabajo entero con error no tipado en vez de degradar.

**Correccion:** anadir `UnicodeDecodeError` a los `except` (devolver `{}` como
promete el docstring).

### L10-11 `[RESUELTO]` `cabecera.py:65-72` — `inicio` se calcula sobre `ventana` y se usa sobre `datos`
**Severidad: Baja** — regla: coherencia de indices.

`inicio` se calcula sobre `ventana` (`splitlines()` + `join("\n")`, que elimina
cada `\r`) pero se usa sobre `datos` (CRLF). Los fixtures prueban que la
cabecera no siempre esta en la linea 1 (UDT exporta `TYPE\r\n{...}`), asi que
`cuerpo = datos[inicio+1:fin]` arranca k caracteres antes de lo debido.

Hoy es inofensivo (verificado: `leer_cabecera` da el resultado correcto en el
fixture UDT porque las lineas previas no contienen asignaciones), pero
cualquier `X := "y"` o `}` antes del bloque romperia el parseo.

**Correccion:** calcular `inicio`/`fin` directamente sobre `datos` (ventana por
conteo de lineas, sin re-join).

### L10-12 `[RESUELTO]` `cabecera.py:76-103` y `cabecera.py:126-132` — logica duplicada y codificacion divergente
**Severidad: Media** — regla: DRY / convencion de codificacion del repo.

`textos_mlc` (`cabecera.py:76-103`) duplica `mlc.py:97-155` (`mapa_mlc`): mismo
parseo de `MultiLingualTexts` con la misma cadena de fallback es-ES/en-US/de-DE,
pero con manejo de errores distinto. `_texto` (`cabecera.py:126-132`) duplica
`propiedades.py:359-368`.

Las constantes de codificacion estan en triplicado y divergentes:
`SD_ENCODING`/`SD_NEWLINE` (`comentarios_array.py:83-87`) vs `CODIGO`/`SALTO`
(`propiedades.py:48-49`) vs `utf-8` a pelo (`cabecera.py:61,89`). La convencion
del repo es `utf-8-sig` obligatorio; `cabecera` se salva por
`lstrip("\ufeff")` y porque PyYAML tolera el BOM al inicio.

Dato adicional: el comentario de `propiedades.py:391-392` afirma que el BOM
"romperia la primera clave del YAML" en `textos_mlc` — **falso** (PyYAML lo
acepta), conviene corregirlo para no propagar el mito.

**Correccion:** que `textos_mlc` delegue en `mlc.mapa_mlc`, y llevar las
constantes de encoding a un unico sitio.

### Sin hallazgos

`backend/zc_suite/simatic/sd/mlc.py` — los tres exportados tienen llamadores
reales; el `RuntimeError` de `siguiente_id_mlc` es inalcanzable en la practica
(espacio de 16^5) y no constituye un caso concreto.

## Lote 11 - Area alimentacion (base y rutas)

Ficheros: `areas/alimentacion/config.py`, `areas/alimentacion/diferencias.py`,
`areas/alimentacion/sincronizacion_comun.py`, `areas/alimentacion/rutas.py`.

### L11-1 `[RESUELTO]` `rutas.py:408-409` — `isdigit()` acepta digitos unicode que `int()` no parsea
**Severidad: Media** — regla: validacion de entrada (400, no 500).

`_proc_uid()` usa `valor.isdigit()`, que es `True` para digitos unicode que
`int()` no parsea.

Caso concreto, ejecutado: POST con `{"proc_uid": "²"}` → `isdigit()` es `True`
→ `int("²")` lanza `ValueError` sin capturar → **500 "Error interno"** en vez de
400. Los tests solo cubren `["abc", [1], True, 0, -5, None]`
(`test_rutas.py:641,1285`).

**Correccion:** usar `isdecimal()` (falso para `"²"`, true para `"١٢٣"`, que si
parsea). Anadir `"²"` al parametrize del test.

### L11-2 `[RESUELTO]` `sincronizacion_comun.py:227-240` — `{"ok": False}` en la compilacion post-commit
**Severidad: Media** — regla: la norma 4 de `.operator-shared/operator.md` dice
que los fallos de compilacion o de sincronizacion lanzan excepciones tipadas
(subclases de `ZCError`), "nunca devuelven `{"ok": False}`".

`datos_compilacion` convierte el fallo del compilador y los errores de TIA en
`{"ok": False, ...}`.

**Conflicto de norma, decision pendiente (no un bug de codigo):** el modulo
documenta la desviacion a proposito, porque la compilacion va **despues** de la
transaccion confirmada (docstring 12-14 y `crear.py:531-533`): lanzar
excepcion perderia el sync ya aplicado. Ademas no es un `{"ok": False}` de
control de flujo, es la forma observable del resultado, y no es silencioso (log
a nivel error con `detalle`).

**Correccion propuesta:** actualizar la norma para exceptuar explicitamente la
compilacion post-commit, o elevarlo a `oracle`. No cambiar el codigo sin
decision.

**Decision (bloque P2): se mantiene la desviacion.** La compilacion va despues
de la transaccion ya confirmada; lanzar excepcion perderia el sync ya aplicado.
El `{"ok": False}` es la forma observable del resultado (no control de flujo) y
no es silencioso: se registra en el log con `detalle`. El codigo no cambia; la
norma 4 debe exceptuar la compilacion post-commit cuando se toque el doc.

### L11-3 `[RESUELTO]` `diferencias.py:83-92` con `diferencias.py:110-123` — "XML ausente" y "XML corrupto" se confunden
**Severidad: Baja** — regla: el operario tiene que saber la causa real.

`_leer_n_max_del_xml` convierte cualquier fallo en `xml_ausente=True`; el
mensaje de parseo (`error`) se calcula pero **se descarta** (solo llega a
`logger.error`).

Caso concreto: `0_Config_Dispositivos.xml` existe pero esta truncado → la
prevision avisa "La tabla de N_MAX ... no existe en TIA"
(`generar_prevision.py:170-173`), engañoso: el operario tiene que ir al log
para saber la causa. El comportamiento es seguro (no se propone ninguna
operacion).

**Correccion:** propagar el error de parseo (excepcion tipada o campo propio)
para que el FB distinga "corrupto" de "no existe".

### L11-4 `[RESUELTO]` `diferencias.py:117-121` con `generar_prevision.py:170-173` — dos afirmaciones contradictorias al operario
**Severidad: Baja** — regla: coherencia de los mensajes.

Con XML ausente, el resumen dice `actualizar=0, sin_cambios=total` (fijado por
`test_diferencias.py:164-174`), pero el FB avisa "todos los N_MAX salen como
actualizar" y el paso detalla "0 a actualizar de N": dos afirmaciones
contradictorias llegan al operario.

Como el test fija los datos, el lado caduco es el texto del FB (fuera del
lote).

**Correccion:** alinear el aviso con el resumen ("no se puede comparar; no se
propone ningun cambio").

### L11-5 `[RESUELTO]` `rutas.py:393-394` — `_plc()` no valida el tipo
**Severidad: Baja** — regla: validacion de entrada.

`str(datos.get("plc") or "")` sin validar el tipo. `{"plc": 123}` o
`{"plc": ["a"]}` pasa `_precondiciones` y se encola con un nombre de PLC
`"123"` / `"['a']"`; el fallo aparece despues en el hilo de TIA, no como 400
inmediato. Inconsistente con la rigurosidad de `_proc_uid` en el mismo
fichero.

**Correccion:** rechazar si no es `str` (devolver `""` → 400).

### L11-6 `[RESUELTO]` `rutas.py:117-118` — el temporal del Excel queda huerfano si hay 409
**Severidad: Baja** — regla: limpieza de temporales.

El temporal se escribe **antes** de `lanzar`; si hay trabajo en curso, `lanzar`
responde 409 (`nucleo/web/app.py:157-158`) y la carpeta `zc_excel_*` queda
huerfana: la limpieza del FB (`cargar.py:74-75,98-101`) solo corre si el job
llega a ejecutarse.

**Correccion:** si la respuesta no es 202, `shutil.rmtree` de la carpeta.

### L11-7 `[RESUELTO]` `rutas.py:91` con `funciones/excel/cargar.py:35` — `PREFIJO_TEMPORAL` duplicado
**Severidad: Baja** — regla: DRY.

La constante `PREFIJO_TEMPORAL = "zc_excel_"` esta definida en los dos sitios, y
la limpieza del FB case con `startswith(PREFIJO_TEMPORAL)`: si las dos copias
divergen, la limpieza se rompe en silencio.

**Correccion:** una sola definicion (el FB ya la tiene; importarla o moverla a
`excel/`).

### L11-8 `[RESUELTO]` `sincronizacion_comun.py:308-320` y `dispositivos/sincronizacion.py:43-63` — `localizar_xml` triplicado
**Severidad: Baja** — regla: DRY.

`localizar_xml` y `disp_localizar_xml` son el mismo algoritmo (ruta directa →
`sorted(rglob)` → primero) y solo difieren en el retorno final (`Path` vs
`Path | None`); el propio docstring (31-34) reconoce la duplicacion.
`entidades/sincronizacion.py:372` es una tercera copia (con extra
`carpeta_tia`).

**Correccion:** unificar en `sincronizacion_comun` un helper comun que devuelva
`Path | None` y que el llamador decida.

### L11-9 `[RESUELTO]` `config.py:75-99` — el modelo valida tipos pero no cadenas vacias
**Severidad: Baja** — regla: validacion de la configuracion del area.

`ConfigDispositivo` y los modelos analogos usan `extra="forbid"` y validan
tipos, pero no cadenas vacias.

Caso concreto con asimetria verificada: `"nmax": {"columna_excel": ""}` pasa la
validacion; el catalogo pinta la tarjeta de N_MAX (`catalogo.py:41-44`) pero el
parser **silencia** la entrada (`parser.py:192-194`:
`if columna and entrada.constante`) → tarjeta visible cuya columna Excel nunca
se lee, sin aviso.

**Correccion:** `Field(min_length=1)` en los campos de nombre (`db`, `array`,
`tabla_tags`, `hoja`, `tabla`, `constante`, `columna_excel`, `etiqueta`).

### L11-10 `[RESUELTO]` `rutas.py:265-267` — docstring caducado
**Severidad: Baja** — regla: el docstring describe el contrato.

El docstring de `listar_plantillas_procesos` dice "Siempre responde 200" pero
el codigo responde 400 con config invalido (270-272), y el test fija el 400
(`test_rutas.py:820-831`).

**Correccion:** corregir el docstring.

### Verificado y correcto (sin hallazgos)

- **Fronteras de capa**: `sincronizacion_comun.py` solo importa su propia area y
  stdlib, sin `job` (lo fija `test_sincronizacion_comun.py:484`).
  `diferencias.py` no importa `nucleo`, `tia_ops` ni Flask, y no recibe `job` en
  ninguna firma. `rutas.py` no duplica logica de dominio: importa
  `proc_listar_plantillas` y `carpeta_plantillas` y las usa; las POST encolan con
  `lanzar()` → 202/409; `Origin`/`Host` los cubre el `before_request` global
  (`nucleo/web/app.py:301-312`, testeado).
- **Sobre el import de `zc_suite.simatic.ml` en `diferencias.py:24`**: el repo
  lo permite expresamente. `tests/test_fronteras_dominio.py:182-199` solo
  prohibe `zc_suite.nucleo.tia` y `zc_suite.tia_ops`, y la linea 308 deja
  `zc_suite.simatic.ml` "Fuera del area". Ademas `simatic/ml` solo importa
  stdlib (`xml.etree`, `pathlib`): es logica de ficheros offline, pura en
  spirito. Si se quisiera el criterio estricto, es una decision de arquitectura,
  no un bug.
- **Sin codigo muerto**: todas las funciones publicas de los cuatro ficheros
  tienen llamadores en `backend/` o `tests/` (`n_max_de` →
  parser/almacen/columnas/catalogo; `cargar`/`problema` → `__init__.py:146,190`;
  helpers de `sincronizacion_comun` → los cuatro FB de sync y
  `test_sincronizacion_comun.py`; `DiffTabla.vacio`/`total_cambios` → tests).

## Lote 12 - Excel maestro (parser, modelo, almacen)

Ficheros: `areas/alimentacion/excel/almacen.py`, `excel/columnas.py`,
`excel/modelo.py`, `excel/parser.py`, `excel/tablas.py`.

### L12-1 `[RESUELTO]` `parser.py:213` con `parser.py:394-395` — una celda N_MAX vacia se convierte en 0 y se escribe en TIA
**Severidad: Alta** — regla: una celda vacia no puede significar "ponle 0".

`_registro_dimensiones` hace `registro[canonico] = _entero(valor)` sin
comprobar que el valor este vacio, y `_entero(None)` devuelve `0`.

Verificado empiricamente: una fila `{"PLC": "PLC1", "N_MAX_ENTIDAD": None}`
produce `{'N_MAX_ENTIDAD': 0}`, de modo que `n_max_de_entidades` devuelve
`{'N_MAX_ENTIDAD': 0}` en vez de `{}` — **contradiciendo su propio docstring**
(`almacen.py:118-119`: "Vacio si ... la celda esta vacia").

Cadena real: `entidades/sincronizar.py:284` y `entidades/generar_prevision.py:135`
llaman a `n_max_de_entidades` → `ent_calcular_diff_n_max` →
`disp_calcular_diff_n_max` marca "actualizar" si TIA tiene un valor distinto de
0 → la transaccion escribe 0 (`dispositivos/sincronizar.py:517` sigue el mismo
camino para los N_MAX de dispositivos).

Caso concreto: el operario deja en blanco la celda N_MAX de un PLC esperando
"sin cambio" y el sync **pone el tamaño del array a 0 en TIA**.

**Correccion:** en `_registro_dimensiones`, `if _vacio(valor): continue` antes de
asignar, y no contar en `leidos`.

### L12-2 `[RESUELTO]` `parser.py:370-385` — las celdas de error de Excel pasan como texto real
**Severidad: Media** — regla: validacion de la entrada del operario.

Con `data_only=True`, openpyxl devuelve el error cacheado como cadena
(`'#DIV/0!'`). `_texto` lo conserva, `_vacio` lo dice no vacio y `_num_lista`
devuelve `"#N/A"` textual.

Verificado: `_texto("#N/A")` devuelve `'#N/A'`.

Caso concreto: un error de formula en `PLC.Tag` de ENTIDADES pasa
`exigir_no_vacias` (`tablas.py:344`) y la entidad se sincroniza en TIA con el
tag literal `"#N/A"`.

**Correccion:** tratar en `_vacio`/`_texto` las cadenas que empiezan por `#`
(`#N/A`, `#REF!`, `#VALUE!`, `#DIV/0!`, `#NAME?`, `#NULL!`, `#NUM!`) como
vacias, o como aviso.

### L12-3 `[RESUELTO]` `parser.py:413-425` — un decimal con separador de miles se convierte en 0.0
**Severidad: Media** — regla: no perder datos en silencio.

`_decimal` solo cambia `,` por `.`. Verificado empiricamente:
`_decimal("1.234,56")` devuelve `0.0`.

Caso concreto: RSI/RII/Vel.Max en notacion espanola con miles → 0.0 → la
prevision o el sync escribe 0 en TIA.

Derivado: `_entero("1.234")` devuelve `1` (el punto se lee como decimal).

**Correccion:** en `_decimal`, si estan ambos simbolos,
`texto.replace(".", "").replace(",", ".")`.

### L12-4 `[RESUELTO]` `parser.py:65` — un Excel corrupto lanza una excepcion no tipada
**Severidad: Media** — regla: "fallos esperados = subclases de `ZCError`".

Solo "no existe" se mapea a `OperacionError` (62-63).

Verificado: un texto renombrado a `.xlsx` → `zipfile.BadZipFile`; un zip valido
sin workbook → `KeyError('[Content_Types].xml')`. La subida solo valida la
extension (`rutas.py:110-112`; el test `test_rutas.py:226` solo cubre `.xls`).

Caso concreto: un CSV renombrado a `.xlsx` → traceback crudo en el paso
"parsear".

**Correccion:** envolver `load_workbook` en
`try/except (BadZipFile, KeyError, InvalidFileException)` →
`OperacionError("No se pudo abrir el Excel: ...")`.

### L12-5 `[RESUELTO]` `almacen.py:192-194` — estado compartido entre hilos sin lock
**Severidad: Baja** — regla: concurrencia.

Flask corre `threaded=True` (`servidor.py:105`): un worker HTTP llama
`estado()` (`rutas.py:99`) mientras el hilo de TIA ejecuta `volcar`
(`cargar.py:72`). Las tres asignaciones `_datos`/`_archivo`/`_cargado_en` van en
secuencia: un lector concurrente puede ver filas nuevas con archivo o fecha
viejos (o al reves con `vaciar`, 170-172).

El GIL evita la corrupcion de datos y el impacto es cosmetico. Precedente:
`Sesion` protege su estado con `threading.Lock` (`nucleo/sesion.py:84`).

**Correccion:** un lock pequeno alrededor de la escritura y del snapshot de
`estado()`, o asignar `_datos` el ultimo.

### L12-6 `[RESUELTO]` `almacen.py:68, 71` — `estado()` expone referencias internas mutables
**Severidad: Baja** — regla: no exponer estado mutable.

`configuracion` y `entidades` salen como el dict interno en si (ni copia
simple), mientras `plcs`/`dispositivos`/`procesos`/`avisos` reciben
`list()`/`dict()`: asimetria. Los dicts de fila se comparten igual.

Un llamante que mutara `estado()["configuracion"]["filas"][0]` corromperia el
almacen. **Ningun llamador actual muta** (los FB solo leen filas via diffs; las
rutas solo hacen `jsonify`): trampa latente.

**Correccion:** `dict(...)` para simetria; copia profunda solo si aparece un
mutador.

### L12-7 `[RESUELTO]` `parser.py:328-332` — dos columnas con el mismo nombre: gana la ultima, sin aviso
**Severidad: Baja** — regla: no perder datos en silencio.

Verificado: openpyxl permite una tabla con cabeceras `["PLC","PLC","Valor"]` y
la fila sale `{'PLC': 'P2', ...}`: la primera columna se pierde en silencio. La
UI de Excel normalmente lo impide, pero los ficheros generados o convertidos
fuera de Excel pueden traerlo.

**Correccion:** detectar duplicados en `nombres` y emitir aviso, o guardar la
primera, coherente con el "gana la primera cabecera" de `_bruto`.

### L12-8 `[RESUELTO]` `parser.py:215-218` — bloque redundante en `_registro_dimensiones`
**Severidad: Baja** — regla: codigo muerto.

`n_max_de(config)` ya incluye las entidades (`config.py:234-243`),
`_mapa_n_max` ya mapea su columna (`parser.py:188-195`) y el bucle 209-214 ya la
registra (case-insensitive por `.upper()`). El bloque busca la cadena **cruda**
del config entre cabeceras ya stripped (313-316): si `raw == stripped`, duplica
la escritura y `leidos`; si el config lleva espacios, nunca casa.

No puede anadir nada que el bucle no haya capturado.

**Correccion:** borrar el bloque.

### L12-9 `[RESUELTO]` `parser.py:238-248` — una tabla presente pero con 0 filas no genera aviso
**Severidad: Baja** — regla: el operario tiene que saber por que el dominio sale
vacio.

El aviso solo cubre hoja o tabla ausente.

Caso concreto: cabecera con caso distinto (`"plc"` en vez de `"PLC"`) → todas
las filas descartadas por `exigir_plc` → dominio vacio sin ningun aviso (la
unica senal es `filas_totales` en el resultado del FB, `cargar.py:93`).

**Correccion:** aviso cuando una tabla esperada rinde 0 filas.

### L12-10 `[RESUELTO]` `parser.py:76` — la clave `"archivo"` del volcado no tiene lectores
**Severidad: Baja** — regla: codigo muerto.

`rg` en todo el repo: nadie lee `datos["archivo"]`; `estado()["archivo"]` sale
de `_archivo` (`almacen.py:65`) y el resultado del FB de `almacen.archivo`
(`cargar.py:90`).

**Correccion:** quitar la clave.

### L12-11 `[RESUELTO]` `modelo.py:61-63, 77` — el campo `Dominio.catalogo` no se lee nunca
**Severidad: Baja** — regla: codigo muerto.

Se asigna en los 16 dominios de `tablas.py` (lineas 40, 57, 77, 84, 101, 128,
155, 166, 189, 199, 206, 225, 278, 298, 307, 316, 343) pero no se lee en
ningun sitio de `backend/` ni `tests/`: los unicos `.catalogo` del repo son
`area.catalogo(...)` (la funcion del area, no el campo) en
`nucleo/app/main.py:204,226`. Las etiquetas salen directo de las secciones del
config (`columnas.py`).

**Correccion:** borrar el campo y sus asignaciones.

### Verificado y correcto (sin hallazgos)

- `excel/columnas.py` y `excel/tablas.py`: sin hallazgos (los datos de
  `tablas.py` solo participan en L12-11).
- Los tests de `excel/` cubren la paridad con `main`, la fila sucia, la hoja o
  tabla ausente y las columnas doradas. **No** cubren el N_MAX vacio, el
  fichero corrupto, las celdas de error, los separadores de miles ni las
  cabeceras duplicadas: ningun hallazgo de este lote esta ya cubierto.

## Lote 13 - Dominio dispositivos y entidades

Ficheros: `areas/alimentacion/dispositivos/catalogo.py`,
`dispositivos/diferencias.py`, `dispositivos/sincronizacion.py`,
`entidades/diferencias.py`, `entidades/sincronizacion.py`.

### L13-1 `[RESUELTO]` `dispositivos/sincronizacion.py:188-189` — el alta va antes que el borrado y el dispositivo desaparece de TIA
**Severidad: Alta** — regla: orden de operaciones (borrar antes de anadir
cuando hay colision de nombre).

`disp_copiar_y_editar` hace primero
`modificador.anadir_constantes_de_tabla(tabla, agregados)` (188) y despues
`modificador.eliminar_constantes_por_valor(a_eliminar)` (189).

Caso concreto, **reproducido**: TIA tiene `5/BOMBA_01`; el Excel mueve el
dispositivo al numero 9 conservando el tag. El diff produce
`agregados=[9]`, `eliminados=[5]`. El alta se salta porque `BOMBA_01` ya
existe (`simatic/ml/constantes_modificador.py:224-230`) y despues se borra el 5
por valor → **el dispositivo desaparece de TIA**. Verificado:
`{'pedidos': 1, 'escritos': 0, 'eliminados': 1, 'parciales': ['2000_Disp_ED:
0/1']}`, con `BOMBA_01` ausente del XML final. Solo queda el aviso `parciales`.

El repo ya documenta la regla en el dominio hermano:
`entidades/sincronizacion.py:233-235` ("el modificador no anade un nombre que
ya existe"), y `entidades/sincronizacion.py:265-270` borra por nombre **antes**
del alta. Dispositivos hace lo contrario.

**Correccion:** intercambiar las lineas 188 y 189 (borrar por valor antes de
anadir), igual que `_editar_constantes` de entidades.

### L13-2 `[RESUELTO]` `entidades/diferencias.py:283-284` — una entidad con el mismo tag que una renombrada desaparece sin aviso
**Severidad: Alta** — regla: el diff debe proponer todas las operaciones que
hacen falta.

El bucle de operaciones (280-295) hace `if plc_tag in renombrados_tia: continue`,
de modo que una clave presente en ambos lados cuyo valor cambio se descarta
cuando ademas hay un renombre con la misma etiqueta.

Caso concreto, **reproducido**: TIA `{ENT_002: 2}`; el Excel trae
`ENT_002_NUEVO=2` (rename legitimo) **y ademas** `ENT_002=7` (mismo tag, valor
cambiado). Resultado: `operaciones = [rename ENT_002→ENT_002_NUEVO,
sin_cambios ENT_003]`; el `ENT_002=7` **nunca se anade** — queda fuera de
`agregados` porque su nombre ya esta en `base` (255), y el bucle lo salta por
estar en `renombrados_tia` (283).

Tras el sync la entidad 7 **desaparece de TIA sin ningun aviso**:
`ent_detectar_inconsistencias` no la ve (`ENT_002` es canonico para su tag) y la
prevision muestra `renombrados={ENT_002: (2, 7)}` ("1 renombrado"), que no
corresponde con la operacion real.

Variante hermana: TIA `{A:1, B:1}` / Excel `{A:3, B:1}` → el rename propone
`B→A` con `A` ya existente en TIA (el filtro de candidatos, 239-243, no excluye
nombres que ya estan en `base`) y ambas entradas del Excel se pierden.

**Correccion (dos lineas):** en el bucle de 280-295, si `plc_tag in
renombrados_tia` y `base != deseado`, emitir igualmente el `add` (el `delete` ya
lo cubre el remove del rename); y en 239-243, anadir `and etiqueta not in base`
a los candidatos.

### L13-3 `[RESUELTO]` `dispositivos/sincronizacion.py:132` con `dispositivos/diferencias.py:56` — criterios de admision incompatibles
**Severidad: Baja** — regla: coherencia entre el diff y el sync.

`sincronizacion.py:132` filtra `if numero <= 0: continue`, mientras
`diferencias.py:56` admite `if numero >= 0`. Una fila con uid relleno, `Numero`
vacio (el parser lo deja en 0) y tag relleno se sincroniza como dispositivo 0,
pero su `comentario_db` nunca se mapea (el slot 0 es `"NO USAR"`).

Ademas, con numeros duplicados en el Excel, el diff gana la **ultima** fila
(`diferencias.py:57`, overwrite del dict) y el mapa de comentarios la
**primera** (`sincronizacion.py:132`, `vistos`): se aplica el comentario de una
fila cuyo tag se descarto.

**Correccion:** alinear el criterio (filtrar `numero >= 1` en el diff de
dispositivos) y deduplicar con el mismo orden en ambos sitios.

### L13-4 `[RESUELTO]` `dispositivos/sincronizacion.py:34` y `procesos/mapa.py:40` — `COMENTARIO_SLOT_CERO` duplicado
**Severidad: Baja** — regla: DRY (lo comun a dispositivos y procesos vive en un
sitio).

Misma constante `"NO USAR"` definida en los dos modulos.

**Correccion:** definirla una vez (en `sincronizacion_comun.py` o en el modulo
dueno) e importarla.

### L13-5 `[RESUELTO]` `entidades/diferencias.py:63-66` — `DiffEntidades.vacio` sin llamador
**Severidad: Baja** — regla: codigo muerto.

`rg` de `.vacio` en todo el repo solo encuentra usos de `DiffTabla.vacio` en
`tests/areas/alimentacion/dispositivos/test_diferencias.py:62,98`. Ningun
llamador de `DiffEntidades.vacio` en `backend/` ni `tests/`.

**Correccion:** borrarla.

### L13-6 `[RESUELTO]` `entidades/diferencias.py:97-100` — `DiffComentarios.total_cambios` sin llamador
**Severidad: Baja** — regla: codigo muerto.

`rg` de `total_cambios` solo devuelve las definiciones y los tests de
`DiffTabla`.

**Correccion:** borrarlo.

### L13-7 `[RESUELTO]` `entidades/diferencias.py:34, 106` — `TIPO_ARRAY` y `ENCODING_SD` duplicados
**Severidad: Baja** — regla: DRY / una sola fuente de verdad.

`TIPO_ARRAY = "UDT"` esta en `entidades/diferencias.py:34` y en
`entidades/sincronizacion.py:39`: si divergen, el diff lee los slots como UDT y
el sync escribe como UDT con otro tipo.
`ENCODING_SD = "utf-8-sig"` (106) duplica `SD_ENCODING`
(`simatic/sd/comentarios_array.py:83`), que es el dueno del encoding SD.

**Correccion:** importar de un unico dueno en cada caso.

### L13-8 `[RESUELTO]` `entidades/sincronizacion.py:372-386` — tercera variante del localizador de XML
**Severidad: Baja** — regla: DRY.

`_localizar_xml` es la **tercera** variante del localizador de XML de una tabla
(`disp_localizar_xml` en `dispositivos/sincronizacion.py:43-63` y
`localizar_xml` en `sincronizacion_comun.py:308-320`). El propio flujo de
entidades usa dos a la vez: el diff localiza con
`sincronizacion_comun.localizar_xml` (`funciones/entidades/sincronizar.py:64,280`)
y la edicion con la copia privada.

**Correccion:** subir la variante `Path | None` a `sincronizacion_comun.py` y
usarla desde los dos dominios.

### L13-9 `[RESUELTO]` `entidades/sincronizacion.py:350-353` — el sync busca el `.s7dcl` con la ruta exacta
**Severidad: Baja** — regla: asimetria entre el diff y el sync.

`ent_leer_par_sd` + `_localizar` (`entidades/diferencias.py:136-145`) localizan
el par `.s7dcl`/`.s7res` con `rglob` (toleran la subcarpeta real del export),
pero `_editar_comentarios_db` solo busca la ruta exacta
`{carpeta_tia}/{db}.s7dcl`.

Caso concreto: si el layout del export no coincide con
`carpetas_tia.entidades`, la preview cuenta los cambios de comentario y el sync
avisa "No se encontro el bloque ... sus comentarios se omiten" y no aplica
ninguno.

**Correccion:** usar en `_editar_comentarios_db` la misma busqueda tolerante que
en la lectura.

### L13-10 `[RESUELTO]` `entidades/sincronizacion.py:36` — `EXTENSION_XML` duplicada
**Severidad: Baja** — regla: DRY.

Duplicada en `dispositivos/sincronizacion.py:37` y re-escrita inline en
`sincronizacion_comun.py:315,318`.

**Correccion:** una sola definicion compartida.

### Verificado y correcto (sin hallazgos)

- `dispositivos/catalogo.py`: la forma `{"hw_type","label"}` / `{"name","label"}`
  es la que consumen `frontend/src/areas/alimentacion/stores/dispositivos.js:76,81`
  y `entidades.js:125-126`; la etiqueta cruda de `N_MAX_ENTIDAD` esta fijada por
  el golden `tests/fixtures/expected/catalogo_alimentacion.json:103-104`, luego
  es deliberada.
- `dispositivos/diferencias.py`: la clave de comparacion es `numero`, que es el
  `<Value>` de la constante. Un PLC renombrado en el Excel con el mismo numero
  sale como `renombrado` y se aplica en linea en la transaccion A; un cambio de
  numero sale como baja+alta, que es correcto. `numero` ya viene casteado a
  `int` por `excel/parser.py`, luego no hay riesgo de `int()` sobre basura.
- **Fronteras**: `rg` confirma que ninguno de los cinco ficheros importa
  `zc_suite.nucleo.tia`, `zc_suite.tia_ops` ni Flask, ni recibe `job` (lo
  guarda `tests/test_fronteras_dominio.py`).
- **Concurrencia**: ninguno muta estado compartido; el almacen del Excel solo
  se lee y las escrituras a disco van al workdir del job, serializado por el
  hilo unico de TIA.

## Lote 14 - Dominio procesos 1/2

Ficheros: `areas/alimentacion/procesos/clonacion.py`, `procesos/diferencias.py`,
`procesos/mapa.py`.

### L14-1 `[RESUELTO]` `procesos/mapa.py:217` — un N_MAX vacio en el Excel se convierte en 0 y se escribe en TIA
**Severidad: Media** — regla: una celda vacia no puede significar "ponle 0"
(mismo patron que L12-1).

`_nmax_de` hace `valores[sufijo] = int(proceso.get(columna, 0) or 0)`: una
columna ausente o vacia del Excel se convierte en N_MAX=0 sin ningun aviso,
**a diferencia del `comentario_db` vacio, que si avisa** (`mapa.py:187-192`).

Cadena real: `diferencias.py:310-311` propone `actualizar` →
`calcular_operaciones_n_max` (`sincronizacion_comun.py:124-132`) solo filtra por
`status == "actualizar"` y por existir en `diff.actual`, **no por valor** → el
sync fija `N_MAX_ALM=0` y dimensiona el array de alarmas a 0.

Caso concreto: celda "Alarmas" vacia en la fila del proceso → `nmax["alm"]=0` →
el diff propone `actualizar 16→0` → el array de alarmas se dimensiona a 0. La
prevision lo muestra (preview-first), pero 0 parece un valor plausible y no hay
guard de minimos en sync (`_validar_minimos` solo existe en `crear`).

**Correccion:** aviso por sufijo cuando el valor del Excel es 0, con el mismo
patron que el aviso de `comentario_db`.

### L14-2 `[RESUELTO]` `procesos/mapa.py:114` — `num_db` vacio produce el nombre `DB0_CPR_PARAM`
**Severidad: Media** — regla: validacion de entrada del operario.

`_num_db_de` solo salta al fallback a `uid` cuando `filtradas` esta vacio; si la
primera fila que pasa el filtro tiene `Num.DB` vacio (el parser lo coerce a 0),
se devuelve `0` y el nombre canonico sale `DB0_CPR_PARAM`.

Caso concreto: fila PReal con `Codigo=CPR`, `Numero=1` y celda `Num.DB` vacia →
`db_param_name="DB0_CPR_PARAM"` → no esta en el escaneo → `db_missing`, pero
`proc_precondiciones_ok` sigue dando `True` (solo falta un DB) y el sync omite
el DB_PARAM con el mensaje engañoso "no existe en el PLC"
(`sincronizar.py:478-488`): los comentarios de PReal/PInt se omiten en silencio
y el operario cree que el DB falta. Ningun test cubre fila-existente-con-num_db-
vacio.

**Correccion:** filtrar `num_db <= 0` en `filtradas`; si no queda ninguna,
aplicar el fallback a `uid` con su aviso. `DB0` no es un numero de DB valido en
TIA.

### L14-3 `[RESUELTO]` `procesos/mapa.py:136-158` — `codigo` y `nombre` vacios producen nombres malformados
**Severidad: Baja** — regla: validacion de entrada.

`PROCESOS` solo exige `uid` (`excel/tablas.py:279`), asi que `codigo` y `nombre`
pueden venir vacios sin aviso: `codigo=""` → `DB53100__PARAM` (doble guion
bajo) y tabla `<uid>_`; `nombre=""` hace que el filtro de ALM
(`proceso == ""`) case con filas de proceso vacio.

Falla ruidoso (aborta con nombre raro), luego no hay perdida de datos, pero el
mensaje no senala la causa real.

**Correccion:** `OperacionError` o aviso en `proc_construir_mapa` si `codigo` o
`nombre` vienen vacios.

### L14-4 `[RESUELTO]` `procesos/diferencias.py:204` — `current_count` cuenta los slots del Excel, no los de TIA
**Severidad: Baja** — regla: el dato debe decir lo que dice.

`current_count = len(actual)` no cuenta los slots de TIA:
`comentarios_actuales` (`simatic/sd/comentarios_array.py:187-201`) devuelve una
entrada (aunque sea `None`) para **toda la union** de slots del Excel e indices
de TIA.

Caso concreto: Excel con PReal 1..5 y TIA con `PReal[0..2]` →
`current_count=6` = `desired_count=6`, y la prevision muestra conteos iguales,
tapando que TIA solo tiene 3 slots. Las entradas `action` si son correctas (3..5
salen `agregar`): no se pierde ningun cambio, es semantica del campo.

**Correccion:** `current_count = len(indices_de_array(dcl, array, tipo))` cuando
`actual is not None`.

### Verificado y correcto (sin hallazgos)

`backend/zc_suite/areas/alimentacion/procesos/clonacion.py` — sin hallazgos.
Verificado: el orden de renombrado profundidad-descendente es correcto (hijos
antes que padres); las colisiones con el PLC las valida el llamador
(`crear.py:366-380`, `proc_detectar_colisiones`); cada apply parte de
`rmtree`+`copytree` limpios (`crear.py:415-421`); el round-trip de
encoding/BOM/CRLF y el fallback a latin-1 estan cubiertos por tests byte a byte;
la regex de N_MAX con claves `int`/constantes no permite inyeccion; clonar dos
veces no colisiona (directorios de trabajo separados + chequeo de colisiones).

Ademas, en este lote:

- **Orden borrar/alta**: no aplica en procesos. Los comentarios se confirman por
  indice (sin colision de nombres) y los N_MAX se actualizan en sitio por
  nombre; el apply recalcula el diff tras re-export post-N_MAX
  (`sincronizar.py:677`), luego un redimensionado intermedio no se pierde.
- **DRY**: el diff de N_MAX ya es comun (`disp_calcular_diff_n_max` la
  reutilizan los tres dominios); las semanticas de slots de dispositivos y
  entidades son genuinamente distintas (entidades preserva slots, dispositivos
  no tiene comentarios); `plantillas.py` reutiliza `proc_aplicar_diccionario` en
  vez de duplicar.
- **Sin codigo muerto**: todos los nombres publicos (`proc_mapa_de_slots`,
  `proc_slots_actuales`, `proc_arrays_vacios`, `proc_aplicar_diccionario`, las
  constantes y los campos de `MapaProceso`) tienen llamador en `backend/` o
  `tests/`.
- **Fronteras**: `rg` confirma cero imports de `nucleo`/`tia_ops`/Flask y cero
  parametros `job` (lo verifica ademas `tests/test_fronteras_dominio.py`, que es
  AST-based).

## Lote 15 - Dominio procesos 2/2 y transaccion

Ficheros: `areas/alimentacion/procesos/plantillas.py`,
`procesos/sincronizacion.py`, `areas/alimentacion/funciones/_transaccion.py`,
`areas/alimentacion/funciones/excel/cargar.py`.

### L15-1 `[RESUELTO]` `_transaccion.py:47-59` — un fallo al arrancar la transaccion se etiqueta "revertida"
**Severidad: Media** — regla: el resultado debe decir con claridad que
transacciones se confirmaron.

`transaccion()` (`nucleo/tia/transaccion.py:82-83`) llama `proyecto_activo()` y
`start_transaction()` **antes** del `yield`. Si eso falla, la excepcion salta en
`__enter__` y el `except Exception` de `_transaccion.py:55-59` marca
`estado_revertida`: el mensaje dice "N_MAX: revertida" (TIA no guardo nada,
rollback ejecutado) cuando **no se abrio ni se revirtio nada**.

Caso concreto: el operario sincroniza sin proyecto abierto → `SinProyectoError`
→ el mensaje afirma un rollback que no ocurrio. Lo mismo si `start_transaction`
falla por COM.

Sin test: el doble de `start_transaction`
(`tests/areas/alimentacion/procesos/conftest.py:871`) nunca falla, y los tests de
fallo monkeypatchean solo funciones del cuerpo
(`test_sincronizar.py:324-328`).

El vocabulario ya tiene el estado que falta: `ESTADO_NO_EJECUTADA` existe
precisamente para "la transaccion no llego a ejecutarse" (y lo usan
`funciones/dispositivos/sincronizar.py:280,355,573,582,611` y
`funciones/procesos/sincronizar.py:580,702,777`).

**Correccion:** separar la entrada del contexto del cuerpo: `ctx = transaccion(job,
texto)`; `ctx.__enter__()` en su propio `try` que anote `estado_no_ejecutada` y
relance; el cuerpo en el `try` que ya existe (revertida).

### L15-2 `[RESUELTO]` `plantillas.py:141-145` — `minimos` del manifest sin validar
**Severidad: Media** — regla: "fallos esperados = subclases de `ZCError`"; el
manifest es fichero editable por el operario (frontera de confianza).

`proc_leer_manifest` (105-122) valida `base`, `codigo`, `descripcion` y
`dependencias`, pero **no** `minimos` (campo opcional, sin chequeo de forma).

Caso concreto: manifest con `"minimos": {"N_MAX_PREAL": "abc"}` → `ValueError`
en la linea 144; `"minimos": 5` → `AttributeError` en `.get`; `{"N_MAX_PREAL":
null}` → `TypeError`. Ninguna es `ZCError` → `servicio.py:522-525` lo trata como
inesperado: traceback + nivel ERROR en la consola.

Los FB lo esperan asi explicitamente (`generar_prevision_crear.py:432-435`: "cuelgan
de ZCError"), y los tests solo cubren ints validos y claves ausentes
(`test_plantillas.py:128-176`). Llamadores reales: `crear.py:321` y
`generar_prevision_crear.py:251`.

**Correccion:** en `proc_leer_manifest`, rechazar `minimos` que no sea `dict` con
valores enteros, lanzando `ManifestInvalidoError` (mismo patron que las lineas
105-122).

### L15-3 `[RESUELTO]` `procesos/sincronizacion.py:160-167` — `proc_arrays_para_apply` hardcodea los seis arrays
**Severidad: Baja** — regla: DRY (el propio docstring de las lineas 42-43 dice
que `ARRAYS_PROCESO` es "la unica fuente").

La funcion escribe a mano los seis nombres de array, pese a que el modulo
declara que de `ARRAYS_PROCESO` se derivan los satelites
(`SATELITES_POR_ARRAY`, 56-63).

Caso concreto: si alguien anade un satelite a `ARRAYS_PROCESO`, el FB lo
**lee** (`funciones/procesos/sincronizar.py:926-953` itera `ARRAYS_PROCESO` +
`SATELITES_POR_ARRAY`) pero `proc_arrays_para_apply` no le genera mapa de apply
→ sus comentarios quedan silenciados sin error ni aviso.

**Correccion:** construir los mapas de cada DB recorriendo
`ARRAYS_PROCESO`/`SATELITES_POR_ARRAY` en vez de la lista literal.

### L15-4 `[RESUELTO]` `cargar.py:66-69` — un `.xlsx` corrupto revienta con traceback de openpyxl
**Severidad: Baja** — regla: los fallos del operario son `OperacionError` (una
linea, sin traceback).

El paso "validar" solo comprueba `is_file()`; la ruta valida la extension
(`rutas.py:109-110`) pero no el contenido. Un `.xlsx` que no es un zip llega a
`load_workbook` (`parser.py:65`) sin envolver → excepcion cruda de
openpyxl/zipfile → `servicio.py:522-525` la registra con traceback.

Sin test de fichero corrupto en `test_parser.py`.

**Correccion:** en `parser.leer_excel`, envolver `load_workbook` en
`try/except Exception as exc: raise OperacionError(f"El Excel no se puede leer: {exc}") from exc`.

### L15-5 `[RESUELTO]` `cargar.py:35` con `rutas.py:91` — `PREFIJO_TEMPORAL` duplicado
**Severidad: Baja** — regla: DRY / un solo dueno de un valor.

La constante `"zc_excel_"` esta en los dos modulos, y la limpieza
(`_limpiar_temporal`, `cargar.py:98-101`) depende de que el literal coincida con
el de `tempfile.mkdtemp(prefix=PREFIJO_TEMPORAL)` (`rutas.py:488`).

Caso concreto: si alguien cambia el prefijo solo en `rutas.py`, cada subida
deja su carpeta temporal huerfana sin ningun error visible (y `ignore_errors=True`
no avisa). El acoplamiento no tiene test: no existe ningun test de `cargar`
(`tests/areas/alimentacion/funciones/` solo tiene `dispositivos/`, `entidades/` y
`procesos/`).

**Correccion:** un unico exportador del prefijo (por ejemplo en
`excel/almacen.py` o el `__init__` del area) importado por ambos.

### Verificado y correcto (sin hallazgos)

- **Fronteras**: `plantillas.py` y `procesos/sincronizacion.py` no importan
  `nucleo.tia`, `tia_ops` ni Flask, ni reciben `job` (imports verificados linea
  a linea; `test_fronteras_dominio.py` los cubre).
- **Orden de transacciones en el FB consumidor**: si la transaccion de N_MAX
  falla, la de comentarios no se abre (`_transaccion` relanza → el siguiente
  `job.paso` no ejecuta), cubierto por `test_sincronizar.py:317-337`. La
  compilacion va despues de la transaccion de N_MAX confirmada
  (`sincronizar.py:186-193`), como exige el contrato.
- **`cargar.py` coherente**: `volcar` (`almacen.py:174-195`) solo asigna estado
  tras parsear con exito; las previsiones de sesion se borran solo tras carga
  exitosa; `_limpiar_temporal` corre en `finally` (exito, excepcion y
  cancelacion). El estado queda coherente en todos los caminos.
- **Sin codigo muerto**: todo nombre publico de los cuatro ficheros tiene
  llamador en `backend/` o en tests (`SATELITES_POR_ARRAY`, `proc_tipo_array`,
  `proc_generar_previstos`, `proc_resolver_plantilla`, `EXTENSIONES_BLOQUE`, los
  errores de manifest).

## Lote 16 - Funciones dispositivos y entidades (FBs)

Ficheros: `funciones/dispositivos/generar_prevision.py`,
`funciones/dispositivos/sincronizar.py`,
`funciones/entidades/generar_prevision.py`, `funciones/entidades/sincronizar.py`.

### L16-1 `[RESUELTO]` `dispositivos/sincronizar.py:507-519` — la tabla de N_MAX ausente se reporta como "no habia nada que aplicar"
**Severidad: Media** — regla: el operario no puede recibir una senal
enganosa.

Si la tabla de N_MAX no existe en TIA, `disp_localizar_xml` devuelve `None` y
`_calcular_diff_n_max` pasa una ruta inexistente
(`xml if xml is not None else export / f"{config.tabla_nmax}.xml"`) →
`disp_calcular_diff_n_max` devuelve `xml_ausente=True, actual={}, todos=[]`
(`diferencias.py:110-123`) → `calcular_operaciones_n_max` filtra por
`name in diff.actual` (vacio) → 0 operaciones → la transaccion se reporta
**"no habia nada que aplicar"** (280-283).

Caso concreto: tabla `0_Config_Dispositivos` ausente en TIA y Excel con N_MAX
distintos → el sync dice que no habia nada que aplicar, cuando en realidad no
se pudo verificar nada.

La asimetria es demoledora: en el **mismo fichero**, `_calcular_diffs` si avisa
por tabla ausente (492-498) y la prevision avisa lo mismo
(`generar_prevision.py:169-175`). Ningun test cubre la tabla ausente en el
sync.

**Correccion:** si `xml is None`, `logger.warning` + `job.log(aviso,
nivel="warning")` con el mismo texto que la prevision (hay que pasar `job` al
helper).

### L16-2 `[RESUELTO]` `entidades/sincronizar.py:282-286` — mismo patron en entidades, sin ninguna cobertura
**Severidad: Media** — regla: el operario no puede recibir una senal
enganosa.

Aqui **ningun** diff del sync consulta `xml_ausente`: `localizar_xml`
(`sincronizacion_comun.py:308-320`) devuelve la ruta fallback inexistente →
`ent_calcular_diff_n_max` delega en `disp_calcular_diff_n_max`
(`diferencias.py:466`) → `actual={}`, 0 ops → transaccion de N_MAX "no habia
nada que aplicar" sin aviso, mientras la prevision del mismo dominio si avisa
(`generar_prevision.py:138-145`).

Las otras dos tablas y DB si quedan cubiertas en fase de edicion
(`entidades/sincronizacion.py:311-318, 329-331`); el N_MAX no.

**Correccion:** en `_calcular_y_preparar`, tras `_calcular_diferencias`, avisar
por `job.log` de cada `xml_ausente` (los tres flags ya existen).

### L16-3 `[RESUELTO]` `dispositivos/sincronizar.py:397-431` — `_recalcular_prevision` duplicado literal
**Severidad: Media** — regla: DRY (la norma 3 del repo prohibe copiar logica ya
existente).

Cuerpo identico al de `entidades/sincronizar.py:434-468` salvo la cadena del
detalle ("entradas en la vista unificada" vs "cambios en la vista"); existe una
tercera variante con firma distinta en `procesos/sincronizar.py:783-815`.

Precedente ya establecido para codigo compartido que recibe el `job`:
`funciones/_transaccion.py`.

**Correccion:** extraer a `funciones/_recalcular.py` un
`recalcular_prevision(job, paso, fn, *args)` que llame con `con_pasos=False`,
ponga el detalle desde `summary.total`, y ante `Exception` avise
(`logger.warning` + `job.log`) y devuelva `None`.

### L16-4 `[RESUELTO]` `dispositivos/generar_prevision.py:154` — dos tipos con la misma `tabla_tags` pisan el diff
**Severidad: Baja** — regla: no perder datos en silencio.

`tablas_de_dispositivos` (48-56) devuelve una pareja por **tipo**, pero `diffs`
se indexa por **tabla** (`diffs[tabla] = diff`).

Caso concreto: un `config.json` con dos tipos que apunten al mismo
`tabla_tags` (por ejemplo `"ed"` y `"ed_alt"` con `"2000_Disp_ED"`) → el
segundo diff pisa al primero: los sumas de `agregados`/`eliminados`/`renombrados`
(155-157) y `componer_respuesta` (201) pierden los datos del tipo pisado, sin
ningun aviso. La validacion de config es solo de forma
(`config.py:265-278`): `problema()` no comprueba la unicidad de `tabla_tags`.

**Correccion:** indexar por `(tipo, tabla)` en el bucle y en
`componer_respuesta`, o rechazar `tabla_tags` repetidas en `problema()`.

### L16-5 `[RESUELTO]` `entidades/generar_prevision.py:321-327` — rama inalcanzable por tipo
**Severidad: Baja** — regla: codigo muerto + shape engañoso.

`_filas_de_slots` itera `sorted(diff.slots_tia)` pero la rama
`if slot in diff.agregados` (322-323) es inalcanzable: `diff.agregados` son
`plc_tag` del Excel, o sea **cadenas** (`entidades/diferencias.py:45,56`), y
`slot` es un entero. Es dead code por tipo, no solo por logica.

Caso concreto: Excel con una entidad en el slot 7 y array `ENT` de TIA con
slots 1-6 → `summary.comments_added` cuenta 1 (`diferencias.py:526,535`) pero
`arrays["ENT"]` no muestra ninguna fila con estado "agregar". Hoy no impacta la
UI: el store y la vista de entidades del frontend no consumen `arrays` (solo lo
consume `procesos`).

**Correccion:** iterar `sorted(diff.slots_tia | set(diff.agregados))` (y
`diff.deseados.get(slot)` ya da el comentario del alta).

### L16-6 `[RESUELTO]` `entidades/generar_prevision.py:52-58` — `_paso` duplicado en los tres dominios
**Severidad: Baja** — regla: DRY.

`_paso` es byte a byte identico a `dispositivos/generar_prevision.py:59-65` y a
`procesos/generar_prevision.py:61-67`.

**Correccion:** helper unico en `funciones/` (por ejemplo `_pasos.py`), o inline
de la expresion de una linea en cada llamada.

### Verificado conforme (sin hallazgo)

- **Pasos**: los cuatro FBs declaran todos los pasos al inicio (`job.empezar`,
  `PASOS` en los sync) y todos se ejecutan; no hay pasos huerfanos. La
  cancelacion cooperativa es correcta: `job.paso` la comprueba antes de empezar
  (`job.py:199-200`).
- **La prevision no escribe**: solo exporta (lectura de TIA) al workdir
  `.build_cache/.../preview` y escribe en la sesion en memoria; ninguna
  escritura a TIA ni al disco de salida. El shape esta fijado por
  `test_generar_prevision_paridad.py`.
- **La aplicacion escribe dentro de transaccion**: todas las escrituras en TIA
  van dentro de `transaccion(job, texto)` via `_transaccion` (`cambiar_valor` y
  `renombrar` en la tx A, `importar_tablas` en la tx B, `importar_bloques` en la
  tx C); la compilacion va fuera de transaccion y despues de la confirmada; el
  fallo a mitad dice confirmada/revertida/no ejecutada (`resumen_transacciones`
  en el `OperacionError`, cubierto por tests en ambos dominios).
- `importar_tablas(..., "")` / `importar_bloques(..., "")`: el wrapper traduce
  `""` a "no pasar `target_folder_path`" (`importar.py:114-120`); conforme con
  la regla 11, con test que fija `carpeta_destino is None`.
- **Validacion**: el `plc` se comprueba en la ruta antes de encolar
  (`rutas.py:447-462`); no hay `except` silenciosos (todo catch notifica via
  `job.log` o `logger` puenteado a SSE en `web/app.py:291-295`); no hay
  `{"ok": False}`; hay chequeo de version `soporta_simaticsd` antes de la
  transaccion de comentarios.
- Sin imports muertos ni funciones sin llamador (`workdir_*`,
  `tablas_de_dispositivos`, `componer_respuesta` tienen llamadores en
  smoke/tests).

## Lote 17 - Funciones procesos (FBs)

Ficheros: `funciones/procesos/crear.py`, `funciones/procesos/generar_prevision.py`,
`funciones/procesos/generar_prevision_crear.py`, `funciones/procesos/sincronizar.py`.

### L17-1 `[RESUELTO]` `procesos/sincronizar.py:649-650` con `:764-765` — sin cambios de N_MAX, los slots que solo existen en TIA no se borran
**Severidad: Alta** — regla: el sync aplica lo que dice el Excel, y el
resultado dice cual se confirmo.

`_reexportar` devuelve `("", "", "", "")` cuando `not hubo_n_max` (649-650),
porque "sin cambios de N_MAX no se vuelve a exportar nada". Ese tuple se
desempaqueta en `dcl_param, res_param, dcl_alm, res_alm = textos_sd` (764).

Con ambos textos vacios, `proc_slots_actuales` devuelve `None` (su guarda es
`if not dcl_text or not res_text`, `procesos/diferencias.py:64-65`) →
`_arrays_actuales` devuelve `{}` → `proc_mapa_apply(slot_map, {})`
(`procesos/sincronizacion.py:127-133`) **no puede generar las borraciones** de
los slots que estan en TIA y no en el Excel (esa logica necesita `actuales`).

Caso concreto (V21+, `ops_n_max == []`): TIA tiene el slot 5 con comentario y
el Excel no lo tiene. La prevision y `proc_resumen(arrays)` (calculado del
export original en `_preparar_operaciones:526-536`) cuentan `eliminados: 1`,
pero la transaccion queda "no ejecutada: los comentarios ya estaban al dia" y el
comentario de TIA **no se borra**. El job termina `ok`.

No hay test de esta ruta (`test_synchronizar.py` no cubre `hubo_n_max=False` en
V21).

**Correccion:** en `_reexportar`, si `not hubo_n_max`, devolver los textos del
export original (siguen en disco en `bloques_export`) via `leer_par_sd`, no la
tupla vacia.

### L17-2 `[RESUELTO]` `procesos/crear.py:511-516` — "revertida" tambien cuando el rollback fallo
**Severidad: Baja** — regla: el mensaje no puede contradecir el estado real.

El `except Exception` de `_importar` antepone "Importar proceso: revertida" y
llama a `estado_revertida` ("TIA no guardo nada") **tambien** cuando la
excepcion es un `TransaccionError` por commit+rollback fallidos o por
operacion+rollback fallido (`transaccion.py:89-92` y `:114-117`, cuyo mensaje
dice "el proyecto puede haber quedado a medias").

Caso concreto: el commit falla y el rollback tambien → el mensaje afirma
"revertida" sobre un proyecto posiblemente a medias.

Los tests (`test_crear.py:234,633`) solo cubren el fallo de operacion con
rollback correcto, donde "revertida" si es correcto.

**Correccion:** si `isinstance(exc, TransaccionError)`, no anteponer "revertida"
ni marcar `estado_revertida`; dejar que el mensaje de `exc` hable.

### L17-3 `[RESUELTO]` `procesos/generar_prevision.py:167-202` — salida anticipada con 5 pasos declarados y ninguno ejecutado
**Severidad: Baja** — regla: los pasos declarados deben ejecutarse (o el
trabajo no debe declararlos).

`job.empezar` declara cinco pasos (mapa, exportar, comentarios, n_max,
componer) y, sin escaneo fresco, la funcion retorna en `:202` antes de entrar
en ninguno: el trabajo termina `ok` con 5/5 pasos `pending` (faceplate al 0%).

Mismo patron en `generar_prevision_crear.py:205-222` + `:428-429` (8 pasos
pending tras "validar"). Es intencion segun el docstring (`:19-21`), pero el
contrato de pasos declarados frente a ejecutados lo senala.

**Correccion:** comprobar el escaneo antes de `job.empezar` y declarar entonces
una lista reducida (por ejemplo solo "validar"/"respuesta").

### L17-4 `[RESUELTO]` `procesos/sincronizar.py:159` — la validacion previa corre fuera de todo paso
**Severidad: Baja** — regla: los pasos declarados se ejecutan.

`_validar_previos` lanza (`:342`, `:348`) despues de `job.empezar` pero antes
del primer paso: sin escaneo fresco el trabajo falla con los 11 pasos en
`pending` en el faceplate.

`crear.py` pone la misma validacion **dentro** del paso declarado `"validar"`
(`crear.py:261`).

**Correccion:** envolver `_validar_previos` en un paso `"validar"` declarado, o
aceptarlo como patron y documentarlo.

### L17-5 `[RESUELTO]` `procesos/sincronizar.py:553` — parametro muerto `tabla` en `_aplicar_n_max`
**Severidad: Baja** — regla: codigo muerto.

El cuerpo (557-564) usa `operacion["tabla"]`; el parametro `tabla` (que
`_paso_n_max:589` rellena con `mapa.table_name`) no se lee nunca.

**Correccion:** borrar el parametro y su paso en la llamada.

### L17-6 `[RESUELTO]` `procesos/sincronizar.py:189-215` — un fallo tras la transaccion confirmada pierde el "que se confirmo"
**Severidad: Baja** — regla: el resultado debe decir que transacciones se
confirmaron.

Si la transaccion de N_MAX queda confirmada y luego falla `exportar_bloques` de
`_reexportar` o el `ValueError` de `confirmar_comentarios_array` en "editar",
el job termina en error con el texto crudo: el resumen de transacciones solo se
anade cuando falla una transaccion (`_transaccion`).

Mitigaciones reales: el faceplate guarda el detalle de `tx_n_max`
("confirmada: N N_MAX") y el docstring (`:14-16`) remite a el; el retry del sync
es idempotente (`cambiar_valor`).

**Correccion:** envolver los pasos 6-9 en un `try/except` que relance
`OperacionError` con `resumen_transacciones(transacciones)` al final, como hace
`_transaccion`. Dispositivos y entidades comparten este hueco.

### L17-7 `[RESUELTO]` `procesos/crear.py:298-301`, `generar_prevision_crear.py:231-236, 280-282`, `generar_prevision.py:397-401` — logica duplicada entre los FB de procesos
**Severidad: Media** — regla: DRY (norma 3 del repo).

Cuatro duplicaciones:

- (a) Extraccion identica de campos del manifest en `crear.py:298-301` y
  `generar_prevision_crear.py:231-236` (base/codigo/nombre/dependencias: las
  cuatro lineas copiadas).
- (b) Paso "copiar" (`rmtree` + `copytree`) duplicado en `crear.py:331-334` y
  `generar_prevision_crear.py:280-282`.
- (c) El hint "Cache de bloques del PLC no disponible..." escrito dos veces:
  `generar_prevision.py:397-401` inline y `generar_prevision_crear.py:70-74`
  como `HINT_SIN_ESCANEO`.
- (d) `_recalcular_prevision` casi identico en `procesos/sincronizar.py:783-815`
  y `dispositivos/sincronizar.py:397-431` (mismo `try/except` y mismo texto de
  aviso) — ya registrado como **L16-3**.

**Correccion:** `proc_datos_manifest()` en `plantillas.py` usado por los dos FB
de crear; mover `HINT_SIN_ESCANEO` a `generar_prevision.py` (ambos ya lo
importan); opcionalmente un helper comun de recalcular prevision.

### Verificado y correcto (sin hallazgos en el resto)

- **`crear.py`**: 12 pasos declarados y ejecutados en orden; la plantilla se
  resuelve y el manifest y los minimos se validan **antes** de clonar
  (`:163-178`); V21+ comprobada (`:280`); import completo en transaccion unica,
  con las tablas antes que los bloques; compilacion y escaneo fuera de la tx y
  absorbidos; sin escrituras ocultas; los temporales del workdir se limpian al
  empezar cada apply (`:332-333`, `:415-416`) y tras un fallo quedan como cache
  inspeccionable (reproducible, `.build_cache` esta en el gitignore).
- **La prevision si exporta de TIA**, pero solo a la cache
  `.build_cache/.../preview/` (patron establecido, lo hace igual
  `dispositivos/generar_prevision.py`), nunca a TIA ni a la carpeta de salida
  del apply. `componer_respuesta_sin_escaneo` no trae
  `db_param_name`/`db_present`/`table_present`, pero la SPA lo guarda
  (`ComentariosProceso.vue:125`, `:373`).
- **`generar_prevision_crear.py`**: cero llamadas a TIA (no hay portal en
  ninguna ruta); la plantilla se resuelve y valida (nombre, separadores,
  symlink, manifest, minimos) antes de copiar nada (`:436-437` antes de
  `:439`); `proc_generar_previstos` no escribe en disco (`plantillas.py:545`);
  la unica escritura es la copia de la plantilla a la cache del workdir y el
  dato de sesion en memoria.
