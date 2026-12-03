<script setup>
/**
 * Inicio del area: que quiere hacer el operario.
 *
 * Las tarjetas abren las vistas del area. Las que aun no estan
 * implementadas avisan en la propia vista, con su aviso en rojo.
 */
import { computed } from "vue";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useAreasStore } from "../../../nucleo/stores/areas.js";

const areas = useAreasStore();

/** Las tarjetas de accion del area. */
const ACCIONES = [
  {
    clave: "def",
    icono: "📊",
    titulo: "Definición programación",
    descripcion: "Carga el maestro Excel y consulta la AppState del PLC.",
  },
  {
    clave: "disp",
    icono: "⚡",
    titulo: "Dispositivos",
    descripcion: "Previsualiza y aplica cambios en TIA Portal.",
  },
  {
    clave: "ent",
    icono: "🗂️",
    titulo: "Entidades",
    descripcion: "Previsualiza y aplica cambios de entidades en TIA Portal.",
  },
  {
    clave: "proc",
    icono: "⚙️",
    titulo: "Procesos",
    descripcion: "Genera procesos en TIA Portal (crear / actualizar comentarios).",
  },
];

/** El area activa, con su nombre y su icono. */
const area = computed(() => areas.area);
</script>

<template>
  <section
    class="flex-1 flex flex-col items-center justify-center p-8 bg-background"
    data-testid="area-inicio"
  >
    <div
      v-if="area"
      class="w-10 h-10 rounded-xl bg-background flex items-center justify-center text-2xl mb-4"
      aria-hidden="true"
    >
      {{ area.icono }}
    </div>

    <h2 class="text-2xl font-bold text-foreground">{{ area ? area.nombre : "Área" }}</h2>
    <p class="text-muted-foreground mt-1 mb-8">¿Qué quieres hacer?</p>

    <div class="w-full max-w-2xl space-y-3">
      <Card
        v-for="accion in ACCIONES"
        :key="accion.clave"
        class="flex-row items-center gap-4 p-4 shadow-sm"
      >
        <div
          class="w-10 h-10 rounded-lg bg-muted flex items-center justify-center text-xl shrink-0"
          aria-hidden="true"
        >
          {{ accion.icono }}
        </div>
        <div class="min-w-0 flex-1">
          <h3 class="text-sm font-bold text-foreground">{{ accion.titulo }}</h3>
          <p class="text-xs text-muted-foreground">{{ accion.descripcion }}</p>
        </div>
        <Button
          type="button"
          variant="outline"
          size="sm"
          class="shrink-0"
          :data-testid="'area-accion-' + accion.clave"
          @click="areas.irA(accion.clave)"
        >
          Abrir →
        </Button>
      </Card>
    </div>
  </section>
</template>
