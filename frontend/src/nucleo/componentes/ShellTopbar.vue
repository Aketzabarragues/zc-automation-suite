<script setup>
/**
 * Barra superior del shell.
 *
 * Trigger del sidebar, migas del area y de la vista, la insignia de demo y
 * la pastilla del PLC seleccionado. La barra mide h-14, la misma altura que
 * la cabecera del sidebar: las dos lineas del borde inferior quedan a la
 * misma altura. No hay boton de conectar aqui: la conexion se hace en la
 * vista PLC.
 */
import { computed } from "vue";
import { CpuIcon } from "lucide-vue-next";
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

/** El area activa, para las migas. */
const areaMigas = computed(() => (areas.area ? areas.area.nombre : "—"));

/** La vista activa, para las migas. */
const vistaMigas = computed(() => areas.etiquetaVista);
</script>

<template>
  <header
    class="flex h-14 shrink-0 items-center justify-between gap-3 border-b border-border bg-card px-5"
  >
    <div class="flex min-w-0 items-center gap-2">
      <SidebarTrigger />

      <Breadcrumb>
        <BreadcrumbList>
          <BreadcrumbItem>
            <span class="text-xs text-muted-foreground">
              {{ areaMigas }}
            </span>
          </BreadcrumbItem>
          <BreadcrumbSeparator />
          <BreadcrumbItem>
            <BreadcrumbPage class="text-xs font-medium text-foreground">
              {{ vistaMigas }}
            </BreadcrumbPage>
          </BreadcrumbItem>
        </BreadcrumbList>
      </Breadcrumb>
    </div>

    <div class="flex min-w-0 items-center justify-end gap-3 text-xs">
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
        class="inline-flex items-center gap-1.5 rounded-full border border-border bg-muted px-2.5 py-1 text-xs font-medium text-muted-foreground"
        data-testid="topbar-plc"
      >
        <CpuIcon class="size-3.5 shrink-0" />
        <span>PLC:</span>
        <span class="font-mono text-foreground">{{ plc.seleccionado || "—" }}</span>
      </span>
    </div>
  </header>
</template>
