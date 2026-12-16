---
description: "Comparativa tecnica y arquitectonica entre el estado pre-rewrite (commit b4112117, arquitectura vieja con core/ y areas/) y el estado actual (0dc5c595, backend/zc_suite/ + frontend/ con Vue y shadcn-vue): metricas duras, capas, concurrencia con TIA, logs, frontend y balance de deuda."
read_if: "Evaluar que se gano y que se perdio con la reescritura del backend y la migracion a shadcn-vue; preparar la comparativa contra TIA Portal real; justificar decisiones de arquitectura frente a la version anterior."
---

# Comparativa: antes del rewrite vs estado actual

Dos estados comparados, mismo repositorio, historia lineal:

| | Estado | Commit | Ubicacion |
|---|---|---|---|
| **PRE** | Arquitectura vieja: `core/`, `areas/`, `main.py`, SPA en JS plano | `b4112117` (2026-11-10) | worktree `/tmp/zc-pre-rewrite` (temporal, ya retirado) |
| **ACTUAL** | `backend/zc_suite/`, `frontend/` con Vue 3 y shadcn-vue | `0dc5c595` (2026-12-16) | rama `feature/ui-shadcn-puro` |

El commit `b4112117` es el ultimo con la arquitectura vieja intacta. El siguiente,
`81fc3b6a` ("chore: borra la arquitectura vieja"), la borra y dice en su mensaje que
*"el codigo viejo queda solo en la rama main"*. La rama `rewrite/arquitectura-simple`
ya no existe; su historia sigue en la cadena de `main`.

---

## 1. Resumen ejecutivo

**El rewrite gano una invariante que antes no existia: un solo hilo, un solo trabajo,
una transaccion por contexto.** Antes habia dos hilos residentes (un dispatcher de jobs y
un worker RPC con cola de comandos) mas un hilo daemon nuevo por cada step, con la
regla de no tocar el portal COM desde fuera del hilo de TIA sostenida solo por
docstring. Ahora esa regla la hace cumplir el codigo: leer el portal desde el hilo
equivocado lanza `FueraDelHiloError` (`nucleo/tia/servicio.py:467`). El rollback
transaccional no es nuevo (existia en `core/infrastructure/tia/tia_cmd_batch.py:64`),
pero si su elevacion a contrato de trabajo: `with transaccion(job, texto)` lo ejecuta
todo, distingue el fallo de la operacion del fallo del commit y anota el estado de
cada transaccion en el resumen del sync.

**La migracion a shadcn-vue gano un sistema de diseno y tests de frontend, que antes
no existian.** El pre-rewrite tenia cero tests JS y una SPA sin router servida con
Vue ESM vendored a pelo. Hoy hay 342 `it()` en 27 specs, cuatro guards que hacen
cumplir la arquitectura automaticamente, y 30 primitivos de los que 29 son puros.

**La complejidad nueva es real y se concentra en dos puntos.** (1) El frontend
necesita Node 22, `npm ci` y `npm run build` para empaquetar, donde antes no habia
build step. (2) El CSS de los paquetes esta vendorizado a mano en `frontend/src/assets/`
(1.224 lineas): cada `npm install` de version nueva obliga a recopiarlo, y
`npx shadcn-vue add` reintroduce imports prohibidos que hay que quitar a mano.
La dependencia npm muerta (`vue-router`, sin ningun consumidor: el shell cambia de
vista por estado, no por URL) y la duplicacion de paquetes de iconos
(`lucide-vue-next` + `@lucide/vue`) se resolvieron en la pasada de limpieza
(`e92c690b`).

**Veredicto por bloque:** el backend es un avance claro y defendible. El frontend
es un avance claro en mantenibilidad a cambio de un coste de build que hay que
vigilar. La deuda que queda es de empaquetado y de verificacion en vivo, no
estructural ni visual: los colores de dominio ya salen de tokens semanticos y las
tarjetas del area siguen el patron puro de las vistas del nucleo (`0dc5c595`).

---

## 2. Metricas duras

