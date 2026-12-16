<script setup>
/**
 * Inicio del area: que quiere hacer el operario.
 *
 * Las tarjetas abren las vistas del area.
 */
import { computed } from "vue";
import {
  ArrowRightIcon,
  FileSpreadsheetIcon,
  LayersIcon,
  WorkflowIcon,
  ZapIcon,
} from "@lucide/vue";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardAction,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { useAreasStore } from "../../../nucleo/stores/areas.js";

const areas = useAreasStore();

/** Las tarjetas de accion del area. */
const ACCIONES = [
  {
    clave: "def",
    icono: FileSpreadsheetIcon,
    titulo: "Definición programación",
    descripcion: "Carga el maestro Excel y consulta la AppState del PLC.",
  },
  {
    clave: "disp",
    icono: ZapIcon,
    titulo: "Dispositivos",
    descripcion: "Previsualiza y aplica cambios en TIA Portal.",
  },
  {
    clave: "ent",
    icono: LayersIcon,
    titulo: "Entidades",
    descripcion: "Previsualiza y aplica cambios de entidades en TIA Portal.",
  },
  {
    clave: "proc",
    icono: WorkflowIcon,
    titulo: "Procesos",
    descripcion: "Genera procesos en TIA Portal (crear / actualizar comentarios).",
  },
];

/** El area activa, con su nombre. */
const area = computed(() => areas.area);
</script>

<template>
  <div class="mx-auto flex w-full max-w-6xl flex-col gap-5" data-testid="area-inicio">
    <div>
      <h1 class="text-lg font-semibold">{{ area ? area.nombre : "Área" }}</h1>
      <p class="mt-0.5 text-xs text-muted-foreground">¿Qué quieres hacer?</p>
    </div>

    <Card v-for="accion in ACCIONES" :key="accion.clave">
      <CardHeader>
        <CardTitle class="flex items-center gap-2">
          <component :is="accion.icono" class="size-4" />
          {{ accion.titulo }}
        </CardTitle>
        <CardDescription>{{ accion.descripcion }}</CardDescription>
        <CardAction class="flex flex-wrap items-center gap-2">
          <Button
            type="button"
            variant="outline"
            size="sm"
            :data-testid="'area-accion-' + accion.clave"
            @click="areas.irA(accion.clave)"
          >
            <ArrowRightIcon data-icon="inline-start" />
            Abrir
          </Button>
        </CardAction>
      </CardHeader>
    </Card>
  </div>
</template>