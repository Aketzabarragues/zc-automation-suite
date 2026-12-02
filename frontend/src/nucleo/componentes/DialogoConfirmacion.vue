<script setup>
/**
 * Dialogo de confirmacion de una accion que modifica el PLC.
 *
 * Lo comparten las vistas de dispositivos, entidades y procesos: mismo
 * markup, mismo comportamiento. Envoltorio fino del primitivo
 * `alert-dialog` (reka-ui): el primitivo aporta el portal, la trampa de
 * foco, el foco inicial en Cancelar y la devolucion del foco; las clases
 * de la caja y de los botones son las literales de antes (cambio visual
 * cero, ver `docs/componentes-ui.md`).
 *
 * Escape lo cierra solo mientras este abierto. El click fuera ya NO
 * cierra: es el comportamiento de `alert-dialog` (un click accidental no
 * debe perder la confirmacion). Emite `confirmar` y `cancelar`; el estado
 * `abierto` lo manda el padre.
 *
 * El cierre por Escape y por Cancelar lo hace el primitivo, que lo avisa
 * con `update:open(false)`; `alCerrar` lo traduce a `cancelar`. No hay
 * listener propio de Escape: reka ya escucha en la ventana y un segundo
 * listener emitiria `cancelar` dos veces.
 *
 * Los testids llevan el prefijo que pasa cada vista, para que cada spec
 * siga apuntando a su dialogo: `-dialogo` (la caja, con
 * `role="dialog"` + `aria-modal="true"`), `-texto`, `-no`, `-si` y
 * `-fondo` (el overlay, que se le pasa al primitivo con `overlay-testid`;
 * identifica el fondo, pero no cierra al hacer click).
 */
import {
  AlertDialog,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogFooter,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog";
import { Button } from "@/components/ui/button";

const props = defineProps({
  /** `true` mientras el dialogo esta abierto. */
  abierto: Boolean,
  /** El texto de la confirmacion. */
  texto: String,
  /** Prefijo de los testids: `entidades`, `dispositivos`, `procesos`. */
  prefijo: String,
});

const emit = defineEmits(["confirmar", "cancelar"]);

/**
 * El primitivo emite `update:open(false)` cuando se cierra por Escape o
 * por el boton Cancelar. Se traduce a `cancelar`; `abierto` sigue
 * mandandolo el padre en todos los casos.
 */
function alCerrar(valor) {
  if (!valor) emit("cancelar");
}
</script>

<template>
  <AlertDialog :open="abierto" @update:open="alCerrar">
    <AlertDialogContent
      role="dialog"
      aria-modal="true"
      :data-testid="`${prefijo}-confirmar-dialogo`"
      overlay-class="bg-shell-deep/50"
      :overlay-testid="`${prefijo}-confirmar-fondo`"
      class="bg-surface-raised border-line max-w-md sm:max-w-md p-5 gap-0"
    >
      <AlertDialogTitle class="sr-only">Confirmar cambios en TIA Portal</AlertDialogTitle>
      <div
        class="font-mono text-xs text-ink bg-surface-sunken border border-line rounded p-3 mb-4 whitespace-pre-wrap"
        :data-testid="`${prefijo}-confirmar-texto`"
      >
        {{ texto }}
      </div>
      <AlertDialogFooter class="flex-row justify-end">
        <AlertDialogCancel
          class="h-[30px] px-3 py-1.5 text-xs font-semibold text-ink bg-surface-sunken hover:bg-line rounded-md border border-line transition-colors duration-200"
          :data-testid="`${prefijo}-confirmar-no`"
        >
          Cancelar
        </AlertDialogCancel>
        <!--
          El "Sí, aplicar" no es un `DialogClose` de reka: si lo fuera, su
          click emitiria `update:open(false)` y `alCerrar` traduciria un
          `cancelar` mas, duplicando el emit de `confirmar`. Emite solo
          `confirmar`; cerrar lo hace el padre (contrato de antes).
        -->
        <Button
          type="button"
          variant="default"
          :data-testid="`${prefijo}-confirmar-si`"
          class="h-[30px] px-3 text-xs font-semibold text-ink-inverse bg-accent hover:bg-accent-hover rounded-md border border-line transition-colors duration-200"
          @click="emit('confirmar')"
        >
          Sí, aplicar
        </Button>
      </AlertDialogFooter>
    </AlertDialogContent>
  </AlertDialog>
</template>
