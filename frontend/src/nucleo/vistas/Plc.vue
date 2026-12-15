<script setup>
/**
 * Vista PLC: el estado de TIA Portal, los PLCs del proyecto abierto y el
 * contenido del PLC seleccionado (bloques, variables y tipos de usuario).
 *
 * Una sola superficie con tres bandas: estado de TIA, PLCs del proyecto y
 * contenido del PLC. La conexion se hace aqui, no en la barra superior.
 * Todas las operaciones contra TIA son trabajos: el backend responde 202 y
 * el resultado llega por el stream de eventos.
 */
import { computed, onMounted, ref } from "vue";
import { cn } from "cn";
import {
  CircleAlertIcon,
  CpuIcon,
  LockIcon,
  PackageOpenIcon,
  PlugIcon,
  PlugZapIcon,
  PowerIcon,
  RefreshCwIcon,
} from "lucide-vue-next";
import {
  Alert,
  AlertDescription,
  AlertTitle,
} from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Empty,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from "@/components/ui/empty";
import {
  Item,
  ItemActions,
  ItemContent,
  ItemDescription,
  ItemGroup,
  ItemMedia,
  ItemTitle,
} from "@/components/ui/item";
import { Separator } from "@/components/ui/separator";
import { Spinner } from "@/components/ui/spinner";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import TablaDatos from "../componentes/TablaDatos.vue";
import { usePlcStore } from "../stores/plc.js";
import { useTiaStore } from "../stores/tia.js";

const plc = usePlcStore();
const tia = useTiaStore();

/** Pestaña activa del contenido: bloques, variables o udt. */
const pestana = ref("bloques");

/** Las columnas de cada tabla del contenido, como las pide TablaDatos. */
const columnasBloques = [
  { clave: "nombre", titulo: "Nombre", mono: true },
  { clave: "tipo", titulo: "Tipo" },
  { clave: "numero", titulo: "Número", alineacion: "derecha" },
  { clave: "ruta", titulo: "Ruta", mono: true },
];

const columnasVariables = [
  { clave: "nombre", titulo: "Nombre", mono: true },
  { clave: "ruta", titulo: "Ruta", mono: true },
];

const columnasTipos = [
  { clave: "nombre", titulo: "Nombre", mono: true },
  { clave: "tipo", titulo: "Tipo" },
  { clave: "numero", titulo: "Número", alineacion: "derecha" },
  { clave: "ruta", titulo: "Ruta", mono: true },
];

/** Los tipos que puede tener un bloque: los que ofrece el filtro. */
const TIPOS_BLOQUES = ["OB", "DB", "FB", "FC"];

/**
 * Los bloques con el tipo normalizado a mayusculas: el filtro de TablaDatos
 * compara con igualdad, y el backend puede mandar el tipo en minusculas.
 */
const bloquesNormalizados = computed(() =>
  plc.bloques.map((bloque) => ({
    ...bloque,
    tipo: String(bloque.tipo || "OTHER").toUpperCase(),
  })),
);

/**
 * El aviso de la banda de estado: la conexion (``tia``) y las operaciones
 * sobre el PLC (busqueda, seleccion, escaneo) son fallos de TIA y se avisan
 * aqui todos.
 */
const avisoTia = computed(() => plc.error || tia.ultimo_error || tia.aviso || "");

/** El numero de equipos de la banda 2, con singular y plural. */
const textoEquipos = computed(
  () => `${plc.plcs.length} ${plc.plcs.length === 1 ? "equipo" : "equipos"}`,
);

onMounted(() => {
  if (tia.conectado && plc.plcs.length === 0) {
    plc.buscarPlcs();
  }
});
</script>

