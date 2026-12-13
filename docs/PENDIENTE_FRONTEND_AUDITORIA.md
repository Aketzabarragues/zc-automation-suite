# Pendientes de frontend de la auditoria

Lista de lo que queda para el lote de UI. No es un informe de la auditoria:
es lo que hay que arreglar en `frontend/`, con fichero y linea, el escenario
concreto, el arreglo mas pequeno y lo que pasa si se omite. La mitad de
backend del hallazgo del numero de bloque ya esta hecha (validacion de
`Number` en `tia_ops/bloques.py`, el FB `aplicar` y la ruta `editar`): lo que
queda aqui es de las vistas y los stores.

## 1. El editor manda numeros invalidos al backend

**Fichero y linea:** `frontend/src/nucleo/vistas/EditorBloques.vue:307` y
`:319` (`guardarValor`).

**Que es:** `guardarValor` guarda el cambio de `Number` con `Number(valor)`:
con `valor = ""` sale 0 y con `valor = "abc"` sale NaN. `JSON.stringify` no
sabe serializar NaN y lo convierte en `null`: el body llega al backend con
`{"Number": null}`.

**Problema:** el operario borra el numero de un bloque (o escribe letras) y
da Aplicar. Con el body actual el backend recibia `null` y, antes del fix de
backend, TIA se quedaba con el texto `"None"` como numero de bloque y el
trabajo terminaba en ok. El backend ya lo rechaza con un 400, pero el caso
`"" -> 0` sigue colandose: 0 es un numero de bloque valido, asi que un campo
vacio renumeraria el bloque a 0 sin que el operario lo haya pedido.

**Fix:** en `guardarValor`, para el campo `Number`: si `String(valor).trim()`
esta vacio o `!Number.isFinite(Number(valor))`, no guardar el cambio y avisar
al operario en la vista (mensaje junto al campo o aviso del store). No hace
falta tocar nada mas: `0` escrito a proposito (`"0"`) sigue siendo valido.

**Si se omite:** el editor sigue mandando `null` (que el backend rechaza con
un 400 que llega tarde y sin contexto de campo) y `""` como `0` (que el
backend acepta y renumera el bloque sin querer).

## 2. Seleccionar un PLC que falla deja el arbol del PLC anterior

**Fichero y linea:** `frontend/src/nucleo/stores/plc.js:129-145`
(`seleccionar`).

**Que es:** cuando el job de escaneo falla (`job.estado !== "ok"` o la
excepcion del `catch`), el store pone `this.error` y sale, pero no limpia
`bloques`, `tablas` ni `tipos`. `this.seleccionado = nombre` ya se habia
actualizado antes (linea 130).

**Problema:** el operario selecciona el PLC-B, el escaneo falla, y la
cabecera muestra PLC-B como seleccionado mientras el arbol de abajo sigue
mostrando los bloques, tablas y tipos del PLC-A. Los datos no corresponden
con la seleccion, y una operacion lanzada desde esa vista trabajaria sobre
bloques que no son del PLC elegido.

**Fix:** llamar a `this.aplicarEscaneo(null)` en la rama de error
(`job.estado !== "ok"`) y en el `catch`. `aplicarEscaneo(null)` ya vacia las
tres listas.

**Si se omite:** la vista queda con datos muertos del PLC anterior bajo una
cabecera nueva; el operario no puede darse cuenta de que el escaneo fallo
mirando el arbol.

## 3. Esperar un trabajo no tiene timeout: la UI se congela para siempre

**Fichero y linea:** `frontend/src/nucleo/stores/trabajos.js:96-107`
(`esperar`).

**Que es:** `esperar(job_id)` devuelve una promesa que solo se resuelve
cuando el backend emite el evento `job` de ese trabajo. No tiene timeout ni
rechazo: si el evento nunca llega, la promesa pende para siempre.

**Problema:** el backend se cae a mitad de un trabajo (crash, o el hilo de
TIA muere): el evento `job` nunca llega, el `await` de `plc.js` y de las
vistas no termina, y los flags `ocupado`, `aplicando` y `generando` se quedan
en `true` permanentemente. Toda la UI queda bloqueada y no hay salida salvo
recargar la pagina (F5), que ademas pierde el estado en curso.

**Fix:** dar a la promesa un timeout holgado (varios minutos, para no cortar
trabajos legitimos como compilar o exportar en SimaticSD) que resuelva con
`{job: job_id, estado: "error", error: "El trabajo no termina: el backend no
responde."}` y que borre su entrada de `ESPERAS` al resolverse (tanto por
timeout como por evento).

**Si se omite:** cualquier caida del backend a mitad de un trabajo deja la
UI colgada sin salida; el operario no sabe si el trabajo sigue vivo en TIA.

## 4. Los botones Conectar/Desconectar nunca se deshabilitan

**Fichero y linea:** `frontend/src/nucleo/vistas/Plc.vue:42,45`.

**Que es:** `puedeConectar` y `puedeDesconectar` se calculan con
`!tia.ocupado`, pero el store `tia` (`frontend/src/nucleo/stores/tia.js`) no
tiene campo `ocupado`: `tia.ocupado` es siempre `undefined` y `!tia.ocupado`
siempre `true`.

**Problema:** mientras hay un trabajo de conectar o desconectar en curso,
los botones siguen activos. El operario puede volver a pulsar y encolar un
segundo trabajo que el backend rechaza con 409, sin que la UI lo explique:
la sensacion es que el boton no hace nada.

**Fix:** usar el campo que ya existe en el store: el evento `tia` trae
`trabajo_actual`, asi que `puedeConectar` y `puedeDesconectar` pueden
comprobar `!tia.trabajo_actual`. No hace falta un campo nuevo en el store.

**Si se omite:** dobles clics en Conectar/Desconectar encolar trabajos que
el backend rechaza con 409 y la UI no dice por que no pasa nada.

## 5. Estado muerto: ultimoJob, historial y el getter esperando

**Fichero y linea:** `frontend/src/nucleo/stores/trabajos.js:43-79` y
`frontend/src/nucleo/eventos.js:113`.

**Que es:** `ultimoJob` e `historial` se escriben en `aplicar` con cada
evento `job`, y el getter `esperando` del objeto de eventos existe, pero no
los lee nadie en todo `frontend/src`. Lo que si se lee es `terminados`
(lo usa `esperar`).

**Problema:** no es un bug, es codigo muerto: estado que se computa y se
guarda en cada evento sin lector. Invita a creer que la UI muestra un
historial de trabajos (no lo hace) y ensucia los stores para el lote de UI.

**Fix:** borrar `ultimoJob` e `historial` (y sus escrituras en `aplicar`) y
borrar el getter `esperando`. Conservar `terminados`: `esperar` lo lee. Si
luego se quiere historial en la UI, es una funcion del lote de UI, no forma
parte de esta limpieza.

**Si se omite:** nada se rompe; el coste es ruido de mantenimiento y la
ilusion de que existe un historial de trabajos en la app.