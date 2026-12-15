<script setup>
/**
 * Pantalla de inicio: selector de area.
 *
 * Fondo de la app, logo en una tarjeta y una tarjeta por area. Clic en un
 * area: entra en su vista de inicio.
 */
import { Button } from "@/components/ui/button";
import {
  Card,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  Empty,
  EmptyDescription,
  EmptyHeader,
  EmptyTitle,
} from "@/components/ui/empty";
import { Separator } from "@/components/ui/separator";
import { useAreasStore } from "../stores/areas.js";

const areas = useAreasStore();
</script>

<template>
  <section
    class="flex w-full flex-1 flex-col items-center justify-center overflow-y-auto bg-background p-6 md:p-12"
    data-testid="bienvenida"
  >
    <div class="mx-auto flex w-full max-w-6xl flex-col items-center">
      <div class="mb-6 text-center">
        <Card class="mb-10 inline-block p-7 shadow-sm md:p-9">
          <img
            src="/logo-zeus-control.png"
            alt="Zeus Control"
            class="h-28 object-contain md:h-36"
          />
        </Card>

        <h1 class="mb-4 text-4xl font-semibold tracking-tight text-foreground md:text-5xl">
          ZC Automation Suite
        </h1>
        <p class="mx-auto mb-2 max-w-2xl text-lg text-muted-foreground">
          Plataforma de Ingeniería, Sincronización y Generación de Código TIA Portal.
        </p>

        <div class="mt-8 flex items-center justify-center gap-4">
          <!-- El primitivo Separator trae w-full para la orientacion
               horizontal y twMerge no deduplica la variante contra w-8:
               el ancho lo pone el envoltorio. -->
          <div class="w-8 shrink-0">
            <Separator />
          </div>
          <p class="text-sm font-medium uppercase tracking-widest text-muted-foreground">
            Selecciona un área para comenzar
          </p>
          <div class="w-8 shrink-0">
            <Separator />
          </div>
        </div>
      </div>

      <div
        class="mt-10 grid w-full grid-cols-1 gap-5 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4"
        data-testid="bienvenida-areas"
      >
        <Button
          v-for="area in areas.areas"
          :key="area.id"
          type="button"
          variant="outline"
          :aria-label="'Acceder a ' + area.nombre"
          :data-area-key="area.id"
          class="h-auto w-full justify-start whitespace-normal p-0 text-left"
          @click="areas.entrar(area.id)"
        >
          <Card class="w-full border-0 shadow-none ring-0">
            <!-- El icono va fuera del CardHeader: el header lleva solo el
                 titulo y la descripcion. -->
            <div class="px-4 text-3xl">{{ area.icono }}</div>
            <CardHeader>
              <CardTitle>{{ area.nombre }}</CardTitle>
              <CardDescription>{{ area.descripcion }}</CardDescription>
            </CardHeader>
          </Card>
        </Button>

        <Empty
          v-if="areas.areas.length === 0"
          class="col-span-full mt-4 border p-8"
        >
          <EmptyHeader>
            <EmptyTitle>No hay áreas configuradas</EmptyTitle>
            <EmptyDescription>
              Verifica el catálogo del backend para habilitar los módulos.
            </EmptyDescription>
          </EmptyHeader>
        </Empty>
      </div>

      <footer class="mt-16 text-center text-xs tracking-widest text-muted-foreground">
        v1.0.0 • Zeus Control
      </footer>
    </div>
  </section>
</template>
