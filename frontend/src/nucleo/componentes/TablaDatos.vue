<script setup>
/**
 * Datatable generico (guia de shadcn-vue): filtro, orden por cabecera,
 * visibilidad de columnas y paginacion. El estado es interno y se expone
 * con defineExpose: una instancia por pestana, cada una conserva el suyo.
 */
import { computed, ref } from "vue";
import {
  ArrowDownIcon,
  ArrowUpIcon,
  ChevronDownIcon,
  ChevronLeftIcon,
  ChevronRightIcon,
  ChevronsLeftIcon,
  ChevronsRightIcon,
  ChevronsUpDownIcon,
  EyeOffIcon,
} from "lucide-vue-next";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuCheckboxItem,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Table,
  TableBody,
  TableCell,
  TableEmpty,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";

const props = defineProps({
  /** { clave, titulo, alineacion? ("derecha"), mono? } */
  columnas: { type: Array, required: true },
  filas: { type: Array, required: true },
  /** Valores posibles del filtro por tipo; sin el, no se pinta el Select. */
  tipos: { type: Array, required: false, default: null },
  placeholderFiltro: { type: String, required: true },
});

/** Valor interno de "todos los tipos": el Select de reka no admite "". */
const TODOS = "todos";
const TAMANOS = [10, 20, 30, 40, 50];

const estado = ref({
  filtro: "",
  tipo: "",
  orden: props.columnas[0]?.clave ?? "",
  direccion: "asc",
  pagina: 0,
  tamano: 10,
  ocultas: new Set(),
});

const columnasVisibles = computed(() =>
  props.columnas.filter((columna) => !estado.value.ocultas.has(columna.clave)),
);

/** Filas filtradas y ordenadas, como el row model de TanStack. */
const filasFiltradas = computed(() => {
  let filas = props.filas;

  const texto = estado.value.filtro.trim().toLowerCase();
  if (texto) {
    filas = filas.filter((fila) =>
      Object.values(fila).some((valor) =>
        String(valor ?? "").toLowerCase().includes(texto),
      ),
    );
  }
  if (estado.value.tipo) {
    filas = filas.filter((fila) => fila.tipo === estado.value.tipo);
  }

  const columna = props.columnas.find((c) => c.clave === estado.value.orden);
  if (columna) {
    const signo = estado.value.direccion === "asc" ? 1 : -1;
    filas = [...filas].sort((a, b) => {
      if (columna.clave === "numero") {
        return (Number(a[columna.clave]) - Number(b[columna.clave])) * signo;
      }
      return (
        String(a[columna.clave] ?? "").localeCompare(
          String(b[columna.clave] ?? ""),
          undefined,
          { sensitivity: "base", numeric: true },
        ) * signo
      );
    });
  }
  return filas;
});

const totalPaginas = computed(() =>
  Math.max(1, Math.ceil(filasFiltradas.value.length / estado.value.tamano)),
);
const paginaActual = computed(() =>
  Math.min(estado.value.pagina, totalPaginas.value - 1),
);
const filasPagina = computed(() => {
  const inicio = paginaActual.value * estado.value.tamano;
  return filasFiltradas.value.slice(inicio, inicio + estado.value.tamano);
});

/** El contenido de una celda: "—" cuando no hay valor. */
function celda(valor) {
  if (valor === null || valor === undefined || valor === "") return "—";
  return String(valor);
}

function cambiarFiltro(valor) {
  estado.value.filtro = valor;
  estado.value.pagina = 0;
}

function cambiarTipo(valor) {
  estado.value.tipo = valor === TODOS ? "" : valor;
  estado.value.pagina = 0;
}

function ordenar(clave, direccion) {
  estado.value.orden = clave;
  estado.value.direccion = direccion;
  estado.value.pagina = 0;
}

function ocultarColumna(clave) {
  estado.value.ocultas.add(clave);
}

function alternarColumna(clave) {
  if (estado.value.ocultas.has(clave)) estado.value.ocultas.delete(clave);
  else estado.value.ocultas.add(clave);
}

function cambiarTamano(valor) {
  estado.value.tamano = Number(valor);
  estado.value.pagina = 0;
}

function irAPagina(pagina) {
  estado.value.pagina = Math.max(0, Math.min(totalPaginas.value - 1, pagina));
}

defineExpose({ estado });
</script>