| Metrica | PRE `b4112117` | ACTUAL `0dc5c595` | Delta |
|---|---:|---:|---|
| Ficheros Python de produccion | 158 | 97 | -39 % |
| Lineas de Python de produccion | 32.479 | 20.103 | -38 % |
| Clases (`^class`) | 120 | 50 | -58 % |
| Funciones y metodos (`^\s*def`) | 787 | 639 | -19 % |
| Ficheros de test Python | 166 | 84 | -49 % |
| Lineas de test Python | 37.289 | 28.343 | -24 % |
| Casos `def test_` de backend | 1.405 | 1.167 | -17 % |
| Frontend (ficheros / lineas) | 42 / 11.760 | 250 / 22.303 | +495 % ficheros / +90 % lineas |
| Tests de frontend | 0 | 27 specs / 342 `it()` | nuevo |
| Dependencias Python de runtime | 7 (en `requirements.txt`) | 6 (en `pyproject.toml`) | -1 |
| Dependencias Python de dev | 1 fichero | 3 (`dev` + `build`) | +2 |
| Dependencias npm | 0 | 17 (9 runtime + 8 dev) | +17 |
| Linter | ninguno | ruff, 11 familias de reglas | nuevo |
| Tests de humo contra TIA | no existen | 14 ficheros en `scripts/smoke/` | nuevo |
| `vendor/` versionado | 24 ficheros | 0 | -24 |

### Reparto del codigo de produccion (ACTUAL)

| Subcarpeta | Ficheros | Lineas |
|---|---:|---:|
| `nucleo/` (app, web, tia, funciones) | 32 | 5.167 |
| `areas/alimentacion/` | 42 | 10.815 |
| `simatic/` (ml, sd) | 12 | 2.300 |
| `tia_ops/` | 9 | 1.773 |
| raiz (`errores.py`, `__init__.py`) | 2 | 48 |
| **Total** | **97** | **20.103** |

### Reparto del codigo de produccion (PRE)

| Subcarpeta | Ficheros | Contenido |
|---|---:|---|
| `core/composition/` | 9 | dispatcher OB1, base de FBs, registro de areas |
| `core/infrastructure/` | 23 | config, log, TIA (loop + 8 modulos de comandos) |
| `core/helpers/` | 17 | bloques, SimaticML, SimaticSD, caches |
| `core/web_server/` | 12 | app Flask + 9 routers |
| `core/runtime/` | 10 | caches, buffers, SSE |
| `core/data/` | 6 | dataclasses del worker |
| `core/launcher/` | 3 | supervisor, bandeja, icono |
| `areas/alimentacion/` | 76 | datos, frontend, 9 FBs, parsers |
| `main.py` | 1 | arranque |

### Evolucion intermedia

| Tramo | Commits | Ficheros tocados | Lineas |
|---|---:|---:|---|
| Rewrite: `b4112117` -> `d39a4151` (merge en main) | 327 | 746 | +69.490 / -116.224 |
| shadcn-vue + auditorias: `d39a4151` -> `0dc5c595` | 223 | 402 | +34.506 / -4.858 |

El primer tramo es el que borra: 116.224 lineas frente a 69.490 anadidas. El segundo
tramo es el que construye encima: casi todo anadido, muy poco borrado. El tramo
shadcn-vue se desglosa en migracion de vistas a primitivos, auditoria del backend
(118 hallazgos), auditoria del frontend (51 hallazgos), auditoria de logs, consola a
pagina completa, el rediseño del editor de bloques, la limpieza de dependencias y los
tokens semanticos.

---

## 3. Comparativa arquitectonica

### 3.1 Backend: simplificacion estructural

**Lo que sobraba en `core/`**

| Abstraccion | Donde | Que era |
|---|---|---|
| Dispatcher OB1 | `core/composition/plc_engine.py:56` | Cola de jobs (`_job_queue`, `:70`) + hilo `plc-ob1` (`:237`) que ejecutaba un FB entero |
| Maquina de estados de FB | `core/composition/plc_function_base.py:58` | Estados discretos `nStep` (0/10/20/95/98/99), steps declarados con decorador `@step`, una clase `*Context` por FB |
| Worker con cola de comandos | `core/infrastructure/tia/tia_loop.py:42` | `SyncTIAClient`: cola FIFO RPC (`_cmd_queue`, `:63`), `submit_and_wait()` (`:131`), 27 comandos en 8 ficheros `tia_cmd_*.py` |
| Registro de areas por plugins | `core/composition/app_area_registry.py:48` | `AreaSpec` con hooks opcionales (`contributes_routers`, `contributes_tia_commands`, ...) y descubrimiento por `pkgutil` |
| Capas de runtime | `core/runtime/`, `core/data/` | `AppCache` con protocolo de caches por area, buffers de log/progress, 7 publishers de SSE |

