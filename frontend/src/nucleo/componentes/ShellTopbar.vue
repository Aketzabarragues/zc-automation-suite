<script setup>
/**
 * Barra superior del shell.
 *
 * Trigger del sidebar, migas del area y de la vista, la insignia de demo y
 * la pastilla del PLC seleccionado. No hay boton de conectar aqui: la
 * conexion se hace en la vista PLC.
 */
import { computed } from "vue";
import {
  Breadcrumb,
  BreadcrumbItem,
  BreadcrumbList,
  BreadcrumbPage,
  BreadcrumbSeparator,
} from "@/components/ui/breadcrumb";
import { Badge } from "@/components/ui/badge";
import { Separator } from "@/components/ui/separator";
import { SidebarTrigger } from "@/components/ui/sidebar";
import { useAreasStore } from "../stores/areas.js";
import { usePlcStore } from "../stores/plc.js";
import { useTiaStore } from "../stores/tia.js";

const areas = useAreasStore();
const plc = usePlcStore();
const tia = useTiaStore();

/** El area activa, en mayusculas, para las migas. */
const areaMigas = computed(() => (areas.area ? areas.area.nombre.toUpperCase() : "—"));

/** La vista activa, en mayusculas, para las migas. */
const vistaMigas = computed(() => areas.etiquetaVista.toUpperCase());
</script>

<template>
  <header
    class="flex min-h-14 shrink-0 flex-wrap items-center justify-between gap-3 border-b border-border bg-background px-6 py-2"
  >
    <div class="flex min-w-0 items-center gap-2">
      <SidebarTrigger />

      <Breadcrumb>
        <BreadcrumbList>
          <BreadcrumbItem>
            <span class="text-xs font-medium uppercase tracking-widest text-muted-foreground">
              {{ areaMigas }}
            </span>
          </BreadcrumbItem>
          <BreadcrumbSeparator />
          <BreadcrumbItem>
            <BreadcrumbPage class="text-xs font-semibold uppercase tracking-widest">
              {{ vistaMigas }}
            </BreadcrumbPage>
          </BreadcrumbItem>
        </BreadcrumbList>
      </Breadcrumb>
    </div>

    <div class="flex min-w-0 flex-wrap items-center justify-end gap-3 text-xs">
      <Badge
        v-if="tia.demo"
        variant="outline"
        class="uppercase tracking-wider"
        data-testid="topbar-demo"
      >
        Demo
      </Badge>

      <Separator orientation="vertical" class="h-4" />

      <span
        class="inline-flex items-center gap-1.5 rounded-md border border-border bg-muted px-3 py-1.5"
        data-testid="topbar-plc"
      >
        <span class="text-muted-foreground">PLC:</span>
        <span class="font-mono font-medium text-foreground">{{ plc.seleccionado || "—" }}</span>
      </span>
    </div>
  </header>
</template>
