<script setup>
/**
 * Shell de la SPA.
 *
 * Dos niveles: la pantalla de inicio (selector de area) y el interior del
 * area (barra lateral, barra superior, contenido y consola).
 *
 * Al cargar, la SPA se hidrata con el estado de la sesion del backend: lo
 * que hay en el servidor (TIA, PLCs, PLC seleccionado y su escaneo, Excel).
 *
 * El sidebar de shadcn-vue es `position: fixed`: el `SidebarProvider` envuelve
 * a `Sidebar` y a `SidebarInset` como hermanos directos en un contenedor en
 * fila; el hijo `sidebar-gap` del `Sidebar` reserva el ancho en el flujo y el
 * `SidebarInset` empieza donde el gap termina, bajo el contenedor fijo. La
 * raiz tiene altura fija (`h-svh`) y no scrollea: scrollean el `main` y las
 * tablas, por separado.
 */
import { computed, onMounted } from "vue";
import BannerConfig from "./nucleo/componentes/BannerConfig.vue";
import Bienvenida from "./nucleo/componentes/Bienvenida.vue";
import ConsolaLogs from "./nucleo/componentes/ConsolaLogs.vue";
import ShellSidebar from "./nucleo/componentes/ShellSidebar.vue";
import ShellTopbar from "./nucleo/componentes/ShellTopbar.vue";
import EditorBloques from "./nucleo/vistas/EditorBloques.vue";
import VistaPlc from "./nucleo/vistas/Plc.vue";
import { usarFaceplateProgreso } from "./nucleo/componentes/faceplate.js";
import { useAreasStore } from "./nucleo/stores/areas.js";
import { useSesionStore } from "./nucleo/stores/sesion.js";
import {
  Empty,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from "@/components/ui/empty";
import { SidebarProvider, SidebarInset } from "@/components/ui/sidebar";
import { Toaster } from "@/components/ui/sonner";

const areas = useAreasStore();
const sesion = useSesionStore();

// El faceplate de progreso flota como toast global: se monta y se cierra
// con los eventos del store de trabajos (ver faceplate.js).
usarFaceplateProgreso();

/** El item de menu de la vista activa, para el aviso de vista pendiente. */
const itemActivo = computed(() =>
  areas.menu.find((item) => item.clave === areas.vista),
);

onMounted(() => {
  sesion.hidratar();
});
</script>

<template>
  <SidebarProvider>
    <div class="flex h-svh w-full flex-col overflow-hidden bg-background text-foreground">
      <BannerConfig />

      <template v-if="!areas.area">
        <Bienvenida />
        <!-- La consola tambien se ve en la bienvenida: los avisos de
             conexion y arranque deben verse antes de entrar en un area. -->
        <div class="shrink-0 h-36">
          <ConsolaLogs />
        </div>
      </template>

      <template v-else>
        <!-- Fila del sidebar: `ShellSidebar` y `SidebarInset` son hermanos
             directos, como exige el `SidebarProvider`. -->
        <div class="flex min-h-0 flex-1 overflow-hidden">
          <ShellSidebar />

          <SidebarInset class="flex min-w-0 flex-1 flex-col overflow-hidden">
            <ShellTopbar />

            <main class="flex min-h-0 flex-1 flex-col overflow-y-auto p-5">
              <VistaPlc v-if="areas.vista === 'plc'" />
              <EditorBloques v-else-if="areas.vista === 'block-editor'" />
              <component :is="areas.componenteVista" v-else-if="areas.componenteVista" />

              <Empty
                v-else
                class="border bg-muted/30 p-10"
                data-testid="vista-pendiente"
              >
                <EmptyHeader>
                  <EmptyMedia>
                    <span class="text-5xl opacity-40" aria-hidden="true">{{
                      itemActivo ? itemActivo.icono : "📄"
                    }}</span>
                  </EmptyMedia>
                  <EmptyTitle>{{ itemActivo ? itemActivo.etiqueta : "Vista" }}</EmptyTitle>
                  <EmptyDescription>Esta vista todavía no está implementada.</EmptyDescription>
                </EmptyHeader>
              </Empty>
            </main>

            <!-- El alto del pie: el ScrollArea de la consola hereda la altura. -->
            <div class="shrink-0 h-36">
              <ConsolaLogs />
            </div>
          </SidebarInset>
        </div>
      </template>

      <!-- El Toaster: los trabajos terminados (toast.success/toast.error
           del store) y el faceplate de progreso (toast.custom de
           faceplate.js) flotan sobre todo el contenido, asi que se
           montan una sola vez en la raiz del shell. -->
      <Toaster />
    </div>
  </SidebarProvider>
</template>
