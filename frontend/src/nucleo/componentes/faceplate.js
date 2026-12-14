/**
 * Ciclo de vida del faceplate de progreso como toast global.
 *
 * El faceplate (`FaceplateProgreso.vue`) flota sobre el contenido, como
 * toast de vue-sonner con id fijo: `toast.custom` con el mismo id
 * actualiza el toast en sitio, asi cada evento `progress` reemplaza su
 * contenido sin duplicarlo.
 *
 * Reglas de ciclo de vida:
 *
 * - El toast se ve mientras hay trabajo que reportar: `progreso.active`
 *   o `progreso.error`, y solo con un area activa (en la pantalla de
 *   bienvenida no aparece).
 * - Cuando el trabajo termina (evento `job`), el anuncio es el toast
 *   terminal que emite el store de trabajos; el faceplate se cierra aqui
 *   para no quedarse ahi. El progreso puede seguir `active` hasta el
 *   siguiente evento `progress`, por eso el cierre tambien reacciona a
 *   `ultimoJob`.
 * - El operario puede cerrarlo a mano antes de tiempo: el boton del
 *   faceplate despide el toast y limpia el store.
 */
import { markRaw, watch } from "vue";
import { toast } from "vue-sonner";
import FaceplateProgreso from "./FaceplateProgreso.vue";
import { useAreasStore } from "../stores/areas.js";
import { useTrabajosStore } from "../stores/trabajos.js";

/** Id del toast del faceplate: con el mismo id, `toast.custom` lo actualiza en sitio. */
export const ID_TOAST_FACEPLATE = "progreso-tarea";

/**
 * Mantiene el faceplate de progreso sincronizado con el store de
 * trabajos. Se llama una sola vez, en el setup del shell (`App.vue`),
 * con el Toaster montado.
 */
export function usarFaceplateProgreso() {
  const trabajos = useTrabajosStore();
  const areas = useAreasStore();

  // El avance cambia (o cambia el area activa): abrir el toast si hay
  // trabajo que reportar, cerrarlo si no.
  watch(
    [() => trabajos.progreso, () => areas.area],
    ([progreso]) => {
      if (!areas.area || (!progreso.active && !progreso.error)) {
        toast.dismiss(ID_TOAST_FACEPLATE);
        return;
      }
      toast.custom(markRaw(FaceplateProgreso), {
        id: ID_TOAST_FACEPLATE,
        duration: Infinity,
        position: "bottom-right",
        componentProps: { progreso: { ...progreso } },
      });
    },
  );

  // El trabajo termina: el toast terminal lo emite el store de trabajos;
  // el faceplate se cierra para que no se quede ahi.
  watch(
    () => trabajos.ultimoJob,
    () => {
      toast.dismiss(ID_TOAST_FACEPLATE);
    },
  );
}