**Como quedo**

| Pieza PRE | Equivalente ACTUAL |
|---|---|
| `Engine` + `_job_queue` + hilo `plc-ob1` | `nucleo/tia/servicio.py:186` `ServicioTIA`: un hilo `zc-tia`, un solo slot `_pendiente` (`:226`), `OcupadoError` si ya hay trabajo (`:408`) |
| `FunctionBase` + `@step` + `nStep` + `*Context` | Funciones planas en `nucleo/funciones/<dominio>/<verbo>.py` con `job.empezar(titulo, pasos)` + `with job.paso(nombre)`. Sin clases, sin decorador, sin Context |
| `SyncTIAClient` + 27 comandos RPC | `tia_ops/` con 9 modulos y 0 clases: llamadas directas al portal desde el hilo dueno |
| `AreaRegistry` + `AreaSpec` | Lista `AREAS` explicita en `nucleo/app/main.py:65`, sin descubrimiento ni hooks opcionales |
| 7 publishers de SSE | 4 tipos de evento: `progress`, `job`, `log`, `tia` |

La caida de clases (120 -> 50) es la senal del cambio: desaparecen las 11 jerarquias
de FB con sus Context, el Engine, el SyncTIAClient, el registry de areas y los
dataclasses del worker. Lo que queda son datos y funciones.

### 3.2 Concurrencia con TIA Portal

Este es el cambio de mayor riesgo del rewrite y el que mas benefició.

| Aspecto | PRE | ACTUAL |
|---|---|---|
| Hilos de TIA residentes | 2 (`plc-ob1` + `tia-loop`) | 1 (`zc-tia`) |
| Hilos transitorios | 1 daemon por step, con `join(timeout=300 s)` y abandono del hilo si expira (`plc_function_base.py:429`) | 0 |
| Saltos de hilo por operacion TIA | 3 (router -> OB1 -> step -> worker) | 0: el trabajo entero corre en el hilo dueno del portal |
| Colas | 2 (jobs + comandos RPC con `response_queue` propia) | 0: un slot, se rechaza con 409 si esta ocupado |
| Acceso al portal COM | por convencion: solo el docstring de `tia_loop.py:216` lo prohibia | **forzado por codigo**: `FueraDelHiloError` en `servicio.py:467` |
| Cancelacion | `threading.Event` comprobado solo en fronteras de step; un step en curso no se interrumpia y su hilo podia seguir mutando estado | `CanceladoError` antes de empezar cada `job.paso()` (`job.py:210`); sin hilos zombie |
| Rollback transaccional | existia, pero como comando del worker (`tia_cmd_batch.py:64`); cada FB montaba sus lotes a mano | `with transaccion(job, texto)` (`transaccion.py:50`): start -> yield -> end, rollback automatico, y mensaje que distingue operacion / commit / rollback fallido |
| Vida del hilo | crash del worker -> estado ERROR y re-attach manual con heuristica COM | el bucle no puede morir (`servicio.py:271`), ping de vida cada 10 s, los escaneos se invalidan al perder el portal |

**Lo que no era verdad antes:** la regla "solo el hilo de TIA toca el portal" era un
comentario. Los FBs recibian el `tia_client` por constructor y podian llamar a lo que
quisieran; la seguridad venia de una convencion y de un re-attach defensivo con
heuristica COM/RPC (`tia_loop.py:383-438`). Ahora es una excepcion tipada.

### 3.3 Fronteras de capa y errores

**PRE**: no existia una jerarquia de errores propia. Los unicos tipos eran
`FBBusyError(RuntimeError)` y un par de `ValueError` duplicados en dos ficheros de
crear-proceso. Los errores se propagaban como cadenas (`error_msg` en
`plc_function_base.py:105`) y el worker devolvia diccionarios `{"ok": False, ...}`
(`tia_loop.py:116`). Los routers Flask devolvian `{"ok": False}` directamente, en
decenas de sitios. Un `ok: False` no distinguia "no habia nada que hacer" de "fallo".

