# Cambios visuales pendientes de decidir

Registro de los cambios visuales que esta migracion documenta pero no
resuelve. Se cierra cuando el operario decida el estado final de cada punto.

## Colision de `data-testid="sidebar-plc"`

`ShellSidebar.vue` lleva **dos** elementos con `data-testid="sidebar-plc"`:

- el `SidebarGroup` del grupo PLC (contenedor del label "PLC" y de los
  botones), y
- el `SidebarMenuButton` de la vista `plc`, cuyo testid se deriva de
  `sidebar-<clave>`.

Es el estado que ya tenia el shell anterior (el contenedor del grupo y el
boton llevaban ambos el mismo testid) y `sidebar.spec.js` esta escrito contra
el: busca `[data-testid="sidebar-plc"]` y espera un contenedor cuyo texto
contenga "PLC" y "Editor de bloques". `wrapper.find()` devuelve el primero en
orden de documento (el grupo), asi que el spec pasa con la colision puesta.

Decision actual (operario, 2026-12-03): **mantener la colision** y no tocar
`sidebar.spec.js`. Quedo documentada aqui para cerrarla en el final de la
fase: o separar los testids (por ejemplo `sidebar-plc` para el boton y otro
para el grupo, actualizando el spec) o unificarlo en uno solo.

## `data-testid="sidebar-menu"` en un `div` sin estilos

`sidebar.spec.js:33` lee `.text()` del elemento con
`data-testid="sidebar-menu"` y exige que contenga "Navegación" y las
etiquetas del area. En el primitivo, `SidebarGroupLabel` y `SidebarMenu` son
hermanos dentro del `SidebarGroup`, no padre-hijo, asi que el testid no puede
ir ni en el label ni solo en el `SidebarMenu`: va en un `div` sin estilos que
envuelve a los dos. Es el unico elemento sin primitivo del sidebar; queda
documentado aqui por si en el futuro el spec cambia de forma de leerlo.
