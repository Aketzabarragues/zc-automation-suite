<script setup>
/**
 * Datatable generico (guia de shadcn-vue): filtro, orden por cabecera,
 * visibilidad de columnas y paginacion. El estado es interno y se expone
 * con defineExpose: una instancia por pestana, cada una conserva el suyo.
 */
import { computed, ref } from "vue";
import { cn } from "cn";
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
  MoreHorizontalIcon,
} from "@lucide/vue";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuCheckboxItem,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Input } from "@/components/ui/input";
import {
  Pagination,
  PaginationContent,
  PaginationEllipsis,
  PaginationFirst,
  PaginationItem,
  PaginationLast,
  PaginationNext,
  PaginationPrevious,
} from "@/components/ui/pagination";
import {
  Select,
  SelectContent,
  SelectGroup,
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
  /** { clave, titulo, alineacion? ("derecha"), mono?, valor?, clase? } */
  columnas: { type: Array, required: true },
  filas: { type: Array, required: true },
  /** Valores posibles del filtro por tipo; sin el, no se pinta el Select. */
  tipos: { type: Array, required: false, default: null },
  placeholderFiltro: { type: String, required: true },
  /** Prefijo de los testids de la barra de herramientas. */
  testidPrefijo: { type: String, required: false, default: "tabladatos" },
  /** Si llega, el contenedor que genera Table lleva ese data-testid. */
  testidTabla: { type: String, required: false, default: null },
  /** Filtro por estado { clave, opciones: [{ valor, label }] };
   * sin el, no se pinta el Select. "" en una opcion es Todos. */
  estados: { type: Object, required: false, default: null },
  /** Si llega, el filtro de texto solo busca en esos campos de la fila. */
  camposFiltro: { type: Array, required: false, default: null },
  /** :key real de cada fila; sin el, se usa la propia fila (objeto). */
  claveFila: { type: Function, required: false, default: null },
  /** data-testid de cada fila; sin el, las filas no llevan testid. */
  testidFila: { type: Function, required: false, default: null },
  /** Mensaje del vacio: cadena, o funcion del estado interno. */
  mensajeVacio: {
    type: [String, Function],
    required: false,
    default: "Sin resultados.",
  },
});

/** Valor interno de "todos los tipos": el Select de reka no admite "". */
const TODOS = "todos";
const TAMANOS = [50, 100];
/** Tamano de pagina especial: 0 muestra todas las filas y no pagina. */
const TAMANO_TODAS = 0;

const estado = ref({
  filtro: "",
  tipo: "",
  estadoFiltro: "",
  orden: props.columnas[0]?.clave ?? "",
  direccion: "asc",
  pagina: 0,
  tamano: 50,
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
    filas = filas.filter((fila) => {
      const campos = props.camposFiltro
        ? props.camposFiltro.map((campo) => fila[campo])
        : Object.values(fila);
      return campos.some((valor) =>
        String(valor ?? "").toLowerCase().includes(texto),
      );
    });
  }
  if (estado.value.tipo) {
    filas = filas.filter((fila) => fila.tipo === estado.value.tipo);
  }
  if (props.estados && estado.value.estadoFiltro) {
    filas = filas.filter(
      (fila) => fila[props.estados.clave] === estado.value.estadoFiltro,
    );
  }

  const columna = props.columnas.find((c) => c.clave === estado.value.orden);
  if (columna) {
    const signo = estado.value.direccion === "asc" ? 1 : -1;
    filas = [...filas].sort((a, b) => {
      if (columna.clave === "numero") {
        return (
          (Number(valorDe(a, columna)) - Number(valorDe(b, columna))) * signo
        );
      }
      return (
        String(valorDe(a, columna) ?? "").localeCompare(
          String(valorDe(b, columna) ?? ""),
          undefined,
          { sensitivity: "base", numeric: true },
        ) * signo
      );
    });
  }
  return filas;
});

const totalPaginas = computed(() =>
  estado.value.tamano === TAMANO_TODAS
    ? 1
    : Math.max(1, Math.ceil(filasFiltradas.value.length / estado.value.tamano)),
);
const paginaActual = computed(() =>
  Math.min(estado.value.pagina, totalPaginas.value - 1),
);
const filasPagina = computed(() => {
  if (estado.value.tamano === TAMANO_TODAS) return filasFiltradas.value;
  const inicio = paginaActual.value * estado.value.tamano;
  return filasFiltradas.value.slice(inicio, inicio + estado.value.tamano);
});

/** El contenido de una celda: "—" cuando no hay valor. */
function celda(valor) {
  if (valor === null || valor === undefined || valor === "") return "—";
  return String(valor);
}