**ACTUAL**: la jerarquia es explicita y cada error tiene dueño.

```
Exception
└── ZCError              errores.py:18          fallo esperado de la app (warning, sin traceback)
    ├── OperacionError   errores.py:22          fallo esperado de una operacion
    └── TIAError         nucleo/tia/errores.py:20
        ├── OcupadoError           :24          HTTP 409
        ├── SinPortalError         :28
        ├── SinProyectoError       :32
        ├── CanceladoError         :36
        ├── TransaccionError       :40          distingue operacion vs commit
        └── FueraDelHiloError      :48
```

`ZCError` vive en la raiz del paquete para que la logica pura de los dominios pueda
lanzar fallos esperados sin depender de TIA (`errores.py:12-13`). El consumidor
distingue los casos: `CanceladoError` -> estado `cancelado`; `ZCError` -> warning sin
traza; cualquier otra -> `logger.exception` con traza (`servicio.py:541-566`).

Quedan solo **dos** `{"ok": False}` en todo el backend
(`backend/zc_suite/areas/alimentacion/sincronizacion_comun.py:262` y `:270`), y estan
justificados: son la compilacion posterior al commit. La transaccion ya esta
confirmada; lanzar excepcion perderia un sync ya aplicado. Es el hallazgo L11-2 de la
auditoria, con decision documentada.

**Lo que la auditoria encontro y quedo cerrado.** `docs/AUDITORIA_BACKEND.md`
documenta **118 hallazgos en 73 ficheros**, en 17 lotes: 11 de severidad Alta, 30
Media, 77 Baja. Por categoria: A) concurrencia/STA 14, B) validacion/errores 30,
C) arquitectura/capas/DRY 35, D) integridad de ficheros TIA 28, E) logica de dominio 11.
Por bloques: P1 (dano a datos o al proyecto del operario, 12 puntos), P2 (el
operario recibe informacion falsa, 8), P3 (entradas sin filtrar, 15), P4 (limpieza,
 subdividido en P4-A robustez/concurrencia y P4-B DRY y codigo muerto).

Los tres defectos de mayor dano quedaron resueltos: el borrado de dispositivos y
imports de ejecuciones anteriores (L13-1 + L4-1, `rmtree` con `ignore_errors=True`),
las celdas vacias del Excel que llegaban a TIA como 0 (L12-1 + L14-1 + L17-1) y el
`Name` nulo que se escribia como "None" con saltos de linea que rompian el `.s7dcl`
(L5-1 + L10-1).

**Quedan abiertos dos puntos**, ambos marcados como decision del operario
(`docs/AUDITORIA_BACKEND.md:291-296`): L7-5 (`abrir_proyecto` en `tia_ops/proyecto.py`
sin llamador en produccion) y L2-7 (dos instancias compartiendo `zc.log`, que pide
mutex o log por PID).

### 3.4 Logs y observabilidad

**PRE: dos sistemas conviviendo con duplicacion manual declarada en el propio
modulo.** `core/infrastructure/log/log_web_bridge.py:10-17` dice literalmente
*"hoy coexisten con duplicacion manual en los FBs: `self._log.info(...)` # web;
`logger.info(...)` # archivo"*. El canal 1 era `logging` con `RotatingFileHandler` a
`zc.log` en DEBUG; el canal 2 era `LogBuffer`, un buffer circular en memoria con
`maxlen` 200 que publicaba por SSE y servia un snapshot por HTTP. Los niveles eran
libres y se inyectaban metodos al tipo `Logger` con monkey-patch (`web`=25, `ok`=26).
El handler del buffer solo capturaba desde nivel 25, asi que **INFO y DEBUG nunca
llegaban a la consola del operario**. El SSE tenia 7 tipos de evento.

**ACTUAL: un solo pipeline.** `logger.*` -> fichero DEBUG rotado + consola + bus SSE.

