<script setup>
/**
 * Editor de bloques: elegir bloques y editar su nombre y su numero.
 *
 * El arbol sale del escaneo del PLC (la vista PLC). Name y Number se
 * aplican contra TIA Portal en una transaccion; Title, Comment, Author y
 * Version se aplican despues, en una segunda fase sobre el bloque exportado
 * (SimaticSD), que necesita TIA Portal V21 o superior.
 */
import { computed, ref } from "vue";
import { cn } from "cn";
import {
  ChevronDownIcon,
  ChevronRightIcon,
  ClipboardListIcon,
  FolderIcon,
  FolderOpenIcon,
  PlugIcon,
  TriangleAlertIcon,
} from "lucide-vue-next";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardAction,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Checkbox } from "@/components/ui/checkbox";
import { Collapsible, CollapsibleTrigger } from "@/components/ui/collapsible";
import {
  Empty,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from "@/components/ui/empty";
import { Input } from "@/components/ui/input";
import {
  Item,
  ItemContent,
  ItemGroup,
  ItemMedia,
  ItemTitle,
} from "@/components/ui/item";
import { Label } from "@/components/ui/label";
import { Spinner } from "@/components/ui/spinner";
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group";
import {
  Table,
  TableBody,
  TableCell,
  TableEmpty,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { usePlcStore } from "../stores/plc.js";
import { useTrabajosStore } from "../stores/trabajos.js";
import { useTiaStore } from "../stores/tia.js";
import { editarBloques, prepararBloques } from "../api.js";

const plc = usePlcStore();
const trabajos = useTrabajosStore();
const tia = useTiaStore();

/** Orden de los tipos de bloque en el arbol. */
const TIPOS = ["OB", "FC", "FB", "DB", "UDT", "OTHER"];

/** Opciones del filtro de tipo de la tabla de edicion; "" es Todos. */
const TIPOS_FILTRO = ["", "OB", "FC", "FB", "DB", "UDT"];

/** Modo del editor: idle, preparando o editando. */
const modo = ref("idle");

/** Error de la ultima operacion. */
const error = ref("");

/** Bloques preparados contra TIA. */
const preparados = ref([]);

/** Cambios pendientes: ``{nombre: {Name?, Number?, Title?, Comment?, Author?, Version?}}``. */
const pendientes = ref({});

/** Nombres de los bloques marcados en el arbol. */
const seleccionados = ref(new Set());

/** Carpetas desplegadas del arbol. */
const desplegadas = ref(new Set());

/** Texto del filtro por nombre o ruta de la tabla de edicion. */
const filtro = ref("");

/** Tipo elegido en el filtro de la tabla de edicion ("" = todos). */
const tipo = ref("");

/**
 * `true` mientras el editor no esta en idle: la vista del arbol no se
 * pinta y no se puede lanzar una preparacion nueva.
 */
const bloqueado = computed(() => modo.value !== "idle");

/** `true` mientras se aplican los cambios. */
const aplicando = ref(false);

// ── el arbol ───────────────────────────────────────────────────────────────

/** La clave de tipo de un bloque. */
function claveTipo(bloque) {
  const tipo = String((bloque && bloque.tipo) || "OTHER").toUpperCase();
  return TIPOS.includes(tipo) ? tipo : "OTHER";
}

/** Compara dos bloques: primero por tipo, luego por nombre. */
function compararBloques(a, b) {
  const porTipo = TIPOS.indexOf(claveTipo(a)) - TIPOS.indexOf(claveTipo(b));
  if (porTipo !== 0) return porTipo;
  return String(a.nombre || "").localeCompare(String(b.nombre || ""), undefined, {
    sensitivity: "base",
    numeric: true,
  });
}

/** Monta el arbol de carpetas a partir de la ruta de cada bloque. */
function montarArbol(lista) {
  const raiz = { nombre: "", ruta: "", bloques: [], hijos: new Map() };
  for (const bloque of lista) {
    if (!bloque) continue;
    const ruta = String(bloque.ruta || "")
      .replace(/\\/g, "/")
      .replace(/^\/+|\/+$/g, "")
      .trim();
    if (!ruta) {
      raiz.bloques.push(bloque);
      continue;
    }
    const partes = ruta.split("/").filter((parte) => parte.length > 0);
    let actual = raiz;
    let camino = "";
    for (const parte of partes) {
      camino = camino ? `${camino}/${parte}` : parte;
      if (!actual.hijos.has(parte)) {
        actual.hijos.set(parte, { nombre: parte, ruta: camino, bloques: [], hijos: new Map() });
      }
      actual = actual.hijos.get(parte);
    }
    actual.bloques.push(bloque);
  }
  ordenarCarpeta(raiz);
  return raiz;
}

/** Ordena las carpetas y los bloques de una carpeta. */
function ordenarCarpeta(carpeta) {
  carpeta.hijos = new Map(
    [...carpeta.hijos.entries()].sort(([a], [b]) =>
      a.localeCompare(b, undefined, { sensitivity: "base", numeric: true }),
    ),
  );
  for (const hijo of carpeta.hijos.values()) ordenarCarpeta(hijo);
  carpeta.bloques.sort(compararBloques);
}

/** Los bloques de una carpeta y de sus subcarpetas. */
function bloquesDescendientes(carpeta) {
  let lista = [...carpeta.bloques];
  for (const hijo of carpeta.hijos.values()) lista = lista.concat(bloquesDescendientes(hijo));
  return lista;
}

/** Cuantos bloques hay en una carpeta y sus subcarpetas. */
function contarDescendientes(carpeta) {
  let total = carpeta.bloques.length;
  for (const hijo of carpeta.hijos.values()) total += contarDescendientes(hijo);
  return total;
}

/** Las filas del arbol, ya desplegadas. */
const nodos = computed(() => {
  const raiz = montarArbol(plc.bloques);
  const lista = [];
  function visitar(carpeta, profundidad) {
    if (profundidad === 0) {
      for (const bloque of carpeta.bloques) {
        lista.push({ tipo: "bloque", id: `bloque:${bloque.nombre}`, profundidad, bloque });
      }
      for (const hijo of carpeta.hijos.values()) visitar(hijo, profundidad + 1);
      return;
    }
    const abierto = desplegadas.value.has(carpeta.ruta);
    const descendientes = bloquesDescendientes(carpeta);
    lista.push({
      tipo: "carpeta",
      id: `carpeta:${carpeta.ruta}`,
      nombre: carpeta.nombre,
      ruta: carpeta.ruta,
      profundidad,
      tieneHijos: carpeta.hijos.size > 0 || carpeta.bloques.length > 0,
      abierto,
      descendientes,
      total: contarDescendientes(carpeta),
    });
    if (!abierto) return;
    for (const bloque of carpeta.bloques) {
      lista.push({ tipo: "bloque", id: `bloque:${bloque.nombre}`, profundidad: profundidad + 1, bloque });
    }
    for (const hijo of carpeta.hijos.values()) visitar(hijo, profundidad + 1);
  }
  visitar(raiz, 0);
  return lista;
});

/** Todas las carpetas del arbol, para desplegarlas todas de golpe. */
const rutasCarpetas = computed(() => {
  const raiz = montarArbol(plc.bloques);
  const rutas = [];
  function visitar(carpeta) {
    if (carpeta.ruta) rutas.push(carpeta.ruta);
    for (const hijo of carpeta.hijos.values()) visitar(hijo);
  }
  visitar(raiz);
  return rutas;
});

/** El numero total de bloques del PLC. */
const totalBloques = computed(() => plc.bloques.length);

/** Los tipos de bloque presentes en el escaneo, para la tarjeta de contexto. */
const tiposEscaneo = computed(() => {
  const vistos = new Set(plc.bloques.map(claveTipo));
  return [...vistos].sort((a, b) => TIPOS.indexOf(a) - TIPOS.indexOf(b)).join(", ");
});

/** Cuantos bloques hay marcados. */
const totalSeleccionados = computed(() => seleccionados.value.size);

/** `true` si hay algo que preparar. */
const puedeEditar = computed(() => totalSeleccionados.value > 0 && !bloqueado.value);

// ── la seleccion ───────────────────────────────────────────────────────────

/** Marca o desmarca un bloque. */
function alternar(bloque) {
  const nuevos = new Set(seleccionados.value);
  if (nuevos.has(bloque.nombre)) nuevos.delete(bloque.nombre);
  else nuevos.add(bloque.nombre);
  seleccionados.value = nuevos;
}

/** Marca o desmarca todos los bloques. */
function alternarTodos() {
  const todos = bloquesDescendientes(montarArbol(plc.bloques));
  if (!todos.length) return;
  const nuevos = new Set(seleccionados.value);
  const marcados = todos.every((bloque) => nuevos.has(bloque.nombre));
  for (const bloque of todos) {
    if (marcados) nuevos.delete(bloque.nombre);
    else nuevos.add(bloque.nombre);
  }
  seleccionados.value = nuevos;
}

/** Marca o desmarca los bloques de una carpeta. */
function alternarCarpeta(carpeta) {
  if (!carpeta.descendientes.length) return;
  const nuevos = new Set(seleccionados.value);
  const marcados = carpeta.descendientes.every((bloque) => nuevos.has(bloque.nombre));
  for (const bloque of carpeta.descendientes) {
    if (marcados) nuevos.delete(bloque.nombre);
    else nuevos.add(bloque.nombre);
  }
  seleccionados.value = nuevos;
}

/** `true` si una carpeta esta marcada entera. */
function carpetaMarcada(carpeta) {
  return (
    carpeta.descendientes.length > 0 &&
    carpeta.descendientes.every((bloque) => seleccionados.value.has(bloque.nombre))
  );
}

/** `true` si una carpeta esta marcada a medias. */
function carpetaParcial(carpeta) {
  const algunos = carpeta.descendientes.some((bloque) => seleccionados.value.has(bloque.nombre));
  return algunos && !carpetaMarcada(carpeta);
}

/**
 * El estado de marcado de una fila del arbol, para la marca de seleccion:
 * `on` si esta marcada entera, `mixed` si a medias, `off` si no.
 */
function estadoFila(nodo) {
  if (nodo.tipo === "bloque") {
    return seleccionados.value.has(nodo.bloque.nombre) ? "on" : "off";
  }
  if (carpetaMarcada(nodo)) return "on";
  if (carpetaParcial(nodo)) return "mixed";
  return "off";
}

/** Despliega o repliega una carpeta. */
function alternarDespliegue(ruta) {
  const nuevos = new Set(desplegadas.value);
  if (nuevos.has(ruta)) nuevos.delete(ruta);
  else nuevos.add(ruta);
  desplegadas.value = nuevos;
}

/** Despliega todas las carpetas. */
function desplegarTodo() {
  desplegadas.value = new Set(rutasCarpetas.value);
}

/** Repliega todas las carpetas. */
function colapsarTodo() {
  desplegadas.value = new Set();
}

/** Quita toda la seleccion. */
function limpiarSeleccion() {
  seleccionados.value = new Set();
}

// ── los cambios ────────────────────────────────────────────────────────────

/**
 * Las clases de un campo de la tabla. Con TIA anterior a V21 no se puede
 * editar el campo: se pinta con el aspecto de solo lectura.
 *
 * @param {boolean} mono si el campo va en tipografia monoespaciada.
 */
function clasesCampo(mono) {
  if (!edicionOfflineDisponible.value) return "disabled:bg-muted";
  return mono ? "font-mono" : "";
}

/** El valor que trae TIA para un campo del bloque. */
function valorOriginal(bloque, campo) {
  if (campo === "Name") return bloque.nombre;
  if (campo === "Number") return bloque.numero;
  const claves = { Title: "title", Comment: "comment", Author: "author", Version: "version" };
  return (bloque.extended || {})[claves[campo]] ?? "";
}

/** El valor de un campo: el pendiente si lo hay, si no el de TIA. */
function valorPreparado(nombre, campo) {
  const bloque = preparados.value.find((item) => item.nombre === nombre);
  if (!bloque) return "";
  const pendiente = pendientes.value[nombre];
  if (pendiente && Object.prototype.hasOwnProperty.call(pendiente, campo)) {
    return pendiente[campo];
  }
  if (campo === "Number") return bloque.numero === null || bloque.numero === undefined ? "" : bloque.numero;
  return valorOriginal(bloque, campo) ?? "";
}

/** Guarda un cambio pendiente. Si vuelve al valor de TIA, se quita. */
function guardarValor(nombre, campo, valor) {
  const bloque = preparados.value.find((item) => item.nombre === nombre);
  if (!bloque) return;
  if (campo === "Number") {
    // Un numero vacio renumeraria el bloque a 0 y uno no numerico mandaria
    // null al backend: se rechaza antes de tocar los pendientes, para no
    // borrar cambios validos ya guardados. El numero de bloque es un
    // entero (mismo contrato que `validar_numero` del backend).
    const texto = String(valor).trim();
    if (texto === "" || !Number.isInteger(Number(texto))) {
      error.value =
        "El numero de bloque debe ser un entero. El valor no se ha guardado.";
      return;
    }
  }
  error.value = "";
  const original = valorOriginal(bloque, campo);
  const iguales =
    campo === "Number"
      ? Number(valor) === Number(original)
      : String(valor) === String(original ?? "");
  const nuevos = { ...pendientes.value };
  if (iguales) {
    if (nuevos[nombre]) {
      const copia = { ...nuevos[nombre] };
      delete copia[campo];
      if (Object.keys(copia).length) nuevos[nombre] = copia;
      else delete nuevos[nombre];
    }
  } else {
    nuevos[nombre] = { ...(nuevos[nombre] || {}) };
    nuevos[nombre][campo] = campo === "Number" ? Number(valor) : String(valor);
  }
  pendientes.value = nuevos;
}

/** Cuantos bloques tienen cambios. */
const numeroCambios = computed(() => Object.keys(pendientes.value).length);

/** Los cambios, listos para mandarlos al backend. */
const cambios = computed(() => {
  const salida = {};
  for (const [nombre, campos] of Object.entries(pendientes.value)) {
    const propias = {};
    if (Object.prototype.hasOwnProperty.call(campos, "Name")) propias.Name = campos.Name;
    if (Object.prototype.hasOwnProperty.call(campos, "Number")) propias.Number = campos.Number;
    if (Object.prototype.hasOwnProperty.call(campos, "Title")) propias.Title = campos.Title;
    if (Object.prototype.hasOwnProperty.call(campos, "Comment")) propias.Comment = campos.Comment;
    if (Object.prototype.hasOwnProperty.call(campos, "Author")) propias.Author = campos.Author;
    if (Object.prototype.hasOwnProperty.call(campos, "Version")) propias.Version = campos.Version;
    if (Object.keys(propias).length) salida[nombre] = propias;
  }
  return salida;
});

/**
 * `true` si Title, Comment, Author y Version se pueden editar: la version
 * de TIA no se conoce o es V21 o superior (la segunda fase trabaja sobre
 * SimaticSD, que solo trae TIA V21).
 */
const edicionOfflineDisponible = computed(() => {
  const version = tia.version_tia;
  if (!version) return true;
  const m = String(version).match(/\d+/);
  return !m ? true : Number(m[0]) >= 21;
});

/** `true` si la version de TIA se conoce y es anterior a V21. */
const notaVersionVisible = computed(() => {
  const m = String(tia.version_tia).match(/\d+/);
  return !!m && Number(m[0]) < 21;
});

// ── la tabla de edicion ────────────────────────────────────────────────────

/** Los bloques preparados visibles tras el filtro de nombre/ruta y tipo. */
const visibles = computed(() => {
  const texto = filtro.value.trim().toLowerCase();
  return preparados.value.filter((bloque) => {
    if (tipo.value && claveTipo(bloque) !== tipo.value) return false;
    if (!texto) return true;
    return `${bloque.nombre} ${bloque.ruta || ""}`.toLowerCase().includes(texto);
  });
});

/** Total de celdas con cambios pendientes. */
const totalCeldas = computed(() =>
  Object.values(pendientes.value).reduce(
    (total, campos) => total + Object.keys(campos).length,
    0,
  ),
);

/** El recuento de cambios del pie de la vista de edicion. */
const textoCambios = computed(() => {
  if (!numeroCambios.value) return "Sin cambios pendientes";
  const bloques = numeroCambios.value;
  const celdas = totalCeldas.value;
  return (
    `${bloques} bloque${bloques === 1 ? "" : "s"} con ${celdas} ` +
    `celda${celdas === 1 ? "" : "s"} cambiada${celdas === 1 ? "" : "s"}`
  );
});

/** Cambia el tipo del filtro. reka emite undefined al pulsar la opcion activa. */
function cambiarTipo(valor) {
  tipo.value = valor ?? "";
}

/** `true` si el campo difiere del valor de TIA (acento de celda cambiada). */
function celdaCambiada(bloque, campo) {
  return (
    String(valorPreparado(bloque.nombre, campo)) !==
    String(valorOriginal(bloque, campo) ?? "")
  );
}

/**
 * Enter baja de fila y Shift+Enter sube, manteniendo la columna: la pista
 * de la toolbar describe este contrato. Se recorre la tabla por el DOM
 * porque las filas las pinta el v-for.
 */
function moverFoco(ev) {
  if (ev.key !== "Enter") return;
  const celda = ev.target.closest("td");
  const fila = celda?.parentElement;
  const cuerpo = fila?.parentElement;
  if (!celda || !fila || !cuerpo) return;
  ev.preventDefault();
  const filas = [...cuerpo.rows];
  const destino = filas[filas.indexOf(fila) + (ev.shiftKey ? -1 : 1)];
  const campo = destino?.cells[celda.cellIndex]?.querySelector("input");
  if (!campo) return;
  campo.focus();
  campo.select();
}

// ── los trabajos ───────────────────────────────────────────────────────────

/** Prepara los bloques seleccionados contra TIA. */
async function preparar() {
  if (!puedeEditar.value) return;
  error.value = "";
  modo.value = "preparando";
  if (tia.demo) {
    // En el demo no hay TIA: se prepara con lo que ya hay en el store.
    preparados.value = [...seleccionados.value]
      .map((nombre) => plc.bloques.find((bloque) => bloque.nombre === nombre))
      .filter(Boolean);
    modo.value = "editando";
    return;
  }
  try {
    const respuesta = await prepararBloques(
      plc.seleccionado,
      [...seleccionados.value],
    );
    const job = await trabajos.esperar(respuesta.job_id);
    if (job.estado !== "ok") {
      error.value = job.error || "No se pudieron preparar los bloques.";
      modo.value = "idle";
      return;
    }
    preparados.value = (job.resultado && job.resultado.bloques) || [];
    modo.value = "editando";
  } catch (fallo) {
    error.value = fallo.message;
    modo.value = "idle";
  }
}

/** Aplica los cambios contra TIA Portal. */
async function aplicar() {
  if (!numeroCambios.value || aplicando.value) return;
  error.value = "";
  aplicando.value = true;
  if (tia.demo) {
    aplicando.value = false;
    limpiarSeleccion();
    cancelar();
    return;
  }
  try {
    const respuesta = await editarBloques(plc.seleccionado, cambios.value);
    const job = await trabajos.esperar(respuesta.job_id);
    aplicando.value = false;
    if (job.estado !== "ok") {
      error.value = job.error || "No se pudieron aplicar los cambios.";
      return;
    }
    // El trabajo refresca los bloques: el arbol tiene que ver los nombres
    // nuevos. El resto de listas del escaneo (tablas, tipos) no cambia.
    const resultado = job.resultado || {};
    if (Array.isArray(resultado.bloques)) {
      plc.aplicarEscaneo({ bloques: resultado.bloques, tablas: plc.tablas, tipos: plc.tipos });
    }
    limpiarSeleccion();
    cancelar();
  } catch (fallo) {
    error.value = fallo.message;
    aplicando.value = false;
  }
}

/** Cancela la edicion y vuelve al arbol. */
function cancelar() {
  modo.value = "idle";
  preparados.value = [];
  pendientes.value = {};
  error.value = "";
}

// ── el aspecto de la pastilla de tipo ──────────────────────────────────────

/** Los colores de TIA Portal para cada tipo de bloque. */
const COLORES_TIPO = {
  OB: { fondo: "rgb(190, 30, 247)", texto: "rgb(255, 255, 255)" },
  DB: { fondo: "rgb(63, 80, 235)", texto: "rgb(255, 255, 255)" },
  FB: { fondo: "rgb(19, 154, 241)", texto: "rgb(255, 255, 255)" },
  FC: { fondo: "rgb(34, 184, 32)", texto: "rgb(255, 255, 255)" },
  UDT: { fondo: "rgb(224, 237, 243)", texto: "rgb(40, 50, 70)" },
};

const COLOR_POR_DEFECTO = { fondo: "rgb(180, 180, 180)", texto: "rgb(255, 255, 255)" };

/** El estilo de la pastilla de un tipo. */
function estiloTipo(tipo) {
  const color = COLORES_TIPO[String(tipo || "OTHER").toUpperCase()] || COLOR_POR_DEFECTO;
  return {
    backgroundColor: color.fondo,
    color: color.texto,
    display: "inline-block",
    minWidth: "26px",
    height: "16px",
    lineHeight: "16px",
    paddingLeft: "4px",
    paddingRight: "4px",
    textAlign: "center",
    fontSize: "9px",
    fontWeight: "700",
    fontFamily: "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace",
    borderRadius: "2px",
    letterSpacing: "0.5px",
  };
}

/** La etiqueta de un tipo. */
function etiquetaTipo(tipo) {
  const clave = String(tipo || "OTHER").toUpperCase();
  return clave === "OTHER" ? "??" : clave;
}
</script>

<template>
  <div class="mx-auto flex w-full max-w-6xl flex-col gap-5" data-testid="editor-bloques">
    <!-- Cabecera de la vista -->
    <div>
      <h1 class="text-lg font-semibold tracking-tight">Editor de bloques</h1>
      <p class="mt-0.5 text-xs text-muted-foreground">
        Selección de bloques del PLC y edición de sus propiedades.
      </p>
    </div>

    <Card v-if="!tia.conectado">
      <CardContent>
        <Empty data-testid="editor-sin-conexion">
          <EmptyHeader>
            <EmptyMedia variant="icon">
              <PlugIcon />
            </EmptyMedia>
            <EmptyTitle>Conecta a TIA Portal</EmptyTitle>
            <EmptyDescription>
              Desde la pestaña PLC pulsa 'Conectar' para empezar.
            </EmptyDescription>
          </EmptyHeader>
        </Empty>
      </CardContent>
    </Card>

    <Card v-else-if="!plc.seleccionado">
      <CardContent>
        <Empty>
          <EmptyHeader>
            <EmptyMedia variant="icon">
              <ClipboardListIcon />
            </EmptyMedia>
            <EmptyTitle>Selecciona un PLC</EmptyTitle>
            <EmptyDescription>
              En la pestaña PLC elige uno de los PLCs disponibles.
            </EmptyDescription>
          </EmptyHeader>
        </Empty>
      </CardContent>
    </Card>

    <Card v-else-if="!plc.escaneado">
      <CardContent>
        <Empty>
          <EmptyHeader>
            <EmptyMedia variant="icon">
              <TriangleAlertIcon />
            </EmptyMedia>
            <EmptyTitle>Contenido del PLC no disponible</EmptyTitle>
            <EmptyDescription>
              Pulsa 'Actualizar' en la pestaña PLC para escanearlo.
            </EmptyDescription>
          </EmptyHeader>
        </Empty>
      </CardContent>
    </Card>

    <template v-else>
      <p v-if="error" class="text-xs text-destructive" data-testid="editor-error">
        ✗ {{ error }}
      </p>

      <!-- Tarjeta de contexto: que PLC se esta editando y en que estado
            esta la operacion, al estilo de la tarjeta de estado de Plc.vue. -->
      <Card>
        <CardHeader>
          <CardTitle>Estado de la edición</CardTitle>
          <CardDescription>
            PLC seleccionado, bloques escaneados y selección actual.
          </CardDescription>
        </CardHeader>

        <CardContent>
          <dl class="grid gap-x-8 gap-y-4 sm:grid-cols-2 lg:grid-cols-5">
            <div class="lg:col-span-1">
              <dt
                class="text-xs font-medium uppercase tracking-wider text-muted-foreground"
              >
                PLC
              </dt>
              <dd class="mt-1 truncate font-mono text-sm">
                {{ plc.seleccionado || "—" }}
              </dd>
            </div>
            <div class="lg:col-span-1">
              <dt
                class="text-xs font-medium uppercase tracking-wider text-muted-foreground"
              >
                Tipo de bloque
              </dt>
              <dd class="mt-1 truncate text-sm">
                {{ tiposEscaneo || "—" }}
              </dd>
            </div>
            <div class="lg:col-span-1">
              <dt
                class="text-xs font-medium uppercase tracking-wider text-muted-foreground"
              >
                Bloques
              </dt>
              <dd class="mt-1 text-sm">{{ totalBloques }}</dd>
            </div>
            <div class="lg:col-span-1">
              <dt
                class="text-xs font-medium uppercase tracking-wider text-muted-foreground"
              >
                Seleccionados
              </dt>
              <dd class="mt-1 text-sm">{{ totalSeleccionados }}</dd>
            </div>
            <div class="sm:col-span-2 lg:col-span-1">
              <dt
                class="text-xs font-medium uppercase tracking-wider text-muted-foreground"
              >
                Proyecto
              </dt>
              <dd class="mt-1 truncate font-mono text-xs">
                {{ plc.proyecto?.ruta || "—" }}
              </dd>
            </div>
          </dl>
        </CardContent>
      </Card>

      <!-- Vista 1: el arbol del proyecto (modo idle). La edicion solo se
           entra desde aqui: el boton Editar prepara los bloques contra TIA. -->
      <Card v-if="modo === 'idle'" class="gap-3" data-testid="editor-arbol">
        <CardHeader>
          <CardTitle>Bloques del proyecto</CardTitle>
          <CardDescription>
            Marca los bloques a editar; una carpeta marca su contenido entero.
          </CardDescription>
          <CardAction class="flex items-center gap-3">
            <Badge variant="secondary">{{ totalSeleccionados }} seleccionados</Badge>
            <Button
              v-if="totalSeleccionados > 0"
              type="button"
              variant="link"
              size="xs"
              @click="limpiarSeleccion"
            >
              Limpiar
            </Button>
          </CardAction>
        </CardHeader>

        <CardContent class="flex flex-col gap-3">
          <div class="flex flex-wrap items-center gap-3 text-sm">
            <Label class="flex items-center gap-2">
              <Checkbox
                :model-value="
                  totalSeleccionados === totalBloques && totalBloques > 0
                    ? true
                    : totalSeleccionados > 0
                      ? 'indeterminate'
                      : false
                "
                data-testid="editor-seleccionar-todos"
                @update:model-value="alternarTodos"
              />
              <span>Seleccionar todos ({{ totalBloques }} bloques)</span>
            </Label>
            <Button type="button" variant="link" size="xs" @click="desplegarTodo">
              Expandir todo
            </Button>
            <Button type="button" variant="link" size="xs" @click="colapsarTodo">
              Colapsar todo
            </Button>
          </div>

          <!-- Tope en la escala de Tailwind, no en %: el porcentaje se
               resuelve contra la Card, que crece con el contenido, y al
               expandir la lista se disparaba hasta 613px. Con el tope
               fijo la lista scrollea dentro y la Card no crece. -->
          <div
            class="max-h-72 overflow-y-auto rounded-lg border text-sm"
            data-testid="editor-arbol-lista"
          >
            <ItemGroup class="gap-0!">
              <Item
                v-for="(nodo, indice) in nodos"
                :key="nodo.id"
                :class="
                  cn(
                    'cursor-pointer rounded-none border-0 hover:bg-muted/70',
                    indice < nodos.length - 1 && 'border-b! border-border',
                    {
                      'data-[state=on]:border-primary data-[state=on]:bg-primary/10':
                        estadoFila(nodo) === 'on',
                      'data-[state=mixed]:bg-primary/5': estadoFila(nodo) === 'mixed',
                    },
                  )
                "
                :data-state="estadoFila(nodo)"
                :style="{ paddingLeft: `calc(var(--spacing) * ${nodo.profundidad * 4 + 1})` }"
              >
                <ItemMedia class="size-4">
                  <!-- El plegado lo lleva el primitivo: el chevron es el trigger
                       (button con aria-expanded y data-state propios) y su estado
                       abierto/cerrado se coordina con el Set `desplegadas`. Las
                       filas hijas las pinta el v-for de `nodos`, que ya las omite
                       cuando la carpeta esta cerrada: el contenido no va en
                       CollapsibleContent porque duplicaria la logica de
                       visibilidad. -->
                  <Collapsible
                    v-if="nodo.tipo === 'carpeta' && nodo.tieneHijos"
                    :open="nodo.abierto"
                    @update:open="alternarDespliegue(nodo.ruta)"
                  >
                    <CollapsibleTrigger
                      class="inline-flex cursor-pointer select-none items-center justify-center p-0 text-muted-foreground hover:text-foreground"
                    >
                      <ChevronDownIcon v-if="nodo.abierto" class="size-3.5" />
                      <ChevronRightIcon v-else class="size-3.5" />
                    </CollapsibleTrigger>
                  </Collapsible>
                </ItemMedia>

                <Checkbox
                  v-if="nodo.tipo === 'carpeta'"
                  class="shrink-0"
                  :model-value="carpetaMarcada(nodo) ? true : carpetaParcial(nodo) ? 'indeterminate' : false"
                  @update:model-value="alternarCarpeta(nodo)"
                />
                <Checkbox
                  v-else
                  class="shrink-0"
                  :model-value="seleccionados.has(nodo.bloque.nombre)"
                  @update:model-value="alternar(nodo.bloque)"
                />

                <span
                  v-if="nodo.tipo === 'bloque'"
                  :style="estiloTipo(nodo.bloque.tipo)"
                  class="shrink-0"
                  :title="nodo.bloque.tipo"
                  >{{ etiquetaTipo(nodo.bloque.tipo) }}</span
                >
                <FolderOpenIcon
                  v-else-if="nodo.abierto"
                  class="size-4 shrink-0 text-muted-foreground"
                />
                <FolderIcon v-else class="size-4 shrink-0 text-muted-foreground" />

                <ItemContent class="min-w-0">
                  <ItemTitle
                    :class="
                      cn({
                        'font-semibold text-foreground': nodo.tipo === 'carpeta',
                        'font-mono text-foreground': nodo.tipo !== 'carpeta',
                      })
                    "
                  >
                    {{ nodo.tipo === 'carpeta' ? nodo.nombre : nodo.bloque.nombre }}
                  </ItemTitle>
                </ItemContent>

                <span
                  v-if="nodo.tipo === 'carpeta' && nodo.tieneHijos"
                  class="text-muted-foreground"
                >
                  ({{ nodo.total }} bloques)
                </span>
              </Item>
            </ItemGroup>
          </div>
        </CardContent>

        <CardFooter class="justify-between">
          <span class="text-xs text-muted-foreground">
            La edición trabaja sobre lo marcado aquí, en una sola pasada.
          </span>
          <Button
            type="button"
            :disabled="!puedeEditar"
            data-testid="editor-editar"
            @click="preparar"
          >
            {{ totalSeleccionados ? `Editar (${totalSeleccionados})` : "Editar" }}
          </Button>
        </CardFooter>
      </Card>

      <!-- Vista de preparacion: spinner centrado a ancho completo mientras
           el trabajo contra TIA prepara los bloques seleccionados. -->
      <Card v-else-if="modo === 'preparando'" class="gap-3">
        <CardContent
          class="flex flex-col items-center justify-center gap-3 text-xs text-muted-foreground"
          data-testid="editor-preparando"
        >
          <Spinner class="size-8 text-primary" />
          <p>Preparando {{ totalSeleccionados }} bloques contra TIA Portal…</p>
        </CardContent>
      </Card>

      <!-- Vista 2: la edicion de propiedades (modo editando). La seccion se
           gestiona en la vista del arbol: aqui solo se editan y se aplican. -->
      <Card v-else class="gap-3" data-testid="editor-propiedades">
        <CardHeader>
          <CardTitle>Edición de propiedades</CardTitle>
          <CardDescription>
            <strong class="text-foreground">Name</strong> y
            <strong class="text-foreground">Number</strong> se aplican contra TIA Portal.
            <strong class="text-foreground">Title</strong>,
            <strong class="text-foreground">Comment</strong>,
            <strong class="text-foreground">Author</strong> y
            <strong class="text-foreground">Version</strong> se aplican despues, en una segunda
            fase sobre el bloque exportado (SimaticSD).
          </CardDescription>
          <CardDescription
            v-if="notaVersionVisible"
            data-testid="editor-nota-version"
          >
            Editar Title, Comment, Author y Version necesita TIA Portal V21 o superior.
          </CardDescription>
          <p
            v-if="aplicando"
            class="text-sm text-primary"
            data-testid="editor-aplicando"
          >
            <Spinner data-icon="inline-start" />
            Aplicando cambios en TIA Portal (puede tardar minutos)…
          </p>
          <CardAction>
            <Badge>{{ totalSeleccionados }} seleccionados · {{ visibles.length }} visibles</Badge>
          </CardAction>
        </CardHeader>

        <CardContent class="flex flex-col gap-3">
          <div class="flex flex-wrap items-center gap-3">
            <Input
              v-model="filtro"
              type="text"
              placeholder="Filtrar por nombre o ruta…"
              class="w-64"
              data-testid="editor-filtro"
            />
            <ToggleGroup
              type="single"
              variant="outline"
              size="sm"
              :model-value="tipo"
              data-testid="editor-tipos"
              @update:model-value="cambiarTipo"
            >
              <ToggleGroupItem
                v-for="opcion in TIPOS_FILTRO"
                :key="opcion"
                :value="opcion"
              >
                {{ opcion === "" ? "Todos" : opcion }}
              </ToggleGroupItem>
            </ToggleGroup>
            <span class="ml-auto text-xs text-muted-foreground">
              Tab y Enter mueven el foco; Enter baja de fila, Shift+Enter sube.
            </span>
          </div>

          <!-- El marco lo pone el contenedor una sola vez (rounded-md
               border, como TablaDatos): el primitivo Table no lleva
               overflow-x-auto. El scroll vertical vive en este bloque;
               el tope es de la escala, no en %, porque el porcentaje se
               resolveria contra la Card y seguiria al contenido. -->
          <div
            class="min-h-56 max-h-72 overflow-auto rounded-md border"
            data-testid="editor-tabla"
            @keydown="moverFoco"
          >
            <Table>
              <TableHeader class="sticky top-0 bg-card text-muted-foreground">
                <TableRow>
                  <TableHead class="h-7 px-1.5">Tipo</TableHead>
                  <TableHead class="h-7 px-1.5">Name*</TableHead>
                  <TableHead class="h-7 px-1.5 text-right">Number*</TableHead>
                  <TableHead class="h-7 px-1.5">Title</TableHead>
                  <TableHead class="h-7 px-1.5">Comment</TableHead>
                  <TableHead class="h-7 px-1.5">Author</TableHead>
                  <TableHead class="h-7 px-1.5">Version</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                <TableRow v-for="bloque in visibles" :key="bloque.nombre">
                  <TableCell class="px-1.5 py-0.5">
                    <span :style="estiloTipo(bloque.tipo)" class="shrink-0" :title="bloque.tipo">
                      {{ etiquetaTipo(bloque.tipo) }}
                    </span>
                  </TableCell>
                  <TableCell class="px-1.5 py-0.5">
                    <Input
                      type="text"
                      :class="
                        cn('h-7 font-mono', {
                          'border-primary bg-primary/10': celdaCambiada(bloque, 'Name'),
                        })
                      "
                      :disabled="aplicando"
                      :model-value="valorPreparado(bloque.nombre, 'Name')"
                      :data-testid="'editor-nombre-' + bloque.nombre"
                      @update:model-value="guardarValor(bloque.nombre, 'Name', $event)"
                    />
                  </TableCell>
                  <TableCell class="px-1.5 py-0.5">
                    <Input
                      type="number"
                      :class="
                        cn('h-7 text-right font-mono', {
                          'border-primary bg-primary/10': celdaCambiada(bloque, 'Number'),
                        })
                      "
                      :disabled="aplicando"
                      :model-value="valorPreparado(bloque.nombre, 'Number')"
                      :data-testid="'editor-numero-' + bloque.nombre"
                      @update:model-value="guardarValor(bloque.nombre, 'Number', $event)"
                    />
                  </TableCell>
                  <TableCell class="px-1.5 py-0.5">
                    <Input
                      :class="
                        cn('h-7', clasesCampo(true), {
                          'border-primary bg-primary/10': celdaCambiada(bloque, 'Title'),
                        })
                      "
                      :model-value="valorPreparado(bloque.nombre, 'Title')"
                      :disabled="aplicando || !edicionOfflineDisponible"
                      :data-testid="'editor-titulo-' + bloque.nombre"
                      @update:model-value="guardarValor(bloque.nombre, 'Title', $event)"
                    />
                  </TableCell>
                  <TableCell class="px-1.5 py-0.5">
                    <Input
                      :class="
                        cn('h-7', clasesCampo(true), {
                          'border-primary bg-primary/10': celdaCambiada(bloque, 'Comment'),
                        })
                      "
                      :model-value="valorPreparado(bloque.nombre, 'Comment')"
                      :disabled="aplicando || !edicionOfflineDisponible"
                      :data-testid="'editor-comentario-' + bloque.nombre"
                      @update:model-value="guardarValor(bloque.nombre, 'Comment', $event)"
                    />
                  </TableCell>
                  <TableCell class="px-1.5 py-0.5">
                    <Input
                      :class="
                        cn('h-7', clasesCampo(false), {
                          'border-primary bg-primary/10': celdaCambiada(bloque, 'Author'),
                        })
                      "
                      :model-value="valorPreparado(bloque.nombre, 'Author')"
                      :disabled="aplicando || !edicionOfflineDisponible"
                      :data-testid="'editor-autor-' + bloque.nombre"
                      @update:model-value="guardarValor(bloque.nombre, 'Author', $event)"
                    />
                  </TableCell>
                  <TableCell class="px-1.5 py-0.5">
                    <Input
                      :class="
                        cn('h-7', clasesCampo(true), {
                          'border-primary bg-primary/10': celdaCambiada(bloque, 'Version'),
                        })
                      "
                      :model-value="valorPreparado(bloque.nombre, 'Version')"
                      :disabled="aplicando || !edicionOfflineDisponible"
                      :data-testid="'editor-version-' + bloque.nombre"
                      @update:model-value="guardarValor(bloque.nombre, 'Version', $event)"
                    />
                  </TableCell>
                </TableRow>
                <TableEmpty v-if="visibles.length === 0" :colspan="7">
                  Sin resultados con el filtro actual.
                </TableEmpty>
              </TableBody>
            </Table>
          </div>
        </CardContent>

        <CardFooter class="justify-between">
          <span class="text-xs text-muted-foreground">{{ textoCambios }}</span>
          <div class="flex items-center gap-2">
            <Button
              type="button"
              variant="link"
              :disabled="aplicando"
              data-testid="editor-cancelar"
              @click="cancelar"
            >
              Cancelar
            </Button>
            <Button
              type="button"
              :disabled="!numeroCambios || aplicando"
              data-testid="editor-aplicar-cambios"
              @click="aplicar"
            >
              Aplicar ({{ numeroCambios }})
            </Button>
          </div>
        </CardFooter>
      </Card>
    </template>
  </div>
</template>
