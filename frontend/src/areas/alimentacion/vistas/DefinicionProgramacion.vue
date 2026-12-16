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
import { ChartColumnIcon } from "@lucide/vue";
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
import { Separator } from "@/components/ui/separator";
import { Skeleton } from "@/components/ui/skeleton";
import { Spinner } from "@/components/ui/spinner";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { useExcelStore } from "../stores/excel.js";

const excel = useExcelStore();

/** Las pestanas grandes de la vista. */
const PESTANAS = [
  { clave: "configuracion", etiqueta: "Configuración", icono: "⚙️" },
  { clave: "dispositivos", etiqueta: "Dispositivos", icono: "📟" },
  { clave: "procesos", etiqueta: "Procesos", icono: "📋" },
  { clave: "entidades", etiqueta: "Entidades", icono: "🗂️" },
];

/** Los subdominios de los procesos, en su orden. */
const SUBDOMINIOS_PROCESOS = [
  { clave: "Procesos", etiqueta: "Procesos" },
  { clave: "ParametrosEnteros", etiqueta: "Parámetros Enteros" },
  { clave: "ParametrosReales", etiqueta: "Parametros Reales" },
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
  <section class="flex-1 min-h-0 flex flex-col gap-4" data-testid="definicion-programacion">
    <!-- ── CARGA EXCEL ────────────────────────────────────────────────── -->
    <Card data-testid="definicion-carga">
      <CardHeader>
        <CardTitle>Carga excel</CardTitle>
        <CardDescription>
          El parseo lo hace el backend en un trabajo: los datos llegan cuando termina.
        </CardDescription>
      </CardHeader>
      <CardContent>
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
            🔄 Volver a seleccionar
          </Button>
        </div>

        <p
          v-if="excel.subiendo"
          class="mt-2 flex items-center gap-2 text-xs text-muted-foreground"
          data-testid="definicion-subiendo"
        >
          <Spinner />
          Subiendo el Excel…
        </p>

        <div v-if="excel.cargado" class="mt-2 text-xs">
          <p class="text-success font-semibold" data-testid="definicion-cargado">✅ Excel cargado</p>
          <p class="text-muted-foreground mt-1" data-testid="definicion-archivo">
            📎 Último archivo: <span class="font-mono text-foreground">{{ excel.archivo }}</span>
          </p>
        </div>
      </CardContent>
    </Card>

    <!-- ── ERROR ──────────────────────────────────────────────────────── -->
    <div
      v-if="excel.error"
      class="flex items-start gap-3 bg-card border border-destructive rounded p-3 text-xs text-destructive"
      data-testid="definicion-error"
    >
      <span class="flex-1">✗ {{ excel.error }}</span>
      <Button
        type="button"
        variant="ghost"
        size="icon"
        class="shrink-0 text-destructive"
        title="Cerrar el aviso"
        data-testid="definicion-error-cerrar"
        @click="excel.limpiarError()"
      >
        ✕
      </Button>
    </div>

    <!-- ── AVISOS ─────────────────────────────────────────────────────── -->
    <div
      v-if="excel.avisos.length"
      class="bg-card border border-warning rounded p-3 text-xs text-warning"
      data-testid="definicion-avisos"
    >
      <p
        v-for="(aviso, indice) in excel.avisos"
        :key="indice"
        class="flex items-start gap-2"
        :class="indice > 0 ? 'mt-1' : ''"
      >
        <span class="text-warning">⚠️</span>
        <span>{{ aviso }}</span>
      </p>
    </div>

    <!-- ── CONTENIDO ───────────────────────────────────────────────────── -->
    <Card class="flex-1 min-h-0 flex flex-col" data-testid="definicion-contenido">
      <CardHeader>
        <CardTitle>Excel maestro</CardTitle>
        <CardDescription>
          Lo que el backend tiene en cache del ultimo Excel subido.
        </CardDescription>
      </CardHeader>
      <CardContent class="flex min-h-0 flex-1 flex-col">
      <template v-if="excel.cargado">
        <Tabs v-model="pestana">
          <div class="overflow-x-auto" data-testid="definicion-pestanas">
            <TabsList>
              <TabsTrigger
                v-for="item in pestanas"
                :key="item.clave"
                :value="item.clave"
                :data-testid="'definicion-pestana-' + item.clave"
              >
                <span class="mr-1">{{ item.icono }}</span>
                {{ item.etiqueta }}
                <span class="ml-2 text-xs opacity-70">({{ item.contador }})</span>
              </TabsTrigger>
            </TabsList>
          </div>
          <!-- TabsList no dibuja linea propia: la tira de pestanas la
               subraya el Separador. -->
          <Separator />
        </Tabs>

        <Tabs v-if="pestana === 'dispositivos'" v-model="tipoDispositivo" class="mt-3">
          <div class="overflow-x-auto" data-testid="definicion-subpestanas-dispositivos">
            <TabsList>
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
          <Separator />
        </Tabs>

        <Tabs v-if="pestana === 'procesos'" v-model="subdominioProceso" class="mt-3">
          <div class="overflow-x-auto" data-testid="definicion-subpestanas-procesos">
            <TabsList>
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
          <Separator />
        </Tabs>

        <div
          class="mt-3 flex-1 min-h-0 overflow-auto bg-card border border-border rounded"
          data-testid="definicion-tabla"
        >
          <Table data-testid="definicion-tabla-datos">
            <TableHeader class="sticky top-0 bg-muted text-xs uppercase">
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
              <TableRow v-for="(fila, indice) in tablaActiva.filas" :key="indice">
                <TableCell
                  v-for="columna in tablaActiva.columnas"
                  :key="columna"
                  class="align-top text-foreground"
                  :class="esIdentificador(fila[columna]) ? 'font-mono' : ''"
                >
                  {{ textoCelda(fila[columna]) }}
                </TableCell>
              </TableRow>
              <TableEmpty v-if="tablaActiva.filas.length === 0" :colspan="Math.max(tablaActiva.columnas.length, 1)">
                Sin filas.
              </TableEmpty>
            </TableBody>
          </Table>
        </div>
      </template>

      <div v-else-if="excel.subiendo" class="flex flex-col gap-3" data-testid="definicion-cargando">
        <Skeleton class="h-8 w-64" />
        <Skeleton class="h-40 w-full" />
      </div>

      <Empty v-else class="border" data-testid="definicion-vacio">
        <EmptyHeader>
          <EmptyMedia variant="icon">
            <ChartColumnIcon />
          </EmptyMedia>
          <EmptyTitle>La cache del excel está vacía.</EmptyTitle>
          <EmptyDescription>
            Sube un Excel con el selector de ficheros de <span class="font-semibold text-primary-texto">"Carga excel"</span>.
          </EmptyDescription>
        </EmptyHeader>
      </Empty>
      </CardContent>
    </Card>
  </section>
</template>