```
logger.*  (o Job.log, que emite con logger.log)
  -> nucleo/app/logs.py:147     handlers de fichero y consola
  -> nucleo/tia/eventos.py:309  HandlerEventos
       normalizar_nivel() -> ("info"|"success"|"warning"|"error")
  -> nucleo/tia/eventos.py:169  BusEventos (4 tipos, cola acotada por suscriptor)
  -> GET /api/eventos  (SSE)
  -> frontend/src/nucleo/eventos.js:124  -> stores/logs.js -> vistas/Logs.vue
```

El vocabulario del nivel es cerrado (`info`, `success`, `warning`, `error`), el
nivel propio `OK` (26) es el que registra un trabajo que termina bien, y el `detalle`
es lo que el emisor pone o el traceback de la excepcion. La cola del bus esta acotada
por suscriptor y su politica de descarte nunca expulsa `job` ni `tia` (si `progress`,
y expulsa `log` antes).

**El episodio que revela el riesgo del modelo nuevo.** El rewrite introdujo al
principio un segundo punto de entrada al bus: `Job.log` publicaba directo a SSE
saltandose `logging`. Medido en `docs/AUDITORIA_LOGS.md`: 15 pares `logger.warning` +
`job.log` con el mismo texto, cada aviso dos veces en consola; lo que salia solo por
`job.log` nunca llegaba a `zc.log`; y el fallo de un job se registraba tres veces.
El fix (`58e72462`) fue pasar `Job.log` por `logger.log` y registrar el fallo una sola
vez en `servicio._ejecutar`.

La leccion: el pre-rewrite no tenia ese bug concreto, pero tenia la misma raiz: mas
de una ruta de salida al operario sin gobierno.

### 3.5 Frontend: UI, sistema de diseno y estado

**Como se montaba antes.** Sin build step y sin router. Vue 3 vendored como ESM
(`core/web_server/static/js/vendor/vue.esm-browser.prod.js`, 168 KB servido a pelo) y
el enrutado era **estado en el store**, no URL: `store.topLevelView` y
`store.currentView`, con render por `<component :is>` (`main.js:183-200`). Las vistas
del area se cargaban por manifest: el backend servia `/api/v1/areas/<id>/manifest` y
el cliente hacia `import()` dinamico (`manifest.js:53-90`), con un orden critico
documentado: registrar los componentes **antes** de cambiar de vista, o la SPA queda
en blanco (`main.js:57-72`). La SPA ya usaba Tailwind v4 (compilado offline con el
binario `tailwindcss-extra` a un `styles.css` de 33 KB en una linea), con 25 tokens
propios de tema "Industrial Claro" y **cero CSS escrito a mano**.

El frontend pre-rewrite se repartia en dos carpetas: `areas/alimentacion/frontend/`
(25 ficheros, 6.257 lineas: componentes, `manifest.js`, `lib/`) y
`core/web_server/static/` (17 ficheros, 5.503 lineas: `index.html`, `store.js`,
`api.js`, vistas del shell). En el actual todo cuelga de `frontend/src/`: 250
ficheros y 22.303 lineas, de las que 4.989 son los primitivos vendorizados, 1.224
el CSS de los paquetes y 16.090 el codigo de aplicacion propio (vistas, stores,
helpers y sus tests).

**Como quedo.** Vite empaqueta, minifica y tree-shakea; las areas se recogen con
`import.meta.glob` (`frontend/src/areas/index.js:9`) y ya no hay manifest ni loader en
runtime.

