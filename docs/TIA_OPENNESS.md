---
description: "Contrato y trampas duraderas del SDK TIA Openness (siemens_tia_scripting): import_blocks, compile(), errores .NET pendientes, encoding, saltos de linea, fixtures."
read_if: "Tocar codigo que hable con TIA (tia_ops/, nucleo/tia/), escribir o comparar ficheros exportados por TIA, o cambiar fixtures de tests."
---

# TIA Openness: contrato y trampas

Conocimiento duradero no obvio del SDK `siemens_tia_scripting` y del formato de
los ficheros que exporta TIA. Lo que se deduce del codigo no se repite aqui.

## `import_blocks`: nunca pasar `target_folder_path`

Contrato de `PlcSoftware.import_blocks(import_root_directory,
target_folder_path)` (TIA V21):

- `target_folder_path=None` (default, **no pasar el argumento**): TIA hace
  match UPDATE recursivo y preserva la ruta relativa. Es el camino feliz.
- `target_folder_path=""` (string vacio explicito): TIA NO hace match UPDATE de
  bloques pre-existentes. Intenta CREATE y falla con "Import failed because an
  object with the name X already exists".

Regla: si el caller no pasa un valor no vacio, **omite** el parametro. Aplica a
`backend/zc_suite/tia_ops/importar.py` y a cualquier `import_*` posterior
(`import_plc_tags`, `import_data_types`, ...).

## Silenciar el log nativo de Siemens

El SDK escribe en stdout si no se le dice lo contrario. La API documentada es
global, no un logger de Python:

```
ts.set_logging(path = "c:\\ws\\tiascripting.log", console = False)
```

- `console=False` desactiva la salida por consola.
- `path` es la ruta completa del fichero de log del SDK.

Se llama justo despues de cargar el wrapper, dentro del hilo de TIA. No
inventar un `logging.getLogger(...)` para el SDK: no lo tiene.

## Errores .NET pendientes que matan el hilo

Cuando TIA Portal se cierra, `get_process_id()` puede devolver bien y dejar un
error .NET **pendiente**. Ese error no salta en la llamada: salta en la
siguiente operacion del hilo, que puede ser un `wait()` de Python. Sintoma:
`SystemError` en `threading.Event.wait` que tumba el hilo `zc-tia` y deja la
app zombi.

Reglas que salen de ahi:

- El hilo que habla con TIA **no puede morir**: cada iteracion va dentro de un
  `try/except BaseException`. Si algo falla, se anota con traceback, se da el
  portal por perdido y el hilo sigue.
- Tras cualquier llamada al SDK, **fuerza una operacion trivial** (leer un
  atributo del resultado, un `if`) dentro del mismo `try`. Si hay un error
  pendiente, salta ahi y no en el siguiente sitio aleatorio del hilo.
- El estado de la conexion **no se deduce del portal guardado**: si el hilo
  que lo poseia ha muerto, la conexion no vale.
- Al reabrir, **verifica el portal guardado antes de devolverlo**. Si esta
  muerto, se descarta y se engancha de nuevo.

Aplica a `backend/zc_suite/nucleo/tia/servicio.py` (`pid_del_portal`, `_bucle`,
`_verificar_conexion`, `abrir_portal`).

## `compile()` devuelve un `ExecutionResult`, nunca un booleano

Comprobado contra TIA (V18 y V21). El manual de Openness no lo documenta bien:
§2.29.4 no dice nada y §2.2.11 afirma "True si hay errores", que es la
semantica antigua.

- `block.compile()` y `plc.compile_software()` devuelven un `ExecutionResult`
  del SDK. **Un objeto es siempre verdadero**: hacer `bool(resultado)` cuenta
  como "con errores" todo lo que compila. `main` tenia ese bug y en V21 el sync
  avisaba de "10 bloques con errores" con los 10 DBs compilados y sin errores.
- El `ExecutionResult` trae `get_result_state()` (0 sin errores, 20 con
  errores), `get_errors()`, `get_warnings()`, `get_information()` y
  `get_all_messages()`. Los mensajes son textos de TIA, por ejemplo
  `"ZC_PLC_STD > Program blocks > DB_NO_OK (DB5) > Interface > Data type Boo
  is unknown."`. La ultima linea es el resumen
  `"Compiling finished (errors: 1; warnings: 0)"`, no un error.

Como se decide si hay errores:

- Si el resultado trae `get_errors()`, hay errores si devuelve alguno.
- En un bloque, ademas, si sigue sin ser consistente tras compilar
  (`is_consistent()`, si documentado): es el respaldo si el SDK cambia.
- Si un SDK antiguo devolviera un booleano real, en el PLC se toma como
  "True = errores" (§2.2.11); en un bloque se ignora y manda
  `is_consistent()`.

**Nunca `bool()` sobre el resultado de compilar.** Aplica a
`backend/zc_suite/tia_ops/compilar.py` y a cualquier codigo nuevo que compile.

## Editar propiedades de un bloque en SimaticSD

`Title`, `Comment`, `Author` y `Version` no son propiedades del SDK: solo
existen en el par `.s7dcl`/`.s7res` que exporta TIA (V21+). Editarlas es
**offline**: exportar, editar el fichero en disco e importar.

- La exportacion **debe** conservar la estructura de carpetas de TIA
  (`keep_folder_structure=True`): al reimportar, TIA hace match UPDATE por
  nombre conservando la ruta relativa; con la exportacion plana el bloque
  acabaria en la raiz del PLC.
