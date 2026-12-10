<script setup>
/**
 * Barra lateral del shell.
 *
 * Sidebar de shadcn-vue puro, colapsable a icono: cabecera del area, vistas
 * del shell (PLC y editor de bloques), menu del area, faceplate de progreso
 * y boton de volver al inicio. El faceplate va como hermano del footer,
 * pegado al borde inferior: su linea de arriba cierra el faceplate y la del
 * footer, debajo, el boton de volver. Al colapsar a icono el faceplate se
 * oculta (no cabe en la rail de 3rem).
 */
import { computed } from "vue";
import { CpuIcon, FolderIcon, WrenchIcon, ArrowLeftIcon } from "lucide-vue-next";
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarGroup,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarRail,
  SidebarSeparator,
} from "@/components/ui/sidebar";
import { Button } from "@/components/ui/button";
import FaceplateProgreso from "./FaceplateProgreso.vue";
import { useAreasStore, VISTAS_SHELL } from "../stores/areas.js";

const areas = useAreasStore();

/** Icono lucide de cada vista del shell, por clave. */
const ICONOS_SHELL = {
  plc: CpuIcon,
  "block-editor": WrenchIcon,
};

/** El nombre del area, como en la cabecera. */
const nombreArea = computed(() => (areas.area ? areas.area.nombre : "—"));
</script>

<template>
  <Sidebar collapsible="icon" class="text-sidebar-foreground" data-testid="sidebar">
    <SidebarHeader class="border-b border-sidebar-border">
      <div class="flex flex-col gap-1 px-2 py-2">
        <p class="text-xs font-medium uppercase tracking-widest text-sidebar-foreground/70">Área</p>
        <div class="flex items-center gap-2">
          <FolderIcon class="size-4 shrink-0 text-sidebar-foreground" />
          <p class="truncate text-lg font-semibold text-sidebar-foreground group-data-[collapsible=icon]:hidden">
            {{ nombreArea }}
          </p>
        </div>
      </div>
    </SidebarHeader>

    <SidebarSeparator />

    <SidebarContent>
      <!-- Colision de testid documentada: `sidebar-plc` esta en el grupo Y en
           el boton de la vista plc (sidebar-<clave>). sidebar.spec.js busca
           [data-testid="sidebar-plc"] y espera un contenedor con "PLC" y
           "Editor de bloques": find() devuelve el primero en orden de
           documento, que es el grupo. Ver docs/CAMBIOS_VISUALES.md. -->
      <SidebarGroup data-testid="sidebar-plc">
        <SidebarGroupLabel>PLC</SidebarGroupLabel>
        <SidebarMenu>
          <SidebarMenuItem v-for="vista in VISTAS_SHELL" :key="vista.clave">
            <SidebarMenuButton
              :is-active="areas.vista === vista.clave"
              :data-active="areas.vista === vista.clave"
              :data-testid="'sidebar-' + vista.clave"
              :tooltip="vista.etiqueta"
              class="w-full"
              @click="areas.irA(vista.clave)"
            >
              <component :is="ICONOS_SHELL[vista.clave]" />
              <span>{{ vista.etiqueta }}</span>
            </SidebarMenuButton>
          </SidebarMenuItem>
        </SidebarMenu>
      </SidebarGroup>

      <!-- data-testid="sidebar-menu" en un div sin estilos que envuelve el
           label Y la lista: sidebar.spec.js lee .text() del contenedor y
           exige "Navegación", que vive en el SidebarGroupLabel (hermano del
           SidebarMenu, no hijo). -->
      <div data-testid="sidebar-menu">
        <SidebarGroup>
          <SidebarGroupLabel>Navegación</SidebarGroupLabel>
          <SidebarMenu>
            <SidebarMenuItem v-for="item in areas.menu" :key="item.clave">
              <SidebarMenuButton
                :is-active="areas.vista === item.clave"
                :data-active="areas.vista === item.clave"
                :data-area-key="item.clave"
                :tooltip="item.etiqueta"
                class="w-full"
                @click="areas.irA(item.clave)"
              >
                <span aria-hidden="true" class="text-base">{{ item.icono }}</span>
                <span>{{ item.etiqueta }}</span>
              </SidebarMenuButton>
            </SidebarMenuItem>
          </SidebarMenu>
        </SidebarGroup>
      </div>
    </SidebarContent>

    <!-- El faceplate va fuera del footer: asi su border-t queda arriba del
         contenido y el border-t del footer, pegado debajo, delimita el boton
         de volver. -->
    <FaceplateProgreso />

    <SidebarFooter class="border-t border-sidebar-border">
      <Button
        variant="outline"
        class="w-full justify-start group-data-[collapsible=icon]:justify-center group-data-[collapsible=icon]:p-0"
        data-testid="sidebar-volver"
        @click="areas.volver()"
      >
        <ArrowLeftIcon />
        <span class="group-data-[collapsible=icon]:hidden">Volver al inicio</span>
      </Button>
    </SidebarFooter>

    <SidebarRail />
  </Sidebar>
</template>