| Bloque | PRE | ACTUAL |
|---|---|---|
| Primitivos | ninguno (markup propio con utilidades Tailwind) | 30 directorios / 180 ficheros / 4.989 lineas, **29 puros**; el unico adaptado es `table/Table.vue:14-16` (sin `overflow-x-auto`, porque rompe el `thead sticky`) |
| Tokens | 25 tokens propios de tema ("Industrial Claro") | tema de fabrica shadcn + tokens propios `--success`, `--warning`, `--primary-texto` y `--destructive-texto`, con contraste verificado AA en claro/oscuro: success **5.7:1 / 8.1:1**, warning **5.6:1 / 8.4:1**, primary-texto **6.82:1 / 6.20:1** y destructive-texto **4.70:1** sobre `bg-destructive/10` (`style.css:107-108`, `:151-152`) |
| Estados vacios | `div` con clases propias | primitivo `Empty`, usado en 9 ficheros |
| Consola de logs | `<footer class="h-36">` fijo en **todas** las vistas del area (`main.js:287`) | pagina completa `nucleo/vistas/Logs.vue` (239 lineas) con filtro por nivel, desde el boton del topbar (`ShellTopbar.vue:7`) |
| Faceplate de progreso | panel fijo en el sidebar | toast flotante (`vue-sonner`) |
| Estado | `store.js` de **1.422 lineas**, un `reactive` global con todo | 7 stores de Pinia de nucleo (715 lineas) + 6 de area (1.454) + `eventos.js` (187) |
| Previsiones | replicadas en 4 vistas-monolito (`Dispositivos.js` 465, `Entidades.js` 487, `ProcesosSyncView.js` 771, `ProcesosCrearView.js` 832) | helper comun `frontend/src/areas/alimentacion/stores/_prevision.js` (148 lineas): `previsionVigente`, `hidratarPrevision`, `generarPrevision`, `aplicarPrevision`, con las diferencias por parametro |
| Transacciones (frontend) | logica de color repetida | `transacciones.js` (13 lineas): `claseDeTransaccion(estado)` |
| Tests JS | **0** | 27 specs / 342 `it()` |

**Los cuatro guards.** Son la traduccion automatica de las reglas de composicion, y
cada uno protege un fallo concreto que ya ocurrio:

| Guard | Que garantiza | Que fallo evita |
|---|---|---|
| `imports_guard.spec.js` | todo `@import` en `src/**/*.css` es local o `tailwindcss`, y ningun `.vue` ni `.js` de `src/` importa de `lucide-vue-next` | en Windows `@tailwindcss/vite` resuelve los imports con `enhanced-resolve` sin la condicion `style`, y `shadcn-vue` solo exporta su CSS con esa condicion: el arranque roto con `Can't resolve 'shadcn-vue/tailwind.css'`; y dos librerias de iconos duplicaban el mismo set por dos rutas de import |
| `controles_guard.spec.js` | ningun `<button>`, `<select>`, `<textarea>`, `<table>` o `<input>` nativo fuera de `src/components/ui/` | que se cuele markup propio en vez de primitivos. Las excepciones se declaran por marcador estable (fichero + atributo), y una excepcion obsoleta tambien falla |
| `medidas_guard.spec.js` | ninguna clase con valor arbitrario con unidad, ni `style` inline en px | que reaparezcan alturas y anchos magicos, que fue justo el fallo de la migracion inicial |
| `tokens_semanticos.spec.js` | ninguna clase de color de dominio con numero (`bg-`/`text-`/`border-`/`ring-` con red\|green\|amber\|... y tono 50..900) fuera de `src/components/ui/`; los estados del diff y `claseDeTransaccion` pintan con tokens semanticos; `style.css` expone `--primary-texto` y `--destructive-texto` | que vuelvan las clases cocidas de paleta cruda; el `--primary` de fabrica en oscuro da 2.03:1 y el `--destructive` sobre el tinte `bg-destructive/10` da 3.99:1, y no pasan AA como texto. Excepciones vivas: el token del proyecto `green-500` y el chip `COLORES_TIPO` del editor de bloques, por marcador estable |

---

## 4. Balance de deuda y riesgos

### Defectos estructurales eliminados

- **Un hilo en vez de dos residentes, cero hilos por step.** Se elimina la clase
  entera de fallos por hilos zombie que mutaban estado tras un timeout.
- **La proteccion del portal COM pasa de convencion a invariante comprobada.**
- **Los errores tienen tipo y dueño.** Se elimina el `{"ok": False}` como sentinel
  y el error como cadena.
- **El rollback transaccional deja de ser responsabilidad de cada FB** y pasa a ser
  un context manager con semantica de commit definida.
- **Se borra la duplicacion manual de logs** y el nivel pasa a ser un vocabulario
  cerrado de cuatro palabras.
- **118 hallazgos de la auditoria del backend cerrados** (11 Alta, 30 Media, 77
  Baja), incluidos los tres de mayor dano (dano a datos).
- **Cero tests de frontend antes, 342 ahora**, mas cuatro guards que hacen
  cumplir la arquitectura sin depender de la disciplina de quien escribe.

### Deuda resuelta en esta pasada

La pasada de limpieza de la rama cerro cuatro filas de la deuda anterior:

