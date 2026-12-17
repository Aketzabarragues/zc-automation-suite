<script setup>
/**
 * Definición programación: la consulta del Excel maestro.
 *
 * Vista de solo lectura: enseña lo que el backend tiene cacheado del Excel
 * (configuración, dispositivos, procesos y entidades). Subir un fichero es
 * un trabajo: el POST responde 202 y los datos llegan cuando el trabajo
 * termina, asi que la vista se recarga sola.
 */
import { computed, onMounted, ref, watch } from "vue";
import {
  ChartColumnIcon,
  CircleCheckIcon,
  CircleXIcon,
  FileSpreadsheetIcon,
  LayersIcon,
  RefreshCwIcon,
  SettingsIcon,
  TriangleAlertIcon,
  WorkflowIcon,
  XIcon,
  ZapIcon,
} from "@lucide/vue";
import { Alert, AlertAction, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  Empty,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from "@/components/ui/empty";
import {
  Table,
  TableBody,
  TableCell,
  TableEmpty,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { Spinner } from "@/components/ui/spinner";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { useExcelStore } from "../stores/excel.js";

const excel = useExcelStore();

/** Las pestanas grandes de la vista. */
const PESTANAS = [
  { clave: "configuracion", etiqueta: "Configuración", icono: SettingsIcon },
  { clave: "dispositivos", etiqueta: "Dispositivos", icono: ZapIcon },
  { clave: "procesos", etiqueta: "Procesos", icono: WorkflowIcon },
  { clave: "entidades", etiqueta: "Entidades", icono: LayersIcon },
];

/** Los subdominios de los procesos, en su orden. */
const SUBDOMINIOS_PROCESOS = [
  { clave: "Procesos", etiqueta: "Procesos" },
  { clave: "ParametrosEnteros", etiqueta: "Parámetros Enteros" },
  { clave: "ParametrosReales", etiqueta: "Parámetros Reales" },
  { clave: "Alarmas", etiqueta: "Alarmas" },
];

/** La pestaña grande activa. */
const pestana = ref("configuracion");

/** El tipo de dispositivo activo: el canonico, `DispED`, `DispEA`, ... */
const tipoDispositivo = ref("");

/** El subdominio de procesos activo. */
const subdominioProceso = ref("Procesos");

/** El input de fichero, para abrirlo desde un boton. */
const inputFichero = ref(null);

// ── las tablas ──────────────────────────────────────────────────────────────

/**
 * Normaliza una tabla del backend: `{columnas, etiquetas, filas}`.
 *
 * @param {object|null} tabla la tabla.
 * @returns {object} `{columnas, etiquetas, filas}`, siempre con las tres.
 */
function tablaDe(tabla) {
  if (!tabla) return { columnas: [], etiquetas: {}, filas: [] };
  return {
    columnas: Array.isArray(tabla.columnas) ? tabla.columnas : [],
    etiquetas: tabla.etiquetas && typeof tabla.etiquetas === "object" ? tabla.etiquetas : {},
    filas: Array.isArray(tabla.filas) ? tabla.filas : [],
  };
}

/**
 * Cuantas filas tiene una tabla.
 *
 * @param {object|null} tabla la tabla.
 * @returns {number} el numero de filas.
 */
function filasDe(tabla) {
  return tabla && Array.isArray(tabla.filas) ? tabla.filas.length : 0;
}

/**
 * El texto de una celda: los valores vacios salen como raya.
 *
 * @param {*} valor el valor de la celda.
 * @returns {string} el texto a mostrar.
 */
function textoCelda(valor) {
  if (valor === null || valor === undefined || valor === "") return "—";
  return valor;
}

/**
 * El titulo de una columna: la etiqueta del `col_labels` del config, o el
 * nombre del campo tal cual si no tiene.
 *
 * @param {string} columna el nombre del campo.
 * @returns {string} el titulo.
 */
function etiquetaDe(columna) {
  const etiquetas = tablaActiva.value.etiquetas || {};
  return etiquetas[columna] || columna;
}

/**
 * `true` si el valor parece un identificador de bloque o de tag.
 *
 * @param {*} valor el valor de la celda.
 * @returns {boolean} si va en monoespaciada.
 */
function esIdentificador(valor) {
  if (typeof valor !== "string") return false;
  const texto = valor.trim();
  if (!texto) return false;
  return /^[A-Za-z][A-Za-z0-9_]*$/.test(texto) && /[A-Z_]/.test(texto);
}

// ── las pestanas ────────────────────────────────────────────────────────────

/** Las pestanas grandes, con su contador. */
const pestanas = computed(() =>
  PESTANAS.map((item) => ({ ...item, contador: excel.contadores[item.clave] })),
);

/**
 * La etiqueta de un tipo de dispositivo: `DispED` -> `ED`, `DispM_VF` -> `MVF`.
 *
 * @param {string} canonico la clave del backend.
 * @returns {string} la etiqueta.
 */
function etiquetaTipo(canonico) {
  const corto = canonico.startsWith("Disp") ? canonico.slice(4) : canonico;
  return corto.replace(/_/g, "");
}

/** Los tipos de dispositivo, en el orden en que los manda el backend. */
const tiposDispositivo = computed(() =>
  (excel.dispositivos || []).map((tabla) => ({
    canonico: tabla.tipo,
    etiqueta: etiquetaTipo(tabla.tipo),
    contador: filasDe(tabla),
  })),
);

/** Los subdominios de los procesos, con su contador. */
const subdominiosProceso = computed(() => {
  const procesos = excel.procesos || {};
  const extras = Object.keys(procesos).filter(
    (clave) => !SUBDOMINIOS_PROCESOS.some((item) => item.clave === clave),
  );
  const lista = [
    ...SUBDOMINIOS_PROCESOS,
    ...extras.map((clave) => ({ clave, etiqueta: clave })),
  ];
  return lista.map((item) => ({ ...item, contador: filasDe(procesos[item.clave]) }));
});

/** La tabla de la pestaña activa. */
const tablaActiva = computed(() => {
  if (pestana.value === "dispositivos") {
    const tabla = (excel.dispositivos || []).find(
      (item) => item.tipo === tipoDispositivo.value,
    );
    return tablaDe(tabla);
  }
  if (pestana.value === "procesos") {
    return tablaDe(excel.procesos[subdominioProceso.value]);
  }
  if (pestana.value === "entidades") {
    return tablaDe(excel.entidades);
  }
  return tablaDe(excel.configuracion);
});

/** Texto del filtro generico sobre las celdas. */
const filtro = ref("");

/** Las filas visibles tras el filtro de texto. */
const filasFiltradas = computed(() => {
  const texto = filtro.value.trim().toLowerCase();
  if (!texto) return tablaActiva.value.filas;
  return tablaActiva.value.filas.filter((fila) =>
    tablaActiva.value.columnas.some((columna) =>
      String(textoCelda(fila[columna])).toLowerCase().includes(texto),
    ),
  );
});

// Si el tipo de dispositivo activo no existe (o no hay ninguno), se enseña
// el primero: la sub-pestaña nunca se queda en blanco.
watch(
  tiposDispositivo,
  (tipos) => {
    if (tipos.some((tipo) => tipo.canonico === tipoDispositivo.value)) return;
    tipoDispositivo.value = tipos.length ? tipos[0].canonico : "";
  },
  { immediate: true },
);

// ── la carga del Excel ─────────────────────────────────────────────────────

/** Sube el fichero elegido. El parseo lo hace el backend, en un trabajo. */
async function elegirFichero(evento) {
  const fichero = evento.target.files && evento.target.files[0];
  if (!fichero) return;
  await excel.subir(fichero);
  // Se vacia el input para que elegir el MISMO fichero otra vez dispare
  // el cambio.
  const el = inputFichero.value && inputFichero.value.$el;
  if (el) el.value = "";
}

/** Abre el selector de ficheros. */
function abrirSelector() {
  const el = inputFichero.value && inputFichero.value.$el;
  if (el) el.click();
}

onMounted(() => {
  excel.hidratar();
});
</script>

<template>
  <div class="mx-auto flex w-full max-w-6xl flex-col gap-5" data-testid="definicion-programacion">
    <!-- ── CARGA EXCEL ────────────────────────────────────────────────── -->
    <Card data-testid="definicion-carga">
      <CardHeader>
        <CardTitle class="flex items-center gap-2">
          <FileSpreadsheetIcon class="size-4" aria-hidden="true" />
          Carga excel
        </CardTitle>
        <CardDescription>
          El parseo lo hace el backend en un trabajo: los datos llegan cuando termina.
        </CardDescription>
      </CardHeader>
      <CardContent class="flex flex-col gap-2">
        <!-- El primitivo Input sirve para fichero: `type` y `accept` caen al
             input nativo por fall-through. `inputFichero.value` es la
             instancia; el nodo nativo esta en `.$el` (`.files`, `.value`,
             `.click()`). -->
        <div class="flex items-center gap-3">
          <Input
            ref="inputFichero"
            type="file"
            accept=".xlsx"
            data-testid="definicion-fichero"
            class="flex-1 text-xs text-foreground file:mr-2 file:py-1 file:px-2 file:rounded file:border-0 file:bg-muted file:text-foreground"
            :disabled="excel.subiendo"
            @change="elegirFichero"
          />
          <Button
            type="button"
            variant="outline"
            size="sm"
            data-testid="definicion-reseleccionar"
            :disabled="excel.subiendo"
            @click="abrirSelector"
          >
            <RefreshCwIcon data-icon="inline-start" aria-hidden="true" />
            Volver a seleccionar
          </Button>
        </div>

        <p
          v-if="excel.subiendo"
          class="flex items-center gap-2 text-xs text-muted-foreground"
          data-testid="definicion-subiendo"
        >
          <Spinner />
          Subiendo el Excel…
        </p>

        <div v-if="excel.cargado" class="mt-2 text-xs">
          <p
            class="text-success font-semibold flex items-center gap-1.5"
            data-testid="definicion-cargado"
          >
            <CircleCheckIcon class="size-4" aria-hidden="true" />
            Excel cargado
          </p>
          <p
            class="text-muted-foreground mt-1 flex items-center gap-1.5"
            data-testid="definicion-archivo"
          >
            <FileSpreadsheetIcon class="size-4" aria-hidden="true" />
            Último archivo: <span class="font-mono text-foreground">{{ excel.archivo }}</span>
          </p>
        </div>
      </CardContent>
    </Card>

    <!-- ── ERROR ──────────────────────────────────────────────────────── -->
    <Alert v-if="excel.error" variant="destructive" data-testid="definicion-error">
      <CircleXIcon aria-hidden="true" />
      <AlertTitle>No se pudo leer el Excel</AlertTitle>
      <AlertDescription>{{ excel.error }}</AlertDescription>
      <AlertAction>
        <Button
          type="button"
          variant="ghost"
          size="icon"
          title="Cerrar el aviso"
          aria-label="Cerrar"
          data-testid="definicion-error-cerrar"
          @click="excel.limpiarError()"
        >
          <XIcon class="size-4" aria-hidden="true" />
        </Button>
      </AlertAction>
    </Alert>

    <!-- ── AVISOS ─────────────────────────────────────────────────────── -->
    <Alert
      v-if="excel.avisos.length"
      class="bg-warning/10 border-warning text-warning"
      data-testid="definicion-avisos"
    >
      <TriangleAlertIcon aria-hidden="true" />
      <AlertTitle>Avisos del Excel</AlertTitle>
      <AlertDescription class="text-warning/85">
        <template v-for="(aviso, indice) in excel.avisos" :key="indice">
          <br v-if="indice > 0" />{{ aviso }}
        </template>
      </AlertDescription>
    </Alert>

    <!-- ── CONTENIDO ───────────────────────────────────────────────────── -->
    <Card v-if="excel.cargado || excel.subiendo" data-testid="definicion-contenido">
      <CardHeader>
        <CardTitle>Excel maestro</CardTitle>
        <CardDescription>
          Lo que el backend tiene en cache del ultimo Excel subido.
        </CardDescription>
      </CardHeader>
      <CardContent class="flex flex-col gap-3">
        <template v-if="excel.cargado">
          <Tabs v-model="pestana">
            <div class="overflow-x-auto pb-1" data-testid="definicion-pestanas">
              <TabsList class="w-max min-w-full">
                <TabsTrigger
                  v-for="item in pestanas"
                  :key="item.clave"
                  :value="item.clave"
                  :data-testid="'definicion-pestana-' + item.clave"
                >
                  <component :is="item.icono" class="size-4 mr-1" aria-hidden="true" />
                  {{ item.etiqueta }}
                  <span class="ml-2 text-xs opacity-70">({{ item.contador }})</span>
                </TabsTrigger>
              </TabsList>
            </div>
          </Tabs>

          <Tabs v-if="pestana === 'dispositivos'" v-model="tipoDispositivo">
            <div class="overflow-x-auto pb-1" data-testid="definicion-subpestanas-dispositivos">
              <TabsList class="w-max min-w-full">
                <TabsTrigger
                  v-for="tipo in tiposDispositivo"
                  :key="tipo.canonico"
                  :value="tipo.canonico"
                  :data-testid="'definicion-subpestana-' + tipo.canonico"
                >
                  {{ tipo.etiqueta }}
                  <span class="ml-1 text-xs opacity-70">({{ tipo.contador }})</span>
                </TabsTrigger>
              </TabsList>
            </div>
          </Tabs>

          <Tabs v-if="pestana === 'procesos'" v-model="subdominioProceso">
            <div class="overflow-x-auto pb-1" data-testid="definicion-subpestanas-procesos">
              <TabsList class="w-max min-w-full">
                <TabsTrigger
                  v-for="sub in subdominiosProceso"
                  :key="sub.clave"
                  :value="sub.clave"
                  :data-testid="'definicion-subpestana-' + sub.clave"
                >
                  {{ sub.etiqueta }}
                  <span class="ml-1 text-xs opacity-70">({{ sub.contador }})</span>
                </TabsTrigger>
              </TabsList>
            </div>
          </Tabs>

          <!-- el filtro de la tabla -->
          <div class="flex flex-wrap items-center gap-3 py-4">
            <Input
              v-model="filtro"
              type="text"
              placeholder="Filtrar por cualquier celda…"
              class="w-64"
              data-testid="definicion-filtro"
            />
          </div>

          <div
            class="min-h-56 overflow-auto rounded-lg border border-border"
            data-testid="definicion-tabla"
          >
            <Table data-testid="definicion-tabla-datos">
              <TableHeader class="sticky top-0 bg-muted">
                <TableRow>
                  <TableHead
                    v-for="columna in tablaActiva.columnas"
                    :key="columna"
                    class="text-muted-foreground"
                  >
                    {{ etiquetaDe(columna) }}
                  </TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                <TableRow v-for="(fila, indice) in filasFiltradas" :key="indice">
                  <TableCell
                    v-for="columna in tablaActiva.columnas"
                    :key="columna"
                    class="align-top text-foreground"
                    :class="esIdentificador(fila[columna]) ? 'font-mono' : ''"
                  >
                    {{ textoCelda(fila[columna]) }}
                  </TableCell>
                </TableRow>
                <TableEmpty v-if="filasFiltradas.length === 0" :colspan="Math.max(tablaActiva.columnas.length, 1)">
                  {{ filtro ? "Sin resultados con el filtro actual." : "Sin filas." }}
                </TableEmpty>
              </TableBody>
            </Table>
          </div>
          <div class="flex items-center py-2 text-sm text-muted-foreground">
            {{ filasFiltradas.length }} de {{ tablaActiva.filas.length }}
            fila{{ filasFiltradas.length === 1 ? "" : "s" }}
          </div>
        </template>

        <div v-else-if="excel.subiendo" class="flex flex-col gap-3" data-testid="definicion-cargando">
          <Skeleton class="h-8 w-64" />
          <Skeleton class="h-40 w-full" />
        </div>
      </CardContent>
    </Card>

    <Card v-else>
      <CardContent>
        <Empty data-testid="definicion-vacio">
          <EmptyHeader>
            <EmptyMedia variant="icon">
              <ChartColumnIcon />
            </EmptyMedia>
            <EmptyTitle>La cache del excel está vacía.</EmptyTitle>
            <EmptyDescription>
              Sube un Excel con el selector de ficheros de <strong class="text-primary-texto">"Carga excel"</strong>.
            </EmptyDescription>
          </EmptyHeader>
        </Empty>
      </CardContent>
    </Card>
  </div>
</template>