# Demo de disenos — las siete vistas del area de alimentacion

Demo visual autocontenida para elegir el diseno con el que se migra cada vista
del area al patron puro de `shadcn-vue`.

- `frontend/demo/index.html` — el indice: las siete vistas y como leer la demo.
- `frontend/demo/vistas/*.html` — una vista por fichero, con las CUATRO
  variantes en pestañas dentro del mismo fichero.
- `frontend/demo/capturas/` — una captura por variante (28 en total).
- `frontend/demo/_medidas.json` — las medidas del DOM que sostiene las
  afirmaciones de este informe.

Cada HTML es autocontenido: un solo fichero, sin imports externos, sin red, sin
build. Se abre con doble clic. Los tokens son los reales de
`frontend/src/style.css` (`:root` y `.dark`) y los iconos son los paths
exactos de `@lucide/vue` v1.91.0. El boton "Tema" de la cabecera alterna
claro/oscuro.

## Como se ha verificado

`frontend/demo/_capturar.mjs` (Playwright) abre cada fichero, mide el DOM y
comprueba:

| Que | Como |
|---|---|
| Radio de la tarjeta | `getComputedStyle(.card).borderRadius` = 14px (`--radius-xl`) |
| Radio del boton | 8px (`--radius-lg`) |
| Minimo del contenedor de tabla | `min-height` = 224px (`min-h-56`) o 288px (`min-h-72`), nunca `min-h-0` |
| Botones sin `type="button"` | 0 en las 28 variantes |
| Emojis | 0 |
| Paleta cruda (`text-red-500` y familia) | 0 |
| Medidas con unidad arbitraria (`min-h-[14rem]`) | 0 |
| `div` cocidos (`bg-card border rounded p-3`) | 0 |
| `border-t`/`border-b` estructurales entre bandas | 0 |
| `data-testid` | los de la vista real, sin faltan ni sobrantes |

El alto de la vista se midio con `getBoundingClientRect().height`, no a ojo.

## Las cuatro variantes

| | Que es |
|---|---|
| **A — literal** | Clona la referencia (`Plc.vue`, `EditorBloques.vue`) migrada al patron puro de la guia. Linea base: si una variante no mejora esta, no vale la pena. |
| **B — compacta** | Mas densa. Menos aire, mas filas a la vista, el resumen en una linea, las acciones agrupadas. |
| **C — guiado** | La vista ensena que hacer. Accion principal destacada, los pasos a la vista, el motivo de cada boton deshabilitado visible, el faceplate del trabajo en su sitio. |
| **D — densa-operativa** | Para el operario que ya sabe lo que hace. La tabla manda, el detalle va plegado en `Collapsible`, la accion de aplicar siempre visible sin scroll. |

Los cuatro ficheros llevan los MISMOS datos en las cuatro variantes: solo
cambia el diseno.

### Alto de la vista, medido

`getBoundingClientRect().height` del contenedor raiz, con la variante visible.
El alto incluye el bloque de estados alternos, que va al pie de cada variante y
es igual en las cuatro.

| Vista | A | B | C | D |
|---|---|---|---|---|
| Inicio | 472 | 371 | 371 | **199** |
| Entidades | 911 | 855 | 1104 | **776** |
| Dispositivos | 805 | 749 | 998 | **660** |
| Procesos | 987 | 1026 | 1209 | **569** |
| Definicion programacion | 1956 | 1578 | 1975 | **1515** |
| Comentarios proceso | 1293 | 1114 | 1502 | **1079** |
| Crear proceso | 3008 | 2944 | 3289 | **1872** |

D es la mas baja en las siete: es la variante que deja la tabla al frente y
pliega el detalle.

---

## 1. Inicio — `vistas/inicio.html`

Cuatro tarjetas de accion, en el orden contractual `def / disp / ent / proc`.
La vista real usa emojis y una `Card` horizontal cocida; la demo los cambia por
iconos lucide y por el patron puro.

- **A**: cuatro tarjetas verticales, icono lucide en el `CardTitle`,
  descripcion y boton "Abrir" en el `CardAction`. Alto 472px.
- **B**: una sola tarjeta con cuatro filas `Item` pulsables (icono, titulo,
  descripcion, flecha) y divisores `border-b!`; contador "4 acciones" en el
  `CardAction`. Alto 371px. La fila ES el boton: el `data-testid` va en ella.
