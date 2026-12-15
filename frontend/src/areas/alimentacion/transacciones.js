/**
 * La clase del estado de una transaccion: confirmada, revertida o vacia.
 *
 * @param {string} estado el estado de la transaccion.
 * @returns {string} las clases del texto.
 */
export function claseDeTransaccion(estado) {
  if (estado === "confirmada") return "text-green-600";
  if (estado === "revertida") return "text-red-600";
  return "text-muted-foreground";
}