| Deuda | Como quedo resuelta |
|---|---|
| Dependencia npm muerta (`vue-router`) | Eliminada de `frontend/package.json` y del lockfile: no tenia ningun consumidor, el shell cambia de vista por estado, no por URL (commit `e92c690b`) |
| Dependencia npm redundante (iconos por dos paquetes) | `lucide-vue-next` eliminado: las siete vistas que lo importaban pasan a `@lucide/vue`, el paquete del registro `reka-nova` que usan los primitivos; el guard `imports_guard` prohíbe que vuelva (commit `e92c690b`) |
| Colores de dominio sin token | Los estados del diff y de las transacciones salen de tokens semanticos (`--primary-texto`, `--warning`, `--destructive`, `--success`, `--muted-foreground`) y el guard `tokens_semanticos` impide que vuelvan las clases cocidas; el chip `COLORES_TIPO` del editor de bloques es la excepcion viva, con marcador estable en los guards de medidas y de tokens (commit `0dc5c595`) |
| Etiquetas provisionales en los stores | La etiqueta AGREGAR paso de `text-primary` (provisional a la espera de tokens de marca) a `text-primary-texto`, el token de texto del tema: ya no hay nada provisional (commit `0dc5c595`) |

### Deuda y riesgo que quedan

| Riesgo | Gravedad | Detalle | Mitigacion |
|---|---|---|---|
| Smoke contra TIA Portal real pendiente | **Alta** | Nada de lo anterior esta verificado contra TIA real en esta maquina: no hay TIA, ni SDK de Siemens, ni pythonnet. Los tests usan dobles propios | El operario corre los 14 smokes de `scripts/smoke/` en una VM con TIA, sobre copia PRUEBA, nunca contra produccion |
| CSS vendorizado a mano | Media | 1.224 lineas en `frontend/src/assets/` copiadas de `node_modules`; tras cada `npm install` de version nueva hay que recopiarlas, y `npx shadcn-vue add` reintroduce imports prohibidos | Comando de regeneracion documentado (`docs/componentes-ui.md:48-87`) |
| Coste de build en el empaquetado | Media | `npm ci` + `npm run build` obligatorios (`build_exe.py:483-517`), Node 22+ con fail-fast (`:450-461`) | Ya fail-fast: el error es explicito, no silencioso |
| Dos instancias compartiendo `zc.log` | Baja | Hallazgo L2-7, abierto por decision del operario | Mutex o log por PID |
| `abrir_proyecto` sin llamador | Baja | Hallazgo L7-5, abierto por decision del operario | Limpieza en un lote propio |

### Lo que la comparativa no cubre

La comparativa es **estructural y de codigo**. No mide la misma aplicacion en los
dos estados: el pre-rewrite no se puede arrancar igual que el actual ( Flask, sin
`pyproject.toml`, con `pytest.ini` y `requirements.txt` propios). Para una
comparativa de aspecto hace falta el metodo ya establecido en el repo: arrancar la
SPA en modo demo (`?demo=1`) y medir el DOM, no comparar capturas.

---

## Comandos de conteo usados

```bash
# ficheros por categoria
git ls-files '*.py' | wc -l
git ls-tree -r --name-only b4112117 areas/alimentacion/frontend/
git ls-tree -r --name-only 0dc5c595 frontend/src/

# lineas
git ls-files '*.py' | xargs wc -l | tail -1

# clases y funciones
rg -c '^class ' --stats
rg -c '^\s*def ' --stats

# tests
rg -c '^\s*def test_' tests/ | awk -F: '{s+=$2} END {print s}'
git ls-files 'frontend/src/**/*.spec.js' | wc -l          # specs de frontend
rg -c '\bit\(' frontend/src/ --stats                       # conta literales; 2 tests
                                                           # salen de un bucle, asi que
                                                           # la cifra oficial (342) la da
                                                           # vitest: cd frontend && npx vitest run
node -e "const p=require('./frontend/package.json');console.log(Object.keys(p.dependencies).length, Object.keys(p.devDependencies).length)"

# evolucion
git diff --shortstat b4112117 d39a4151
git diff --dirstat=files,0 b4112117 d39a4151
git log --oneline d39a4151..0dc5c595 | wc -l
```