- **C**: los mismos cuatro pasos numerados, con el paso 1 destacado (borde y
  fondo del token primario) y la insignia "Empieza aqui".
- **D**: rejilla 2x2 de botones anchos, la descripcion en el `title` y las
  descripciones plegadas en un `Collapsible`. Alto 199px.

**Recomendada: B.** Es la vista con menos estado posible: la compacta sin
inventar narrativa. C solo aporta si el objetivo es guiar a un operario nuevo.

## 2. Entidades — `vistas/entidades.html`

Prevision del diff: resumen, N_MAX, tabla, transacciones y aplicar.

- **A**: tarjeta de resumen con el boton "Generar Prevision" en el `CardAction`
  y tarjeta de contenido aparte con la tabla (`min-h-56`), las transacciones
  y el aplicar en el `CardFooter` con `justify-between`. Alto 911px.
- **B**: todo en una sola tarjeta, ritmo interno `gap-2`, el aplicar en el pie
  con tamano `sm`. Alto 855px.
- **C**: anade una tarjeta "Estado de la prevision" con los pasos 1-3 y el
  contador "9 cambios pendientes", y el chrome de error: toast + faceplate en
  modo error. Alto 1104px.
- **D**: barra superior con el badge del PLC y el resumen en la descripcion,
  transacciones plegadas en `Collapsible`, la tabla manda. Alto 776px.

**Recomendada: D.** Para el operario diario la tabla manda y el detalle se
pliega; el aplicar queda en el pie, siempre visible.

## 3. Dispositivos — `vistas/dispositivos.html`

Igual que Entidades, mas las pestañas por tipo de hardware.

- **A**: resumen + contenido con las tarjetas de N_MAX, las pestañas por tipo,
  la tabla y las transacciones. Alto 805px.
- **B**: una sola tarjeta, gaps menores, boton de pie `sm`. Alto 749px.
- **C**: faceplate de 3 pasos y toast de error. Alto 998px.
- **D**: una sola tarjeta con las transacciones en `Collapsible`. Alto 660px.

**Recomendada: D.** Es la variante mas baja y conserva las cuatro superficies
que el operario necesita (resumen, tipo, tabla, aplicar).

## 4. Procesos — `vistas/procesos.html`

Selector de proceso y las dos acciones sobre el.

- **A**: banner `Alert` de precondiciones, tarjeta del selector, las dos
  tarjetas de accion y el panel de comentarios montado. Alto 987px.
- **B**: las tarjetas de accion en lista con `border-b!` en vez de rejilla.
  Alto 1026px.
- **C**: anade la tarjeta "Como funciona esta vista" con los cuatro
  requisitos y un toast de exito. Alto 1209px.
- **D**: el selector y las tarjetas dentro del panel, el diff de comentarios
  plegado en `Collapsible` y el pie con la nota y el aplicar. **Alto 569px**:
  un 42% menos que A.

**Recomendada: D.** Es la unica donde el alto se reduce a la mitad y el
aplicar queda a la vista sin scroll. El alto medido (569px frente a 987px de
A) es el argumento.

## 5. Definicion programacion — `vistas/definicion-programacion.html`

La consulta del Excel maestro: carga del fichero, avisos y las cuatro tablas.

- **A**: bandas separadas (carga, avisos, contenido), las cuatro pestañas con
  sus subpestanas y la tabla. Alto 1956px.
- **B**: carga y avisos en una sola tarjeta, paddings y gaps reducidos. Alto
  1578px.
- **C**: tarjeta de 3 pasos arriba y el motivo del estado junto al boton. Alto
  1975px.
- **D**: una sola tarjeta con el fichero y "Volver a seleccionar" en el
  `CardAction`, las pestañas en linea y las subpestanas en `Collapsible`, la
  tabla con `min-h-72`. Alto 1515px.

**Recomendada: D.** Es una vista de consulta: una tarjeta, la tabla grande y
el detalle plegado. El `Separator` de la vista real (bajo cada tira de
pestanas) no aparece: la guia lo prohibe entre bandas.

## 6. Comentarios proceso — `vistas/comentarios-proceso.html`

El diff de los comentarios de los DB de un proceso y su aplicacion.