<template>
  <div>
    <!-- barra de herramientas -->
    <div class="flex flex-wrap items-center py-4">
      <Input
        :model-value="estado.filtro"
        :placeholder="placeholderFiltro"
        class="max-w-sm"
        data-testid="tabladatos-filtro"
        @update:model-value="cambiarFiltro"
      />
      <Select
        v-if="tipos"
        :model-value="estado.tipo || TODOS"
        class="ml-2 shrink-0"
        @update:model-value="cambiarTipo"
      >
        <SelectTrigger class="w-40" data-testid="tabladatos-tipo-trigger">
          <SelectValue />
        </SelectTrigger>
        <SelectContent>
          <SelectItem :value="TODOS" data-testid="tabladatos-tipo-todos">
            Todos los tipos
          </SelectItem>
          <SelectItem
            v-for="tipo in tipos"
            :key="tipo"
            :value="tipo"
            :data-testid="`tabladatos-tipo-${tipo}`"
          >
            {{ tipo }}
          </SelectItem>
        </SelectContent>
      </Select>
      <div class="relative ml-auto">
        <DropdownMenu>
          <DropdownMenuTrigger as-child>
            <Button variant="outline" data-testid="tabladatos-boton-columnas">
              Columnas
              <ChevronDownIcon class="ml-2 size-4" />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent>
            <DropdownMenuLabel>Mostrar columnas</DropdownMenuLabel>
            <DropdownMenuSeparator />
            <DropdownMenuCheckboxItem
              v-for="columna in columnas"
              :key="columna.clave"
              :model-value="!estado.ocultas.has(columna.clave)"
              @update:model-value="alternarColumna(columna.clave)"
            >
              {{ columna.titulo }}
            </DropdownMenuCheckboxItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </div>
    </div>

    <!-- la tabla -->
    <div class="rounded-md border">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead
              v-for="columna in columnasVisibles"
              :key="columna.clave"
              :class="columna.alineacion === 'derecha' ? 'text-right' : ''"
            >
              <DropdownMenu>
                <DropdownMenuTrigger as-child>
                  <Button variant="ghost" size="sm" data-testid="tabladatos-cabecera">
                    <span>{{ columna.titulo }}</span>
                    <ArrowUpIcon
                      v-if="
                        estado.orden === columna.clave &&
                        estado.direccion === 'asc'
                      "
                      class="ml-2 size-4"
                    />
                    <ArrowDownIcon
                      v-else-if="estado.orden === columna.clave"
                      class="ml-2 size-4"
                    />
                    <ChevronsUpDownIcon v-else class="ml-2 size-4" />
                  </Button>
                </DropdownMenuTrigger>
                <DropdownMenuContent align="start">
                  <DropdownMenuItem @select="ordenar(columna.clave, 'asc')">
                    <ArrowUpIcon class="mr-2 size-4 text-muted-foreground" />
                    Asc
                  </DropdownMenuItem>
                  <DropdownMenuItem @select="ordenar(columna.clave, 'desc')">
                    <ArrowDownIcon class="mr-2 size-4 text-muted-foreground" />
                    Desc
                  </DropdownMenuItem>
                  <DropdownMenuSeparator />
                  <DropdownMenuItem @select="ocultarColumna(columna.clave)">
                    <EyeOffIcon class="mr-2 size-4 text-muted-foreground" />
                    Ocultar
                  </DropdownMenuItem>
                </DropdownMenuContent>
              </DropdownMenu>
            </TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          <TableEmpty v-if="!filasPagina.length" :colspan="columnasVisibles.length">
            Sin resultados.
          </TableEmpty>
          <TableRow v-for="fila in filasPagina" :key="fila">
            <TableCell
              v-for="columna in columnasVisibles"
              :key="columna.clave"
              :class="[
                columna.alineacion === 'derecha' ? 'text-right' : '',
                columna.mono ? 'font-mono' : '',
              ]"
            >
              {{ celda(fila[columna.clave]) }}
            </TableCell>
          </TableRow>
        </TableBody>
      </Table>
    </div>

    <!-- pie: paginacion -->
    <div class="flex items-center justify-end space-x-2 py-4">
      <div class="flex-1 text-sm text-muted-foreground">
        {{ filasFiltradas.length }} de {{ filas.length }}
        fila{{ filas.length === 1 ? "" : "s" }}
      </div>
      <div class="flex items-center space-x-2">
        <p class="text-sm font-medium">Filas por página</p>
        <Select
          :model-value="String(estado.tamano)"
          @update:model-value="cambiarTamano"
        >
          <SelectTrigger class="w-20" data-testid="tabladatos-tamano-trigger">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem
              v-for="tamano in TAMANOS"
              :key="tamano"
              :value="String(tamano)"
              :data-testid="`tabladatos-tamano-${tamano}`"
            >
              {{ tamano }}
            </SelectItem>
          </SelectContent>
        </Select>
      </div>
      <div class="flex w-24 items-center justify-center text-sm font-medium">
        Página {{ paginaActual + 1 }} de {{ totalPaginas }}
      </div>
      <div class="flex items-center space-x-2">
        <Button
          variant="outline"
          size="icon"
          class="hidden lg:flex"
          title="Primera página"
          data-testid="tabladatos-pagina-primera"
          :disabled="paginaActual === 0"
          @click="irAPagina(0)"
        >
          <ChevronsLeftIcon />
        </Button>
        <Button
          variant="outline"
          size="icon"
          title="Página anterior"
          data-testid="tabladatos-pagina-anterior"
          :disabled="paginaActual === 0"
          @click="irAPagina(paginaActual - 1)"
        >
          <ChevronLeftIcon />
        </Button>
        <Button
          variant="outline"
          size="icon"
          title="Página siguiente"
          data-testid="tabladatos-pagina-siguiente"
          :disabled="paginaActual >= totalPaginas - 1"
          @click="irAPagina(paginaActual + 1)"
        >
          <ChevronRightIcon />
        </Button>
        <Button
          variant="outline"
          size="icon"
          class="hidden lg:flex"
          title="Última página"
          data-testid="tabladatos-pagina-ultima"
          :disabled="paginaActual >= totalPaginas - 1"
          @click="irAPagina(totalPaginas - 1)"
        >
          <ChevronsRightIcon />
        </Button>
      </div>
    </div>
  </div>
</template>