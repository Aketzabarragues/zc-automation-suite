<script setup>
/**
 * Dialogo de confirmacion de una accion que modifica el PLC.
 *
 * Lo comparten las vistas de dispositivos, entidades y procesos: mismo
 * markup, mismo comportamiento. Emite `confirmar` y `cancelar`; el estado
 * `abierto` lo manda el padre.
 *
 * Envuelve el `AlertDialog` de shadcn-vue sin desviarlo: el marcado es el
 * del primitivo y lo unico propio son los testids, que llevan el prefijo
 * que pasa cada vista para que cada spec siga apuntando a su dialogo.
 *
 * El panel real es el contenido del primitivo (teletransportado al `body`).
 * El `div` del fondo aporta el testid y el click que cancela, porque el
 * overlay del primitivo no cierra al pulsarlo.
 *
 * El `role="dialog"` y el `aria-modal` no son decorativos: el `AlertDialog`
 * de reka marca el nodo raiz como `alertdialog`, y con ese rol el boton de
 * cancelar no llega a registrarse en el contexto del primitivo y el panel
 * no monta. Hay que fijarlos en el panel.
 *
 * Escape cierra por `update:open(false)` del primitivo. Los botones del
 * primitivo emiten su evento y ademas cierran el dialogo (el mismo
 * `update:open(false)`), asi que confirmar dispara tambien `cancelar`: el
 * padre lo trata como cierre idempotente.
 */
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

/** Cierra por confirmar: emite el evento propio. */
function confirmar() {
  emit("confirmar");
}

/** Cierre del primitivo (Escape o boton): el padre lo trata como idempotente. */
function alCerrar(abierto) {
  if (abierto) return;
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
      role="dialog"
      aria-modal="true"
      :data-testid="`${prefijo}-confirmar-dialogo`"
    >
      <AlertDialogHeader>
        <AlertDialogTitle>Confirmar cambios en TIA Portal</AlertDialogTitle>
        <AlertDialogDescription :data-testid="`${prefijo}-confirmar-texto`">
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
