<script setup>
/**
 * Dialogo de confirmacion de una accion que modifica el PLC.
 *
 * Lo comparten las vistas de dispositivos, entidades y procesos: mismo
 * markup, mismo comportamiento. Emite `confirmar` y `cancelar`; el estado
 * `abierto` lo manda el padre.
 *
 * Envuelve el `AlertDialog` de shadcn-vue. El panel real es el contenido
 * del primitivo (teletransportado al `body`); el `div` del fondo solo aporta
 * el testid y el click que cancela, porque el overlay del primitivo no cierra
 * al pulsarlo.
 *
 * Escape cierra por `update:open(false)` del primitivo. Los botones del
 * primitivo emiten su evento y ademas cierran el dialogo (el mismo
 * `update:open(false)`), asi que el cierre por confirmar no reemite
 * `cancelar`: se filtra con la marca `confirmando`.
 *
 * Los testids llevan el prefijo que pasa cada vista, para que cada spec
 * siga apuntando a su dialogo.
 */
import { ref } from "vue";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog";

defineProps({
  /** `true` mientras el dialogo esta abierto. */
  abierto: { type: Boolean, required: true },
  /** El texto de la confirmacion. */
  texto: { type: String, required: true },
  /** Prefijo de los testids: `entidades`, `dispositivos`, `procesos`. */
  prefijo: { type: String, required: true },
});

const emit = defineEmits(["confirmar", "cancelar"]);

/**
 * `true` mientras el boton "Sí, aplicar" esta cerrando el dialogo, para que
 * el `update:open(false)` de ese cierre no reemita `cancelar`.
 */
const confirmando = ref(false);

/** Cierra por confirmar: se marca y se emite el evento propio. */
function confirmar() {
  confirmando.value = true;
  emit("confirmar");
}

/** Cierre del primitivo (Escape o boton): emite `cancelar` si no es el de confirmar. */
function alCerrar(abierto) {
  if (abierto) {
    confirmando.value = false;
    return;
  }
  if (confirmando.value) {
    confirmando.value = false;
    return;
  }
  emit("cancelar");
}
</script>

<template>
  <AlertDialog :open="abierto" @update:open="alCerrar">
    <!-- El fondo no se ve: el overlay del primitivo pinta el velo. Este
         div solo aporta el testid y el click que cancela. -->
    <div
      v-if="abierto"
      class="hidden"
      :data-testid="`${prefijo}-confirmar-fondo`"
      @click="emit('cancelar')"
    />

    <AlertDialogContent
      class="sm:max-w-md!"
      role="dialog"
      aria-modal="true"
      :data-testid="`${prefijo}-confirmar-dialogo`"
    >
      <AlertDialogHeader>
        <AlertDialogTitle>Confirmar cambios en TIA Portal</AlertDialogTitle>
        <AlertDialogDescription
          class="font-mono whitespace-pre-wrap"
          :data-testid="`${prefijo}-confirmar-texto`"
        >
          {{ texto }}
        </AlertDialogDescription>
      </AlertDialogHeader>

      <AlertDialogFooter>
        <AlertDialogCancel
          type="button"
          variant="outline"
          :data-testid="`${prefijo}-confirmar-no`"
        >
          Cancelar
        </AlertDialogCancel>
        <AlertDialogAction
          type="button"
          :data-testid="`${prefijo}-confirmar-si`"
          @click="confirmar"
        >
          Sí, aplicar
        </AlertDialogAction>
      </AlertDialogFooter>
    </AlertDialogContent>
  </AlertDialog>
</template>
