<script setup>
/**
 * Barra lateral del shell.
 *
 * Sidebar de shadcn-vue puro, colapsable a icono: cabecera de marca
 * (misma altura que el topbar, h-14), vistas del shell (PLC y editor de
 * bloques), menu del area, faceplate de progreso y boton de volver al
 * inicio. El faceplate va como hermano del footer: un Separador lo
 * delimita del boton de volver. Al colapsar a icono el faceplate se
 * oculta (no cabe en la rail de 3rem).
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
  SidebarGroupContent,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarRail,
} from "@/components/ui/sidebar";
import { Button } from "@/components/ui/button";
import { Separator } from "@/components/ui/separator";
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
  <Sidebar collapsible="icon" data-testid="sidebar">
    <!-- Cabecera de marca: contenido nuestro dentro del primitivo, que
         impone su padding. El area activa vive en las migas del topbar. -->
    <SidebarHeader class="flex-row items-center gap-2">
      <div
        class="flex size-8 shrink-0 items-center justify-center rounded-md bg-sidebar-primary text-sidebar-primary-foreground"
        aria-hidden="true"
      >
        <span class="text-xs font-bold tracking-tight">ZC</span>
      </div>
      <div class="min-w-0 leading-tight">
        <p class="truncate text-sm font-semibold">Zeus Control</p>
        <p class="truncate text-xs text-muted-foreground">Automatización TIA Portal</p>
      </div>
    </SidebarHeader>

    <SidebarContent>
      <!-- El grupo lleva su propio testid (`sidebar-grupo-vistas`): el
           boton de la vista `plc` usa `sidebar-plc`, y con el mismo testid
           el selector devolveria el primero en orden de documento (el
           grupo). Ver docs/CAMBIOS_VISUALES.md. -->
      <SidebarGroup data-testid="sidebar-grupo-vistas">
        <SidebarGroupLabel>PLC</SidebarGroupLabel>
        <SidebarGroupContent>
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
        </SidebarGroupContent>
      </SidebarGroup>

      <!-- El testid va en el grupo, no en un div contenedor: el texto del
           grupo ya incluye la etiqueta del area (que vive en su
           SidebarGroupLabel) y los items del menu. -->
      <SidebarGroup data-testid="sidebar-grupo-area">
        <SidebarGroupLabel>{{ nombreArea }}</SidebarGroupLabel>
        <SidebarGroupContent>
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
                <component :is="iconoArea(item.clave)" />
                <span>{{ item.etiqueta }}</span>
              </SidebarMenuButton>
            </SidebarMenuItem>
          </SidebarMenu>
        </SidebarGroupContent>
      </SidebarGroup>
    </SidebarContent>

    <!-- El faceplate va fuera del footer: el Separador de aqui lo delimita
         del boton de volver, que vive en el SidebarFooter. Al colapsar a
         icono el faceplate se oculta (no cabe en la rail de 3rem). -->
    <FaceplateProgreso />

    <Separator class="bg-sidebar-border" data-testid="sidebar-separador-pie" />

    <SidebarFooter>
      <Button
        variant="outline"
        class="w-full justify-start group-data-[collapsible=icon]:justify-center group-data-[collapsible=icon]:p-0"
        data-testid="sidebar-volver"
        @click="areas.volver()"
      >
        <ArrowLeftIcon data-icon="inline-start" />
        <span class="group-data-[collapsible=icon]:hidden">Volver al inicio</span>
      </Button>
    </SidebarFooter>

    <SidebarRail />
  </Sidebar>
</template>
