/**
 * La clase del estado de una transaccion: confirmada, revertida o vacia.
 *
 * Los colores salen de los tokens semanticos del tema (success,
 * destructive, muted-foreground), no de clases de color cocidas.
 *
 * @param {string} estado el estado de la transaccion.
 * @returns {string} las clases del texto.
 */
export function claseDeTransaccion(estado) {
  if (estado === "confirmada") return "text-success";
  if (estado === "revertida") return "text-destructive";
  return "text-muted-foreground";
}