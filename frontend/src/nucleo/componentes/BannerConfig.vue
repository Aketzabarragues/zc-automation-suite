<script setup>
/**
 * Banner de configuracion incompatible.
 *
 * Sale cuando el `config.json` del operario no vale: le falta la seccion de
 * un area registrada. El config **no** se sustituye nunca, asi que el aviso
 * dice que hacer en vez de arreglarlo solo.
 */
import { onMounted } from "vue";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { useConfigStore } from "../stores/config.js";

const config = useConfigStore();

onMounted(() => {
  config.cargar();
});
</script>

<template>
  <!-- Franja solida pegada al borde superior: sin radios ni margen. La
       variante `destructive` del primitivo Alert pinta el texto en rojo
       sobre la superficie de la tarjeta; el banner es una franja de color
       solido, asi que la superficie y el color del texto se fijan aqui. -->
  <Alert
    v-if="config.incompatible"
    variant="destructive"
    class="shrink-0 grid-cols-[auto_1fr] items-start gap-x-3 rounded-none border-destructive bg-destructive px-6 py-2 text-white"
    data-testid="banner-config"
  >
    <AlertTitle class="uppercase tracking-wider text-white">Configuración</AlertTitle>
    <AlertDescription class="text-white/90">{{ config.motivo }}</AlertDescription>
  </Alert>
</template>