- **A**: cabecera con el resumen coloreado y los botones en el `CardAction`,
  tarjeta de bloques TIA, rejilla de N_MAX, tabla con las tres pestanas y el
  pie con el estado "Aplicado" y el aplicar. Alto 1293px.
- **B**: todo en una tarjeta, los bloques en linea y las transacciones
  inline. Alto 1114px.
- **C**: tres pasos y el toaster "Aplicar al PLC — 3/3". Alto 1502px.
- **D**: N_MAX, pestañas y tabla (`min-h-72`) en una tarjeta; los bloques TIA
  y las transacciones plegados; el pie siempre visible. Alto 1079px.

**Recomendada: D.** Es una vista operativa y el pie con el aplicar a la vista
es lo que evita el scroll.

## 7. Crear proceso — `vistas/crear-proceso.html`

Crear un proceso completo desde una plantilla TIA. La vista con mas
superficies: ruta, plantilla, comparativa de N_MAX, prevision, bloques,
dependencias, resultado.

- **A**: cabecera, tarjeta de ruta con el panel abierto, aviso de listado,
  plantilla, comparativa, prevision con aviso y colisiones, bloques,
  dependencias, el boton de crear y el resultado con las transacciones. Alto
  3008px.
- **B**: el panel de ruta con `p-2`, la comparativa sin descripcion y la
  prevision densa. Alto 2944px.
- **C**: tres pasos y el toaster; el boton "Generar" deshabilitado con el
  motivo a la vista cuando los minimos no se cumplen. Alto 3289px.
- **D**: una tarjeta con la rejilla de ruta y plantilla, el panel de ruta en
  `Collapsible`, el pie fijo con "Generar Prevision" y "Aplicar", la
  comparativa con `min-h-72` y los bloques y las dependencias plegados. Alto
  1872px.

**Recomendada: D.** Es la vista con mas superficies y la unica donde el
aplicar debe quedar fuera del scroll.

---

## Decisiones que se han tomado aqui (no en la guia)

1. **Los errores de trabajo van a toast, no a la vista.** `entidades-error`,
   `dispositivos-error`, `procesos-error` y `crear-error` no se pintan: la
   guia 1.6 los manda al toast, que en la app emite el store con `vue-sonner`.
   En la demo el toast se dibuja a mano como el `Toaster` real (recuadro
   flotante en la esquina inferior derecha). Los avisos PERSISTENTES
   (`definicion-error`, `crear-aviso`, `crear-minimos-aviso`,
   `crear-colisiones`, `procesos-precond`, `procesos-banner`) si van en la
   vista, con el primitivo `Alert`.
2. **`data-testid` de las pestañas por tipo de dispositivo: en minuscula**
   (`dispositivos-tipo-ed`, `dispositivos-tipo-m_vf`). El `hw_type` lo produce
   el backend desde la clave del config, y en `config/config.json` las claves
   van en minuscula (`ed`, `ea`, `m_vf`, ...). El spec
   `dispositivos.spec.js:257` busca `dispositivos-tipo-ed`.
3. **La tabla de comentarios muestra las filas de los tres arrays a la vez**
   (PReal, PInt y ALM), para poder ver los cuatro estados en una sola captura.
   En la app real solo se ven las de la pestana activa. El slot se reinicia en
   cada array, asi que se lee como tres tablas encimadas: es un artefacto de la
   demo, no un patron que portar.
4. **Los estados alternos van al pie de cada variante.** Cada fichero lleva,
   tras su variante, un bloque "estado alternativo" con los demas estados de la
   vista (el `Empty`, el error de carga con su cierre, el boton bloqueado con
   su motivo, la carga en curso). Es chrome de la demo: en la app son
   excluyentes entre si.

## Lo que NO se ha tocado

- Ningun `.vue`, ningun `.spec.js`, ningun `docs/`.
- `frontend/demo/_base.css` es la copia de los tokens y de las clases de los
  primitivos: es el unico fichero de la demo que no son "contenido" de una
  vista. `_shell.html` es la plantilla y `_iconos.md` el catalogo de iconos.
- Los ficheros `_base.css`, `_shell.html`, `_iconos.md`, `_capturar.mjs` y
  `_medidas.json` son apoyo de la demo, no deliverable.

## Paridad con la app real (medida, no supuesta)

