<script setup>
/**
 * Barra superior del shell.
 *
 * Trigger del sidebar, migas del area y de la vista, la insignia de demo, la
 * pastilla del PLC seleccionado y el boton de registros de actividad. No hay
 * boton de conectar aqui: la conexion se hace en la vista PLC.
 */
import { computed } from "vue";
import { CpuIcon, ScrollTextIcon } from "lucide-vue-next";
import {
  Breadcrumb,
  BreadcrumbItem,
  BreadcrumbList,
  BreadcrumbPage,
  BreadcrumbSeparator,
} from "@/components/ui/breadcrumb";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Separator } from "@/components/ui/separator";
import { SidebarTrigger } from "@/components/ui/sidebar";
import { useAreasStore } from "../stores/areas.js";
import { useLogsStore } from "../stores/logs.js";
import { usePlcStore } from "../stores/plc.js";
import { useTiaStore } from "../stores/tia.js";

const areas = useAreasStore();
const logs = useLogsStore();
const plc = usePlcStore();
const tia = useTiaStore();

/** El area activa, para las migas. */
const areaMigas = computed(() => (areas.area ? areas.area.nombre : "—"));

/** La vista activa, para las migas. */
const vistaMigas = computed(() => areas.etiquetaVista);

/** La etiqueta del boton de registros, con el numero de avisos sin leer. */
const etiquetaLogs = computed(() =>
  logs.avisosSinLeer > 0
    ? `Registros de actividad (${logs.avisosSinLeer} sin leer)`
    : "Registros de actividad",
);
</script>

<template>
  <header class="flex h-14 shrink-0 items-center justify-between gap-3 bg-background px-4">
    <div class="flex min-w-0 items-center gap-2">
      <SidebarTrigger />

      <Breadcrumb>
        <BreadcrumbList>
          <BreadcrumbItem>
            <span class="text-sm text-muted-foreground">
              {{ areaMigas }}
            </span>
          </BreadcrumbItem>
          <BreadcrumbSeparator />
          <BreadcrumbItem>
            <BreadcrumbPage class="text-sm font-medium text-foreground">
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

      <Badge
        variant="outline"
        class="bg-muted text-muted-foreground"
        data-testid="topbar-plc"
      >
        <CpuIcon data-icon="inline-start" />
        <span>PLC:</span>
        <span class="font-mono text-foreground">{{ plc.seleccionado || "—" }}</span>
      </Badge>

      <Separator orientation="vertical" class="h-4" />

      <!-- El punto rojo avisa de avisos y errores nuevos desde la ultima
           visita a la vista de registros. -->
      <Button
        type="button"
        variant="ghost"
        size="icon"
        class="relative"
        :aria-label="etiquetaLogs"
        data-testid="topbar-logs"
        @click="areas.irALogs()"
      >
        <ScrollTextIcon />
        <span
          v-if="logs.avisosSinLeer > 0"
          class="absolute -top-0.5 -right-0.5 size-2 rounded-full bg-destructive"
          aria-hidden="true"
          data-testid="topbar-logs-pendientes"
        />
      </Button>
    </div>
  </header>

  <!-- La linea inferior de la barra la pone el Separador: el header no
       lleva borde propio. -->
  <Separator />
</template>
