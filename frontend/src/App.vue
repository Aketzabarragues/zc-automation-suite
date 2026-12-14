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

              <div
                v-else
                class="flex flex-1 items-center justify-center rounded border border-dashed bg-muted/30 p-10 text-center text-muted-foreground"
                data-testid="vista-pendiente"
              >
                <div>
                  <div class="mb-3 text-5xl opacity-40">{{ itemActivo ? itemActivo.icono : "📄" }}</div>
                  <p class="mb-2 font-medium text-foreground">
                    {{ itemActivo ? itemActivo.etiqueta : "Vista" }}
                  </p>
                  <p class="text-xs text-muted-foreground">Esta vista todavía no está implementada.</p>
                </div>
              </div>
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
