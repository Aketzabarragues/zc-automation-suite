import { clsx } from "clsx";
import { twMerge } from "tailwind-merge";

/** Combina clases de Tailwind resolviendo los conflictos. */
export function cn(...inputs) {
  return twMerge(clsx(inputs));
}