<template>
  <div class="mx-auto flex w-full max-w-6xl flex-col gap-5" data-testid="vista-plc">
    <!-- Cabecera de la vista -->
    <div>
      <h1 class="text-lg font-semibold tracking-tight">PLC</h1>
      <p class="mt-0.5 text-xs text-muted-foreground">
        Conexión con TIA Portal, PLCs del proyecto abierto y contenido del PLC
        seleccionado.
      </p>
    </div>

    <!-- La superficie: una sola, tres bandas -->
    <div class="rounded-xl border border-border bg-card">
      <!-- Banda 1: estado de TIA Portal -->
      <section class="px-6 py-5">
        <div class="flex flex-wrap items-start justify-between gap-4">
          <div class="flex min-w-0 items-start gap-3">
            <div
              aria-hidden="true"
              class="flex size-9 shrink-0 items-center justify-center rounded-lg bg-muted text-muted-foreground"
            >
              <PlugIcon class="size-4" />
            </div>
            <div class="min-w-0">
              <h2 class="text-sm font-medium">Estado de TIA Portal</h2>
              <p class="mt-0.5 text-xs text-muted-foreground">
                Worker del backend y sesión con TIA Portal.
              </p>
            </div>
          </div>
          <div class="flex items-center gap-2">
            <Button
              type="button"
              data-testid="plc-conectar"
              :disabled="tia.conectado || !!tia.trabajo_actual"
              @click="tia.conectar()"
            >
              <PlugZapIcon data-icon="inline-start" />
              Conectar
            </Button>
            <Button
              type="button"
              variant="outline"
              data-testid="plc-desconectar"
              :disabled="!tia.conectado || !!tia.trabajo_actual"
              @click="tia.desconectar()"
            >
              <PowerIcon data-icon="inline-start" />
              Desconectar
            </Button>
            <Button
              type="button"
              variant="outline"
              data-testid="plc-actualizar"
              :disabled="!plc.seleccionado || plc.ocupado"
              @click="plc.escanear()"
            >
              <Spinner v-if="plc.ocupado" data-icon="inline-start" />
              <RefreshCwIcon v-else data-icon="inline-start" />
              Actualizar
            </Button>
          </div>
        </div>

        <dl class="mt-5 grid gap-x-8 gap-y-4 sm:grid-cols-2 lg:grid-cols-6">
          <div class="lg:col-span-1">
            <dt
              class="text-xs font-medium uppercase tracking-wider text-muted-foreground"
            >
              Worker
            </dt>
            <dd class="mt-1 flex items-center gap-1.5 text-sm">
              <span class="size-1.5 rounded-full bg-green-500"></span>
              activo
            </dd>
          </div>
          <div class="lg:col-span-1">
            <dt
              class="text-xs font-medium uppercase tracking-wider text-muted-foreground"
            >
              TIA
            </dt>
            <dd class="mt-1 flex items-center gap-1.5 text-sm">
              <span
                class="size-1.5 rounded-full"
                :class="
                  cn({
                    'bg-green-500': tia.conectado,
                    'bg-muted-foreground/50': !tia.conectado,
                  })
                "
              ></span>
              <span>{{ tia.etiqueta }}</span>
            </dd>
          </div>
          <div class="sm:col-span-2 lg:col-span-1">
            <dt
              class="text-xs font-medium uppercase tracking-wider text-muted-foreground"
            >
              Proyecto
            </dt>
            <dd class="mt-1 font-mono text-xs">
              {{ plc.proyecto?.nombre || "—" }}
            </dd>
          </div>
          <div class="sm:col-span-2 lg:col-span-3">
            <dt
              class="text-xs font-medium uppercase tracking-wider text-muted-foreground"
            >
              Ruta
            </dt>
            <dd class="mt-1 truncate font-mono text-xs" data-testid="plc-ruta">
              {{ plc.proyecto?.ruta || "—" }}
            </dd>
          </div>
        </dl>

        <Alert
          v-if="avisoTia"
          variant="destructive"
          class="mt-5"
          data-testid="plc-error"
        >
          <CircleAlertIcon />
          <AlertTitle>Error en TIA Portal</AlertTitle>
          <AlertDescription>{{ avisoTia }}</AlertDescription>
        </Alert>
      </section>

      <!-- Las bandas de la superficie se delimitan con Separadores: la
         segunda solo aparece cuando hay banda de PLCs (si no, el estado
         vacio la sustituye y no lleva linea). -->
      <Separator />

      <!-- Banda 2: PLCs del proyecto -->
      <section v-if="plc.plcs.length > 0" class="px-6 py-5">
        <div class="mb-2.5 flex items-center justify-between gap-3">
          <h2
            class="text-xs font-semibold uppercase tracking-widest text-muted-foreground"
          >
            PLC del proyecto
          </h2>
          <span class="text-xs text-muted-foreground">{{ textoEquipos }}</span>
        </div>

        <ItemGroup class="gap-0!">
          <Item
            v-for="(disponible, indice) in plc.plcs"
            :key="disponible.nombre"
            as="button"
            type="button"
            class="cursor-pointer rounded-none border-0 hover:bg-muted/50"
            :class="[
              indice < plc.plcs.length - 1 ? 'border-b! border-border' : '',
              disponible.nombre === plc.seleccionado
                ? 'relative after:absolute after:inset-y-0 after:left-0 after:w-0.5 after:bg-primary bg-muted/50'
                : '',
            ]"
            :data-testid="'plc-card-' + disponible.nombre"
            :data-active="disponible.nombre === plc.seleccionado"
            @click="plc.seleccionar(disponible.nombre)"
          >
            <ItemMedia variant="icon" class="size-8 rounded-lg bg-muted">
              <CpuIcon />
            </ItemMedia>
            <ItemContent>
              <ItemTitle class="font-mono">{{ disponible.nombre }}</ItemTitle>
              <ItemDescription>
                {{ disponible.designacion || "modelo no disponible" }}
              </ItemDescription>
            </ItemContent>
            <ItemActions>
              <Badge
                v-if="disponible.nombre === plc.seleccionado"
                variant="secondary"
              >
                Seleccionado
              </Badge>
            </ItemActions>
          </Item>
        </ItemGroup>
      </section>
      <section v-else-if="tia.conectado" class="px-6 py-10">
        <Empty data-testid="plc-lista-vacia">
          <EmptyHeader>
            <EmptyMedia variant="icon">
              <PackageOpenIcon />
            </EmptyMedia>
            <EmptyTitle>No se han encontrado PLCs disponibles.</EmptyTitle>
            <EmptyDescription>
              Conecta a TIA Portal para buscar los equipos del proyecto abierto.
            </EmptyDescription>
          </EmptyHeader>
        </Empty>
      </section>
      <Separator v-if="plc.plcs.length > 0" />

      <!-- Banda 3: contenido del PLC -->
      <section v-if="plc.escaneado" class="px-6 py-5">
        <div class="flex flex-wrap items-start justify-between gap-3">
          <div class="min-w-0">
            <h2 class="text-sm font-medium">Contenido del PLC</h2>
            <p class="mt-0.5 text-xs text-muted-foreground">
              Bloques, tablas de variables y tipos de datos de usuario del PLC
              escaneado.
            </p>
          </div>
          <Badge variant="secondary" class="font-mono">{{ plc.seleccionado }}</Badge>
        </div>

        <Tabs v-model="pestana">
          <TabsList aria-label="Contenido del PLC">
            <TabsTrigger value="bloques">
              Bloques
              <span class="text-muted-foreground opacity-70">
                ({{ plc.bloques.length }})
              </span>
            </TabsTrigger>
            <TabsTrigger value="variables">
              Variables
              <span class="text-muted-foreground opacity-70">
                ({{ plc.tablas.length }})
              </span>
            </TabsTrigger>
            <TabsTrigger value="udt">
              UDT
              <span class="text-muted-foreground opacity-70">
                ({{ plc.tipos.length }})
              </span>
            </TabsTrigger>
          </TabsList>

          <!-- force-mount: cada pestana conserva el estado de su tabla al
               cambiar de pestana (filtro, orden, paginacion, columnas). Con
               force-mount reka-ui pinta los tres paneles a la vez, asi que el
               inactivo se oculta desde aqui con la clase hidden. -->
          <TabsContent value="bloques" force-mount :class="{ hidden: pestana !== 'bloques' }">
            <TablaDatos
              :columnas="columnasBloques"
              :filas="bloquesNormalizados"
              :tipos="TIPOS_BLOQUES"
              placeholder-filtro="Filtrar bloques…"
            />
            <p class="flex items-center gap-1.5 text-xs text-muted-foreground">
              <LockIcon class="size-3.5" />
              Solo lectura · el escaneo viene de TIA Portal.
            </p>
          </TabsContent>

          <TabsContent value="variables" force-mount :class="{ hidden: pestana !== 'variables' }">
            <TablaDatos
              :columnas="columnasVariables"
              :filas="plc.tablas"
              placeholder-filtro="Filtrar variables…"
            />
          </TabsContent>

          <TabsContent value="udt" force-mount :class="{ hidden: pestana !== 'udt' }">
            <TablaDatos
              :columnas="columnasTipos"
              :filas="plc.tipos"
              placeholder-filtro="Filtrar tipos…"
            />
          </TabsContent>
        </Tabs>
      </section>
      <section v-else-if="tia.conectado" class="px-6 py-10">
        <Empty data-testid="plc-vacio">
          <EmptyHeader>
            <EmptyMedia variant="icon">
              <PackageOpenIcon />
            </EmptyMedia>
            <EmptyTitle>
              {{
                plc.seleccionado
                  ? "El contenido del PLC está vacío."
                  : "Selecciona un PLC primero."
              }}
            </EmptyTitle>
            <EmptyDescription>
              Pulsa <strong class="text-foreground">"Actualizar"</strong> para
              escanear el PLC seleccionado.
            </EmptyDescription>
          </EmptyHeader>
        </Empty>
      </section>
    </div>
  </div>
</template>