<script setup>
/**
 * Dialogo de confirmacion de una accion que modifica el PLC.
 *
 * Lo comparten las vistas de dispositivos, entidades y procesos: mismo
 * markup, mismo comportamiento. Emite `confirmar` y `cancelar`; el estado
 * `abierto` lo manda el padre.
 *
 * Es el `AlertDialog` de shadcn-vue tal cual: la jerarquia del primitivo,
 * sin overrides ni envoltorios propios. Lo unico propio son los testids,
 * que llevan el prefijo que pasa cada vista para que cada spec siga
 * apuntando a su dialogo.
 *
 * El panel es el contenido del primitivo (teletransportado al `body`), con
 * el `role="alertdialog"` que reka le pone. No lleva `<AlertDialogTrigger>`:
 * quien lo abre es el boton de la vista, asi que la apertura va controlada
 * por la prop `abierto`.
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
    <AlertDialogContent :data-testid="`${prefijo}-confirmar-dialogo`">
      <AlertDialogHeader>
        <AlertDialogTitle>Confirmar cambios en TIA Portal</AlertDialogTitle>
        <AlertDialogDescription
          :data-testid="`${prefijo}-confirmar-texto`"
          class="whitespace-pre-wrap"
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
