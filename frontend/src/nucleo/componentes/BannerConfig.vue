<script setup>
/**
 * Banner de configuracion incompatible.
 *
 * Sale cuando el `config.json` del operario no vale: le falta la seccion de
 * un area registrada. El config **no** se sustituye nunca, asi que el aviso
 * dice que hacer en vez de arreglarlo solo.
 */
import { onMounted } from "vue";
import { Card } from "@/components/ui/card";
import { useConfigStore } from "../stores/config.js";

const config = useConfigStore();

onMounted(() => {
  config.cargar();
});
</script>

<template>
  <Card
    v-if="config.incompatible"
    class="shrink-0 flex-row items-start gap-3 rounded-none border border-destructive bg-destructive px-6 py-2 text-sm text-white shadow-none ring-0"
    data-testid="banner-config"
    role="alert"
  >
    <span class="shrink-0 font-medium uppercase tracking-wider">Configuración</span>
    <span class="min-w-0">{{ config.motivo }}</span>
  </Card>
</template>
