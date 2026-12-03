<script setup>
/**
 * Vista PLC: el estado de TIA, los PLCs disponibles y el contenido del PLC
 * seleccionado (bloques, variables y tipos de usuario).
 *
 * La conexion se hace aqui, no en la barra superior. Todas las operaciones
 * contra TIA son trabajos: el backend responde 202 y el resultado llega por
 * el stream de eventos.
 */
import { computed, onMounted, ref } from "vue";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Separator } from "@/components/ui/separator";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import {
  TableBody,
  TableCell,
  TableEmpty,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { usePlcStore } from "../stores/plc.js";
import { useTiaStore } from "../stores/tia.js";

const plc = usePlcStore();
const tia = useTiaStore();

/** Pestaña activa: bloques, variables o udt. */
const pestana = ref("bloques");

/** El estado de TIA, para la lista de "Estado del sistema". */
const estadoTia = computed(() => (tia.conectado ? "connected" : "idle"));

/** El color del estado de TIA. */
const claseTia = computed(() =>
  tia.conectado ? "text-green-600 font-semibold" : "text-muted-foreground font-semibold",
);

/** `true` si se puede conectar. */
const puedeConectar = computed(() => !tia.conectado && !tia.ocupado);

/** `true` si se puede desconectar. */
const puedeDesconectar = computed(() => tia.conectado && !tia.ocupado);

/** Los bloques agrupados por tipo, como en la version anterior. */
const TIPOS = ["OB", "DB", "FB", "FC", "UDT", "OTHER"];

const bloquesAgrupados = computed(() => {
  const grupos = new Map();
  for (const bloque of plc.bloques) {
    const tipo = String(bloque.tipo || "OTHER").toUpperCase();
    if (!grupos.has(tipo)) grupos.set(tipo, []);
    grupos.get(tipo).push(bloque);
  }
  for (const lista of grupos.values()) {
    lista.sort((a, b) => String(a.nombre).localeCompare(String(b.nombre), undefined, {
      sensitivity: "base",
      numeric: true,
    }));
  }
  const salida = [];
  for (const tipo of TIPOS) {
    const lista = grupos.get(tipo);
    if (lista && lista.length) salida.push({ tipo, bloques: lista });
  }
  for (const [tipo, lista] of grupos) {
    if (TIPOS.includes(tipo)) continue;
    if (lista.length) salida.push({ tipo, bloques: lista });
  }
  return salida;
});

/** Las filas de la pestaña activa. */
const filas = computed(() => {
  if (pestana.value === "variables") return plc.tablas;
  if (pestana.value === "udt") return plc.tipos;
  return [];
});

/** El numero de una celda. Vacio cuando el bloque no tiene numero. */
function numero(valor) {
  if (valor === null || valor === undefined || valor === "") return "—";
  return String(valor);
}

/** El texto de una celda. */
function texto(valor) {
  if (valor === null || valor === undefined || valor === "") return "—";
  return String(valor);
}

/** Escanea el PLC seleccionado. */
function actualizar() {
  plc.escanear();
}

onMounted(() => {
  if (tia.conectado && plc.plcs.length === 0) {
    plc.buscarPlcs();
  }
});
</script>

<template>
  <section class="flex min-h-0 flex-1 flex-col overflow-hidden" data-testid="vista-plc">
    <Card class="mb-4" data-testid="plc-card-info">
      <CardContent class="grid gap-x-6 gap-y-3 md:grid-cols-2">
        <div>
          <h3 class="mb-2 text-sm font-medium">Estado del sistema</h3>
          <ul class="space-y-1 text-sm text-muted-foreground">
            <li class="flex items-center gap-2">
              <span class="text-green-600">●</span>
              <span>Worker:</span>
              <span class="text-green-600 font-semibold">activo</span>
            </li>
            <li class="flex items-center gap-2">
              <span :class="claseTia">●</span>
              <span>TIA:</span>
              <span :class="claseTia">{{ estadoTia }}</span>
            </li>
            <li v-if="plc.proyecto && plc.proyecto.nombre" class="flex items-center gap-2">
              <span>●</span>
              <span>Proyecto:</span>
              <span class="font-mono text-foreground">{{ plc.proyecto.nombre }}</span>
            </li>
            <li v-if="plc.proyecto && plc.proyecto.ruta" class="flex items-center gap-2">
              <span>●</span>
              <span>Ruta:</span>
              <span class="break-all font-mono" data-testid="plc-ruta">
                {{ plc.proyecto.ruta }}
              </span>
            </li>
          </ul>
        </div>

        <div>
          <h3 class="mb-2 text-sm font-medium">Controles</h3>
          <div class="grid grid-cols-2 gap-2">
            <Button type="button" :disabled="!puedeConectar" data-testid="plc-conectar" @click="tia.conectar()">
              <span aria-hidden="true">🔌</span>
              Conectar
            </Button>
            <Button
              type="button"
              variant="outline"
              :disabled="!puedeDesconectar"
              data-testid="plc-desconectar"
              @click="tia.desconectar()"
            >
              <span aria-hidden="true">⏏</span>
              Desconectar
            </Button>
          </div>
          <p v-if="tia.ultimo_error" class="mt-2 text-sm text-destructive" data-testid="plc-error">
            {{ tia.ultimo_error }}
          </p>
        </div>
      </CardContent>

      <Separator />

      <CardContent>
        <div class="mb-2 flex items-center justify-between gap-3">
          <h3 class="text-sm font-medium">PLC disponibles</h3>
          <Button
            type="button"
            variant="outline"
            size="sm"
            :disabled="!plc.seleccionado || plc.ocupado"
            data-testid="plc-actualizar"
            @click="actualizar"
          >
            <span :class="plc.ocupado ? 'animate-spin' : ''" aria-hidden="true">↻</span>
            Actualizar
          </Button>
        </div>

        <div v-if="plc.plcs.length > 0" class="flex flex-col gap-3" data-testid="plc-lista">
          <Button
            v-for="disponible in plc.plcs"
            :key="disponible.nombre"
            type="button"
            variant="outline"
            :data-testid="'plc-card-' + disponible.nombre"
            :data-active="disponible.nombre === plc.seleccionado"
            :class="[
              'h-auto w-full justify-between gap-4 p-4',
              disponible.nombre === plc.seleccionado
                ? 'border-green-500 bg-green-50 ring-1 ring-green-500'
                : '',
            ]"
            @click="plc.seleccionar(disponible.nombre)"
          >
            <div class="flex min-w-0 flex-1 items-center gap-4">
              <div
                :class="[
                  'flex h-10 w-10 shrink-0 items-center justify-center rounded-xl text-lg transition-colors',
                  disponible.nombre === plc.seleccionado
                    ? 'bg-green-500 text-white'
                    : 'bg-muted text-muted-foreground group-hover:bg-accent group-hover:text-primary',
                ]"
              >
                <span aria-hidden="true">&#128187;</span>
              </div>
              <div class="min-w-0 flex-1 text-left">
                <h4
                  :class="[
                    'mb-1 truncate font-mono text-sm font-bold leading-none',
                    disponible.nombre === plc.seleccionado ? 'text-green-800' : 'text-foreground',
                  ]"
                >
                  {{ disponible.nombre }}
                </h4>
                <p class="truncate text-xs text-muted-foreground">
                  {{ disponible.designacion || "modelo no disponible" }}
                </p>
              </div>
            </div>
            <div
              :class="[
                'shrink-0 rounded-full border px-5 py-2 text-xs font-bold transition-colors',
                disponible.nombre === plc.seleccionado
                  ? 'border-green-300 bg-muted text-green-700'
                  : 'border-border bg-muted text-muted-foreground group-hover:border-primary group-hover:bg-accent group-hover:text-primary',
              ]"
            >
              {{ disponible.nombre === plc.seleccionado ? "Seleccionado" : "Seleccionar" }}
            </div>
          </Button>
        </div>

        <div
          v-else
          class="flex items-center justify-center rounded-lg border border-dashed p-6 text-center text-sm text-muted-foreground"
          data-testid="plc-lista-vacia"
        >
          No se han encontrado PLCs disponibles.
        </div>
      </CardContent>
    </Card>

    <Card class="mb-4 min-h-0 flex-1" data-testid="plc-card-tabla">
      <CardContent class="flex min-h-0 flex-1 flex-col">
        <Tabs v-if="plc.escaneado" v-model="pestana" class="min-h-0 flex-1">
          <TabsList>
            <TabsTrigger value="bloques">
              Bloques
              <span class="text-muted-foreground">({{ plc.bloques.length }})</span>
            </TabsTrigger>
            <TabsTrigger value="variables">
              Variables
              <span class="text-muted-foreground">({{ plc.tablas.length }})</span>
            </TabsTrigger>
            <TabsTrigger value="udt">
              UDT
              <span class="text-muted-foreground">({{ plc.tipos.length }})</span>
            </TabsTrigger>
          </TabsList>

          <TabsContent value="bloques" class="min-h-0">
            <div class="h-full overflow-auto rounded-lg border">
              <table class="w-full caption-bottom text-sm">
                <TableHeader class="sticky top-0 bg-muted text-xs uppercase">
                  <TableRow>
                    <TableHead class="text-muted-foreground">Nombre</TableHead>
                    <TableHead class="text-muted-foreground">Tipo</TableHead>
                    <TableHead class="text-muted-foreground">Número</TableHead>
                    <TableHead class="text-muted-foreground">Ruta</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  <template v-for="grupo in bloquesAgrupados" :key="grupo.tipo">
                    <TableRow class="bg-muted/50">
                      <TableCell :colspan="4" class="text-xs uppercase text-muted-foreground">
                        <span class="inline-block min-w-12 font-mono">{{ grupo.tipo }}</span>
                        <span class="ml-2 normal-case">
                          {{ grupo.bloques.length }}
                          {{ grupo.bloques.length === 1 ? "bloque" : "bloques" }}
                        </span>
                      </TableCell>
                    </TableRow>
                    <TableRow
                      v-for="bloque in grupo.bloques"
                      :key="bloque.ruta + '/' + bloque.nombre"
                    >
                      <TableCell class="pl-6 font-mono">{{ bloque.nombre }}</TableCell>
                      <TableCell class="font-mono text-muted-foreground">{{
                        bloque.tipo
                      }}</TableCell>
                      <TableCell class="font-mono">{{ numero(bloque.numero) }}</TableCell>
                      <TableCell class="font-mono text-muted-foreground">{{
                        texto(bloque.ruta)
                      }}</TableCell>
                    </TableRow>
                  </template>
                  <TableEmpty v-if="bloquesAgrupados.length === 0" :colspan="4">
                    ⚠️ No hay bloques escaneados. Pulsa "↻ Actualizar" para escanear el PLC.
                  </TableEmpty>
                </TableBody>
              </table>
            </div>
          </TabsContent>

          <TabsContent value="variables" class="min-h-0">
            <div class="h-full overflow-auto rounded-lg border">
              <table class="w-full caption-bottom text-sm">
                <TableHeader class="sticky top-0 bg-muted text-xs uppercase">
                  <TableRow>
                    <TableHead class="text-muted-foreground">Nombre</TableHead>
                    <TableHead class="text-muted-foreground">Ruta</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  <TableRow v-for="tabla in filas" :key="tabla.nombre">
                    <TableCell class="font-mono">{{ tabla.nombre }}</TableCell>
                    <TableCell class="font-mono text-muted-foreground">{{
                      texto(tabla.ruta)
                    }}</TableCell>
                  </TableRow>
                  <TableEmpty v-if="filas.length === 0" :colspan="2">
                    ⚠️ No hay variables (tablas de tags) escaneadas. Pulsa "↻ Actualizar".
                  </TableEmpty>
                </TableBody>
              </table>
            </div>
          </TabsContent>

          <TabsContent value="udt" class="min-h-0">
            <div class="h-full overflow-auto rounded-lg border">
              <table class="w-full caption-bottom text-sm">
                <TableHeader class="sticky top-0 bg-muted text-xs uppercase">
                  <TableRow>
                    <TableHead class="text-muted-foreground">Nombre</TableHead>
                    <TableHead class="text-muted-foreground">Tipo</TableHead>
                    <TableHead class="text-muted-foreground">Número</TableHead>
                    <TableHead class="text-muted-foreground">Ruta</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  <TableRow v-for="tipo in filas" :key="tipo.nombre">
                    <TableCell class="font-mono">{{ tipo.nombre }}</TableCell>
                    <TableCell class="font-mono text-muted-foreground">{{ tipo.tipo }}</TableCell>
                    <TableCell class="font-mono">{{ numero(tipo.numero) }}</TableCell>
                    <TableCell class="font-mono text-muted-foreground">{{ texto(tipo.ruta) }}</TableCell>
                  </TableRow>
                  <TableEmpty v-if="filas.length === 0" :colspan="4">
                    ⚠️ No hay tipos de datos de usuario escaneados. Pulsa "↻ Actualizar".
                  </TableEmpty>
                </TableBody>
              </table>
            </div>
          </TabsContent>
        </Tabs>

        <div
          v-else
          class="flex flex-1 items-center justify-center rounded-lg border border-dashed p-10 text-center text-muted-foreground"
          data-testid="plc-vacio"
        >
          <div>
            <div class="mb-3 text-5xl opacity-40">📦</div>
            <p v-if="!plc.seleccionado" class="mb-2">Selecciona un PLC primero.</p>
            <p v-else class="mb-2">El contenido del PLC está vacío.</p>
            <p class="text-xs">
              Pulsa
              <strong class="text-primary">"↻ Actualizar"</strong> para escanear el PLC.
            </p>
          </div>
        </div>
      </CardContent>
    </Card>
  </section>
</template>