La demo no se comparo con la guia sino con la APP REAL servida en
`localhost:4317/?demo=1` (vista PLC, la referencia migrada): mismo metodo,
`getComputedStyle()` en los dos lados. Lo que se encontro y se corrigio:

| Hallazgo | Causa | Correccion |
|---|---|---|
| `box-sizing: content-box` en toda la demo | La demo no traia el preflight de Tailwind (`*,::before,::after{box-sizing:border-box;border:0 solid;margin:0;padding:0}`) | El reset, copiado tal cual, en `_base.css` |
| El `Badge` media 26px en vez de 20px | Consecuencia del anterior: `height:1.25rem` + padding + borde, en content-box | Lo mismo |
| El boton tenia 1px de padding vertical | El UA de Chrome pone `padding:1px 6px` en `<button>`; el reset de Tailwind lo anula | El reset, y `padding: 0 …` en `.button` |
| Padding del lado del icono: 10px en vez de 8px | El repo ajusta ese lado con `has-data-[icon=inline-start]:pl-2`; la demo no lo reproducia | Los 114 botones con icono llevan `data-icon="inline-start"` y el CSS reproduce el ajuste (`pl-1.5` en `sm`, `pl-2` en `default`) |
| `CardHeader` sin `rounded-t-xl` | El primitivo lo lleva | Anadido |
| `align-items: start` en vez de `flex-start` | Valor hardcodeado | Corregido |

Lo que ya coincidia y se dejo como estaba: `Card` (radio 14px, `py 16px`,
`gap 16px`, fondo `oklch(1 0 0)`, `overflow:hidden`), `CardHeader`,
`CardTitle` (16px/22px/500), `CardDescription` (14px/20px, muted),
`CardContent`, `CardAction`, `Button default` (32px, radio 10px, `pl 8px`/
`pr 10px`) y `Badge` (20px, radio 26px, padding 8px).

## El skeleton: decision y por que

Se pregunto si los estados de carga deberian pintarse con el primitivo
`Skeleton` en vez de con `Empty`. Decision: **NO, salvo donde ya esta**.

| Caso | Decision | Razon |
|---|---|---|
| Sin prevision todavia | NO | No hay trabajo en curso: el skeleton dice "cargando" y la verdad es "no hay nada". El `Empty` con su CTA es el patron de la guia 1.5. |
| Prevision GENERANDOSE | NO | El store no borra la prevision anterior (`stores/dispositivos.js:52`): la tabla sigue legible y taparla destruye informacion. Ademas el avance ya lo pinta el faceplate global y el boton lleva su `Spinner`. |
| Excel subiendo / parseandose | SI | Es el unico caso honesto: el area de contenido se vacia de verdad y el trabajo la va a rellenar con esa forma. **Ya esta en el codigo** (`DefinicionProgramacion.vue:420-421`). |
| Tabla que se repinta al cambiar de tipo | NO | `filas` es un `computed` que filtra la prevision ya cargada en cliente (`Dispositivos.vue:73-76`): es instantaneo, no hay carga que representar. |

El ciclo `Empty -> boton con Spinner + faceplate -> datos` ya esta completo. Un
skeleton en "generando" seria un segundo signal redundante que ademas oculta la
prevision vigente.

La unica diferencia que arrastro la demo: el skeleton de carga llevaba `w-96`
en vez del `w-64` de la app. Corregido.

## Pendiente para el operario

- **Decidir la variante por vista.** La tabla de arriba es la propuesta; las
  capturas son el argumento.
- **El `data-testid` de `dispositivos-tipo-*`**: se ha corregido a minuscula
  para que case con el spec y con el config. Confirmar que es lo que se quiere.
- **`ENT_STATUS` y `PROC_STATUS` llevan emojis** en los stores
  (`frontend/src/areas/alimentacion/stores/`). La demo los quita: al migrar
  hay que limpiarlos tambien en el store.
- **El `Separator` de `DefinicionProgramacion.vue`** (bajo cada tira de
  pestanas) no se ha eliminado en el codigo real: solo se omite en la demo.
- **La guia no dice que hacer con el estado de las transacciones** (el bloque
  "Transacciones" sale en cuatro vistas). En las demos va plegado en la
  variante D. Si se decide plegarlo en el codigo real, el primitivo
  `Collapsible` es el que toca.