- El reimport va **sin `target_folder_path`** (ver arriba) y en su **propia
  transaccion**: el renombrado en linea (`set_property`) y el import de las
  propiedades son dos transacciones distintas. Si la segunda falla, la primera
  ya esta confirmada y no se deshace.
- La exportacion va **por el nombre nuevo**: el bloque se renombra en linea
  antes de exportar, y el fichero exportado lleva ya el nombre nuevo.
- Solo se exportan los bloques con cambios offline: un lote con 100 bloques
  en el editor y uno con `Title` editado exporta e importa uno.
- `Title` y `Comment` son **identificadores MLC** (`S7_BlockTitle :=
  "MLC_xxx"`): el texto va en el `.s7res`. Si la entrada MLC ya existe, se
  reescribe su texto; si no, se crea una entrada nueva. `Author` y `Version`
  son literales de la cabecera (`S7_Author`, `S7_Version`).
- Editar el par es **edicion textual**: no se reserializa el YAML, para que el
  resto del fichero quede byte a byte igual.

Aplica a `backend/zc_suite/simatic/sd/propiedades.py` (lectura y escritura) y
a `backend/zc_suite/nucleo/funciones/bloques/aplicar.py` (el FB que ordena las
fases).

## El commit de la transaccion puede fallar por un error que no es del commit

TIA puede fallar **por dentro** de una operacion (por ejemplo un import) sin
lanzar en la llamada. La transaccion queda envenenada y el commit falla con:

```
OpennessAccessException: Error when calling method 'CommitOnDispose'...
Commit of a Transaction is not allowed after an exception is thrown due to
potential project data corruption
```

El `CommitOnDispose` es el **sintoma**. El motivo real lo escribe TIA en el
**log nativo del SDK**, no en el log de la app:

- El SDK escribe su log donde se le diga: `ts.set_logging(path=..., console=False)`
  (`nucleo/tia/servicio.py::silenciar_log_nativo`). La app lo pone en
  `%TEMP%\zc_tia_scripting.log`.
- Ese fichero es el unico sitio donde se ve por que TIA rechazo algo.

Aplica a `backend/zc_suite/nucleo/tia/transaccion.py` (que registra el fallo
del commit con su traceback) y a cualquier import de bloques o de tablas.

## `pythonnet` no hace falta

El `.pyd` de `siemens_tia_scripting` es autonomo: trae su propia integracion
con .NET y carga el CLR sin `pythonnet` instalado. Verificado en un venv limpio
con solo la wheel de Siemens. No anadir `pythonnet` a las dependencias ni a los
hiddenimports de PyInstaller.

## Encoding y saltos de linea de los ficheros exportados por TIA

- `.s7res`: utf-8-sig (BOM).
- `.s7dcl`: utf-8-sig (BOM) tambien. Los dos exportados por TIA llevan BOM:
  verificado en `tests/fixtures/source/Bloques/DB2000_ED.s7dcl` y `.s7res`
  (primeros bytes `ef bb bf`).
- `.scl`, `.xml`: utf-8 puro (sin BOM).
- **Los saltos de linea se fijan, no se heredan del sistema.** TIA exporta con
  CRLF y la paridad byte a byte con `main` depende de eso: los `.s7dcl` y los
  `.s7res` se escriben con `newline=SD_NEWLINE` (`\r\n`) en
  `simatic/sd/comentarios_array.py`. Un `write_text()` nuevo sin `newline`
  cambia el resultado entre Windows y Linux.
- El XML se serializa con ElementTree, que devuelve los saltos tal cual los
  leyo: el fichero de entrada manda.

## Los fixtures se comparan byte a byte

`tests/fixtures/**` esta marcado con `-text` en `.gitattributes`: git no
convierte sus bytes, ni al añadir ni al sacar. Los fixtures de `expected/`
guardan exactamente lo que produce la app, con CRLF.

- Si se cambia un fixture: `git add --renormalize tests/fixtures` y comprobar
  que los tests de paridad siguen verdes.
- Con la regla `-text` en vigor, el indice guarda lo que hay en el disco: si el
  disco tiene LF y el indice CRLF (o al reves), la paridad se rompe en cuanto
  alguien hace checkout en otro sistema.
- Los helpers compartidos entre tests van como **fixtures** de `conftest.py`,
  no como funciones importadas: los modulos hermanos de test no son
  importables de forma fiable en modo importlib de pytest.

## Cero codigo sucio

NUNCA dejar `.pyd` / `.dll` de Siemens en el arbol de trabajo. Se stagean en
`tempfile.mkdtemp()` con el nombre canonico `siemens_tia_scripting.pyd`. Lo
mismo con las DLLs nativas. `vendor/` esta en `.gitignore` a proposito: son
binarios propietarios de Siemens.

## Restaurar archivos desde git en PowerShell rompe el BOM

NUNCA usar `>` de PowerShell para restaurar archivos de un commit git. Usar
siempre:

- La herramienta de write del agente (escribe UTF-8 sin BOM).
- `git show` + Python (lee bytes, decodifica, escribe UTF-8 sin BOM).
- O `git checkout <commit> -- <path>` desde el repo (respeta el encoding
  original).

Si el archivo restaurado se ve como `Bin 12796 -> 27120 bytes` en
`git diff --stat`, esta es la causa.
