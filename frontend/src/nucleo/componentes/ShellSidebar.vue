<script setup>
/**
 * Barra lateral del shell.
 *
 * Sidebar de shadcn-vue puro, colapsable a icono: cabecera de marca
 * (misma altura que el topbar, h-14), vistas del shell (PLC y editor de
 * bloques), menu del area, faceplate de progreso y boton de volver al
 * inicio. El faceplate va como hermano del footer, pegado al borde
 * inferior: su linea de arriba cierra el faceplate y la del footer,
 * debajo, el boton de volver. Al colapsar a icono el faceplate se oculta
 * (no cabe en la rail de 3rem).
 */
import { computed } from "vue";
import {
  ArrowLeftIcon,
  BoxesIcon,
  CpuIcon,
  FileChartColumnIcon,
  GaugeIcon,
  LayoutDashboardIcon,
  WrenchIcon,
  ZapIcon,
} from "lucide-vue-next";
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

/**
 * Icono lucide de cada item del menu de un area, por clave.
 *
 * El menu declara un emoji (`areas/<id>/index.js`), pero el shell lo pinta
 * con lucide: el emoji era un placeholder del menu y aqui se traduce. Una
 * clave sin icono cae en `FileChartColumnIcon`.
 */
const ICONOS_AREA = {
  inicio: LayoutDashboardIcon,
  def: FileChartColumnIcon,
  disp: ZapIcon,
  ent: BoxesIcon,
  proc: GaugeIcon,
};

/** El icono lucide de un item del menu del area. */
function iconoArea(clave) {
  return ICONOS_AREA[clave] || FileChartColumnIcon;
}

/** El nombre del area activa, para la etiqueta de su grupo de menu. */
const nombreArea = computed(() => (areas.area ? areas.area.nombre : "Área"));
</script>

<template>
  <Sidebar collapsible="icon" class="bg-card text-sidebar-foreground" data-testid="sidebar">
    <!-- Cabecera de marca: la misma altura que el topbar (h-14), para que
         las dos lineas del `border-b` queden a la misma altura. El area
         activa vive en las migas del topbar. -->
    <SidebarHeader class="h-14 flex-row items-center gap-2 border-b border-sidebar-border px-4">
      <div
        class="flex size-8 shrink-0 items-center justify-center rounded-md bg-sidebar-primary text-sidebar-primary-foreground"
        aria-hidden="true"
      >
        <span class="text-xs font-bold tracking-tight">ZC</span>
      </div>
      <div class="min-w-0 leading-tight">
        <p class="truncate text-sm font-semibold">Zeus Control</p>
        <p class="truncate text-xs text-sidebar-foreground/60">Automatización TIA Portal</p>
      </div>
    </SidebarHeader>

    <SidebarContent>
      <!-- Colision de testid documentada: `sidebar-plc` esta en el grupo Y en
           el boton de la vista plc (sidebar-<clave>). sidebar.spec.js busca
           [data-testid="sidebar-plc"] y espera un contenedor con "PLC" y
           "Editor de bloques": find() devuelve el primero en orden de
           documento, que es el grupo. Ver docs/CAMBIOS_VISUALES.md. -->
      <SidebarGroup data-testid="sidebar-plc" class="p-2 pt-4">
        <SidebarGroupLabel class="px-2 pb-1.5 text-xs font-medium uppercase tracking-tight text-muted-foreground">
          PLC
        </SidebarGroupLabel>
        <SidebarMenu>
          <SidebarMenuItem v-for="vista in VISTAS_SHELL" :key="vista.clave">
            <SidebarMenuButton
              :is-active="areas.vista === vista.clave"
              :data-active="areas.vista === vista.clave"
              :data-testid="'sidebar-' + vista.clave"
              :tooltip="vista.etiqueta"
              class="w-full text-xs"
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
           exige la etiqueta del area, que vive en el SidebarGroupLabel
           (hermano del SidebarMenu, no hijo). -->
      <div data-testid="sidebar-menu">
        <SidebarGroup class="p-2 pt-4">
          <SidebarGroupLabel class="px-2 pb-1.5 text-xs font-medium uppercase tracking-tight text-muted-foreground">
            {{ nombreArea }}
          </SidebarGroupLabel>
          <SidebarMenu>
            <SidebarMenuItem v-for="item in areas.menu" :key="item.clave">
              <SidebarMenuButton
                :is-active="areas.vista === item.clave"
                :data-active="areas.vista === item.clave"
                :data-area-key="item.clave"
                :tooltip="item.etiqueta"
                class="w-full text-xs"
                @click="areas.irA(item.clave)"
              >
                <component :is="iconoArea(item.clave)" />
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