/** Valor crudo de una celda: la funcion `valor` de la columna, o `fila[clave]`. */
function valorDe(fila, columna) {
  return columna.valor ? columna.valor(fila) : fila[columna.clave];
}

/** :key de la fila: la real que da la prop, o la propia fila (comportamiento actual). */
function claveDe(fila, indice) {
  return props.claveFila ? props.claveFila(fila, indice) : fila;
}

/** Texto del TableEmpty: cadena tal cual, o funcion del estado interno. */
const textoVacio = computed(() =>
  typeof props.mensajeVacio === "function"
    ? props.mensajeVacio(estado.value)
    : props.mensajeVacio,
);

function cambiarFiltro(valor) {
  estado.value.filtro = valor;
  estado.value.pagina = 0;
}

function cambiarTipo(valor) {
  estado.value.tipo = valor === TODOS ? "" : valor;
  estado.value.pagina = 0;
}

/** Cambia el filtro por estado: el "todos" del Select vuelve a "" interno. */
function cambiarEstado(valor) {
  estado.value.estadoFiltro = valor === TODOS ? "" : valor;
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

/** Salto de pagina del paginador: recibe la pagina 1-based, como el primitivo. */
function cambiarPagina(pagina) {
  estado.value.pagina = pagina - 1;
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
        :data-testid="`${testidPrefijo}-filtro`"
        @update:model-value="cambiarFiltro"
      />
      <Select
        v-if="estados"
        :model-value="estado.estadoFiltro || TODOS"
        class="ml-2 shrink-0"
        @update:model-value="cambiarEstado"
      >
        <SelectTrigger class="w-40" :data-testid="`${testidPrefijo}-estados`">
          <SelectValue />
        </SelectTrigger>
        <SelectContent>
          <SelectGroup>
            <SelectItem
              v-for="opcion in estados.opciones"
              :key="opcion.valor || TODOS"
              :value="opcion.valor || TODOS"
              :data-testid="`${testidPrefijo}-estado-${opcion.valor || 'todos'}`"
            >
              {{ opcion.label }}
            </SelectItem>
          </SelectGroup>
        </SelectContent>
      </Select>
      <Select
        v-if="tipos"
        :model-value="estado.tipo || TODOS"
        class="ml-2 shrink-0"
        @update:model-value="cambiarTipo"
      >
        <SelectTrigger
          class="w-40"
          :data-testid="`${testidPrefijo}-tipo-trigger`"
        >
          <SelectValue />
        </SelectTrigger>
        <SelectContent>
          <SelectGroup>
            <SelectItem
              :value="TODOS"
              :data-testid="`${testidPrefijo}-tipo-todos`"
            >
              Todos los tipos
            </SelectItem>
            <SelectItem
              v-for="tipo in tipos"
              :key="tipo"
              :value="tipo"
              :data-testid="`${testidPrefijo}-tipo-${tipo}`"
            >
              {{ tipo }}
            </SelectItem>
          </SelectGroup>
        </SelectContent>
      </Select>
      <div class="relative ml-auto">
        <DropdownMenu>
          <DropdownMenuTrigger as-child>
            <Button
              variant="outline"
              :data-testid="`${testidPrefijo}-boton-columnas`"
            >
              Columnas
              <ChevronDownIcon data-icon="inline-end" />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent>
            <DropdownMenuLabel>Mostrar columnas</DropdownMenuLabel>
            <DropdownMenuSeparator />
            <DropdownMenuGroup>
              <DropdownMenuCheckboxItem
                v-for="columna in columnas"
                :key="columna.clave"
                :model-value="!estado.ocultas.has(columna.clave)"
                @update:model-value="alternarColumna(columna.clave)"
              >
                {{ columna.titulo }}
              </DropdownMenuCheckboxItem>
            </DropdownMenuGroup>
          </DropdownMenuContent>
        </DropdownMenu>
      </div>
    </div>

    <!-- la tabla: el scroll horizontal vive aqui, no en el primitivo
         (con el scroll en el primitivo se rompe el thead sticky) -->
    <div class="overflow-x-auto rounded-md border">
      <Table :data-testid="testidTabla">
        <TableHeader>
          <TableRow>
            <TableHead
              v-for="columna in columnasVisibles"
              :key="columna.clave"
              :class="cn({ 'text-right': columna.alineacion === 'derecha' })"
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
                      data-icon="inline-end"
                    />
                    <ArrowDownIcon
                      v-else-if="estado.orden === columna.clave"
                      data-icon="inline-end"
                    />
                    <ChevronsUpDownIcon v-else data-icon="inline-end" />
                  </Button>
                </DropdownMenuTrigger>
                <DropdownMenuContent align="start">
                  <DropdownMenuGroup>
                    <DropdownMenuItem @select="ordenar(columna.clave, 'asc')">
                      <ArrowUpIcon class="text-muted-foreground" />
                      Asc
                    </DropdownMenuItem>
                    <DropdownMenuItem @select="ordenar(columna.clave, 'desc')">
                      <ArrowDownIcon class="text-muted-foreground" />
                      Desc
                    </DropdownMenuItem>
                  </DropdownMenuGroup>
                  <DropdownMenuSeparator />
                  <DropdownMenuGroup>
                    <DropdownMenuItem @select="ocultarColumna(columna.clave)">
                      <EyeOffIcon class="text-muted-foreground" />
                      Ocultar
                    </DropdownMenuItem>
                  </DropdownMenuGroup>
                </DropdownMenuContent>
              </DropdownMenu>
            </TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          <TableEmpty v-if="!filasPagina.length" :colspan="columnasVisibles.length">
            {{ textoVacio }}
          </TableEmpty>
          <TableRow
            v-for="(fila, indice) in filasPagina"
            :key="claveDe(fila, indice)"
            :data-testid="testidFila && testidFila(fila)"
          >
            <TableCell
              v-for="columna in columnasVisibles"
              :key="columna.clave"
              :class="[
                columna.alineacion === 'derecha' ? 'text-right' : '',
                columna.mono ? 'font-mono' : '',
                columna.clase ? columna.clase(fila) : '',
              ]"
            >
              {{ celda(valorDe(fila, columna)) }}
            </TableCell>
          </TableRow>
        </TableBody>
      </Table>
    </div>

    <!-- pie: paginacion -->
    <div class="flex items-center justify-end gap-2 py-4">
      <div class="flex-1 text-sm text-muted-foreground">
        {{ filasFiltradas.length }} de {{ filas.length }}
        fila{{ filas.length === 1 ? "" : "s" }}
      </div>
      <div class="flex items-center gap-2">
        <p class="text-sm font-medium">Filas por página</p>
        <Select
          :model-value="String(estado.tamano)"
          @update:model-value="cambiarTamano"
        >
          <SelectTrigger class="w-20" data-testid="tabladatos-tamano-trigger">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectGroup>
              <SelectItem
                v-for="tamano in TAMANOS"
                :key="tamano"
                :value="String(tamano)"
                :data-testid="`tabladatos-tamano-${tamano}`"
              >
                {{ tamano }}
              </SelectItem>
              <SelectItem
                :value="String(TAMANO_TODAS)"
                data-testid="tabladatos-tamano-todas"
              >
                Todas
              </SelectItem>
            </SelectGroup>
          </SelectContent>
        </Select>
      </div>
      <div
        v-if="estado.tamano !== TAMANO_TODAS"
        class="flex w-24 items-center justify-center text-sm font-medium"
      >
        Página {{ paginaActual + 1 }} de {{ totalPaginas }}
      </div>
      <Pagination
        v-if="estado.tamano !== TAMANO_TODAS"
        :page="paginaActual + 1"
        :items-per-page="estado.tamano"
        :total="filasFiltradas.length"
        class="w-auto"
        aria-label="Paginación"
        @update:page="cambiarPagina"
      >
        <PaginationContent v-slot="{ items }">
          <PaginationFirst
            size="icon"
            class="hidden lg:flex"
            title="Primera página"
            aria-label="Primera página"
            data-testid="tabladatos-pagina-primera"
          >
            <ChevronsLeftIcon />
          </PaginationFirst>
          <PaginationPrevious
            size="icon"
            title="Página anterior"
            aria-label="Página anterior"
            data-testid="tabladatos-pagina-anterior"
          >
            <ChevronLeftIcon />
          </PaginationPrevious>
          <template v-for="(item, indice) in items" :key="`${item.type}-${indice}`">
            <PaginationItem
              v-if="item.type === 'page'"
              :value="item.value"
              :is-active="item.value === paginaActual + 1"
            >
              {{ item.value }}
            </PaginationItem>
            <PaginationEllipsis v-else>
              <MoreHorizontalIcon />
              <span class="sr-only">Más páginas</span>
            </PaginationEllipsis>
          </template>
          <PaginationNext
            size="icon"
            title="Página siguiente"
            aria-label="Página siguiente"
            data-testid="tabladatos-pagina-siguiente"
          >
            <ChevronRightIcon />
          </PaginationNext>
          <PaginationLast
            size="icon"
            class="hidden lg:flex"
            title="Última página"
            aria-label="Última página"
            data-testid="tabladatos-pagina-ultima"
          >
            <ChevronsRightIcon />
          </PaginationLast>
        </PaginationContent>
      </Pagination>
    </div>
  </div>
</template>