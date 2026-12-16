/**
 * Captura y mide las 4 variantes de cada HTML de la demo.
 *
 * Uso: node _capturar.mjs [fichero.html ...]
 *
 * Para cada HTML:
 *   - abre el fichero con file://
 *   - mide el DOM de cada variante (getBoundingClientRect().height,
 *     getComputedStyle().borderRadius)
 *   - comprueba que no hay emojis, ni div cocidos, ni medidas con unidad
 *     arbitraria, ni colores de paleta cruda
 *   - comprueba que los data-testid coinciden con los de la vista real
 *   - guarda una captura por variante en ../capturas/
 */
import { chromium } from "/usr/lib/node_modules/@playwright/mcp/node_modules/playwright/index.mjs";
import { readFileSync, writeFileSync, mkdirSync, readdirSync } from "node:fs";
import { resolve, dirname, basename } from "node:path";
import { fileURLToPath } from "node:url";

const aqui = dirname(fileURLToPath(import.meta.url));
const dirVistas = aqui;
const dirCapturas = resolve(aqui, "capturas");

/** Los ficheros HTML de la demo. */
const ficheros = process.argv.slice(2);
const aCapturar = ficheros.length
  ? ficheros.map((f) => resolve(aqui, f))
  : readdirSync(resolve(dirVistas, "vistas"))
      .filter((f) => f.endsWith(".html"))
      .map((f) => resolve(dirVistas, "vistas", f));

mkdirSync(dirCapturas, { recursive: true });

/** Las vistas reales, para comparar los data-testid. */
const VISTAS_REALES = {
  "inicio.html": "frontend/src/areas/alimentacion/vistas/Inicio.vue",
  "entidades.html": "frontend/src/areas/alimentacion/vistas/Entidades.vue",
  "dispositivos.html": "frontend/src/areas/alimentacion/vistas/Dispositivos.vue",
  "procesos.html": "frontend/src/areas/alimentacion/vistas/Procesos.vue",
  "definicion-programacion.html":
    "frontend/src/areas/alimentacion/vistas/DefinicionProgramacion.vue",
  "comentarios-proceso.html": "frontend/src/areas/alimentacion/vistas/ComentariosProceso.vue",
  "crear-proceso.html": "frontend/src/areas/alimentacion/vistas/CrearProceso.vue",
};

const raiz = resolve(aqui, "../..");
const navegador = await chromium.launch();
const pagina = await navegador.newPage({ viewport: { width: 1280, height: 900 } });

const informe = [];

for (const ruta of aCapturar) {
  const nombre = basename(ruta);
  const id = nombre.replace(/\.html$/, "");
  console.log(`\n=== ${nombre} ===`);
  await pagina.goto(`file://${ruta}`, { waitUntil: "load" });

  // ── comprobaciones estaticas sobre el fichero ───────────────────────────
  const html = readFileSync(ruta, "utf8");
  const problemas = [];

  // emojis
  const emojis = html.match(/[\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}\u{2B00}-\u{2BFF}\u{FE0F}]/gu);
  if (emojis) problemas.push(`emojis: ${[...new Set(emojis)].join(" ")}`);

  // medidas con unidad arbitraria (px/rem/vh/vw/ch/pt/em)
  const medidas = html.match(/\[[^\]"']*\d+(px|rem|em|vh|vw|ch|pt|%)\][^\s"'<>]*/g);
  if (medidas) problemas.push(`medidas con unidad: ${[...new Set(medidas)].join(" ")}`);

  // clases de paleta cruda fuera de los tokens. `green-500` es el token
  // propio del repo (`--color-green-500` en style.css), no paleta cruda.
  const crudas = html.match(
    /\b(?:bg|text|border|ring|fill|stroke)-(?:red|blue|amber|yellow|indigo|purple|pink|gray|grey|slate|zinc|neutral|stone|cyan|teal|sky|lime|emerald|orange|rose|violet|fuchsia)-?\d{2,3}\b/g,
  );
  if (crudas) problemas.push(`paleta cruda: ${[...new Set(crudas)].join(" ")}`);

  // div cocido con superficie de tarjeta
  const cocidos = html.match(/class="[^"]*\bbg-card\b[^"]*\bborder\b[^"]*\brounded\b[^"]*\bp-3\b[^"]*"/g);
  if (cocidos) problemas.push(`div cocido: ${cocidos.length} caso(s)`);

  // separadores estructurales: `border-t`/`border-b` entre bandas. El `border-b!`
  // de las filas `Item` es el divisor que prescribe la guia 2.3, no una banda.
  const separadores = html.match(/class="[^"]*\bborder-(?:t|b)\b(?![!])[^"]*"/g);
  if (separadores) problemas.push(`border-t/b: ${separadores.join(" ")}`);

  // ── data-testid de la vista real ─────────────────────────────────────────
  // Cada demo muestra SU vista. Los testids de la vista HIJA (Procesos monta
  // comentariosProceso) se comprueban en la demo de esa hija, no aqui.
  const vistaReal = VISTAS_REALES[nombre];
  const testidsReales = new Set();
  if (vistaReal) {
    {
      {
        const fuente = readFileSync(resolve(raiz, vistaReal), "utf8");
      for (const m of fuente.matchAll(/:data-testid="'([^"{}']+)' \+ ([^"]+)"/g)) {
        // `:data-testid="'area-accion-' + accion.clave"`: el valor en runtime
        // es la concatenacion. Se registra el prefijo para comparar.
        testidsReales.add(`${m[1]}*`);
      }
      for (const m of fuente.matchAll(/data-testid="([^"{}]+)"/g)) {
        // solo los testids estaticos: los dinamicos se expanden en el render.
        if (m[1].includes("+")) continue;
        testidsReales.add(m[1]);
      }
    }
    // los generados por DialogoConfirmacion: los produce un componente, no la vista
    for (const prefijo of ["entidades", "dispositivos", "procesos", "crear-proceso"]) {
      for (const sufijo of [
        "-confirmar-fondo",
        "-confirmar-dialogo",
        "-confirmar-texto",
        "-confirmar-no",
        "-confirmar-si",
      ]) {
        testidsReales.delete(prefijo + sufijo);
      }
    }
    // los testids de las OPCIONES de un Select: viven en un popup por portal
    // (SelectContent), que no se renderiza en un HTML estatico.
    for (const t of [...testidsReales]) {
      if (t.endsWith("-opcion")) testidsReales.delete(t);
    }
    }
  }

  // ── medidas y capturas por variante ──────────────────────────────────────
  // Se mide con la variante VISIBLE: un panel con `hidden` tiene alto 0.
  const variantes = [];
  const testidsTodos = await pagina.evaluate(() => {
    const todos = new Set();
    for (const e of document.querySelectorAll("[data-testid]")) {
      todos.add(e.getAttribute("data-testid"));
    }
    return [...todos];
  });
  for (const v of ["A", "B", "C", "D"]) {
    await pagina.evaluate((vv) => {
      const btn = document.querySelector(`.demo-variant-btn[data-v="${vv}"]`);
      if (btn) btn.click();
    }, v);
    await pagina.waitForTimeout(150);

    const medida = await pagina.evaluate((vv) => {
      const panel = document.querySelector(`.demo-panel[data-variante="${vv}"]`);
      if (!panel) return null;
      const root = panel.querySelector(".vista");
      const r = root ? root.getBoundingClientRect() : null;
      const tarjeta = root ? root.querySelector(".card") : null;
      const tablas = [...panel.querySelectorAll(".table-wrap")].map((t) => ({
        alto: Math.round(t.getBoundingClientRect().height),
        min: getComputedStyle(t).minHeight,
      }));
      const testids = [...panel.querySelectorAll("[data-testid]")].map((e) =>
        e.getAttribute("data-testid"),
      );
      const botones = [...panel.querySelectorAll("button")];
      const svg = [...panel.querySelectorAll("svg")];
      return {
        variante: vv,
        altoRaiz: r ? Math.round(r.height) : 0,
        anchoRaiz: r ? Math.round(r.width) : 0,
        radioCard: tarjeta ? getComputedStyle(tarjeta).borderRadius : null,
        radioBoton: (() => {
          const b = panel.querySelector(".button");
          return b ? getComputedStyle(b).borderRadius : null;
        })(),
        tablas,
        testids: [...new Set(testids)],
        numBotones: botones.length,
        botonesSinType: botones.filter((b) => !b.getAttribute("type")).length,
        numIconos: svg.length,
        altoTotal: panel.scrollHeight,
        scrollVertical: (() => {
          const main = document.querySelector(".demo-panels");
          return main ? getComputedStyle(main).overflowY : null;
        })(),
      };
    }, v);
    if (medida) variantes.push(medida);

    const destino = resolve(dirCapturas, `${id}-${v}.png`);
    await pagina.screenshot({ path: destino, fullPage: true });
  }

  // volver a A
  await pagina.evaluate(() => {
    document.querySelector('.demo-variant-btn[data-v="A"]')?.click();
  });

  // ── comparacion de testids ───────────────────────────────────────────────
  // Los errores de JOB pasan al toast (guia 1.6): su testid NO se exige en la
  // vista. Los de DialogoConfirmacion los genera un componente, no la vista:
  // no se exigen en la demo.
  const TESTIDS_QUE_VAN_AL_TOAST = new Set([
    "entidades-error",
    "dispositivos-error",
    "procesos-error",
    "crear-error",
  ]);
  // Los testids de la vista HIJA que Procesos monta (comentariosProceso.vue):
  // en la demo de Procesos se ven, porque el panel va montado ahi. En la demo
  // de comentarios-proceso son los suyos.
  const TESTIDS_DE_VISTA_HIJA = new Set([
    "procesos-resumen",
    "proc-sync-close",
    "proc-sync-generate-preview",
    "procesos-pestanas",
    "procesos-tabla",
    "procesos-aplicar",
    "procesos-transacciones",
    "procesos-vacio",
  ]);
  const testidsDemo = new Set(testidsTodos);
  const faltan = [...testidsReales].filter(
    (t) =>
      !testidsDemo.has(t) &&
      !TESTIDS_QUE_VAN_AL_TOAST.has(t) &&
      !(t.endsWith("*") &&
        [...testidsDemo].some((d) => d.startsWith(t.slice(0, -1)))),
  );
  const sobran = [...testidsDemo].filter(
    (t) =>
      !testidsReales.has(t) &&
      ![...testidsReales].some(
        (r) => r.endsWith("*") && t.startsWith(r.slice(0, -1)),
      ) &&
      !TESTIDS_DE_VISTA_HIJA.has(t),
  );

  const resumen = {
    fichero: nombre,
    problemas,
    variantes: variantes.map((v) => ({
      variante: v.variante,
      altoRaiz: v.altoRaiz,
      anchoRaiz: v.anchoRaiz,
      radioCard: v.radioCard,
      tablas: v.tablas,
      numBotones: v.numBotones,
      botonesSinType: v.botonesSinType,
      numIconos: v.numIconos,
      altoTotal: v.altoTotal,
    })),
    testidsFaltan: faltan,
    testidsSobran: sobran,
  };
  informe.push(resumen);

  console.log("problemas:", problemas.length ? problemas : "ninguno");
  console.log("testids que faltan:", faltan.length ? faltan : "ninguno");
  console.log("testids de mas:", sobran.length ? sobran : "ninguno");
  for (const v of resumen.variantes) {
    console.log(
      `  ${v.variante}: alto=${v.altoRaiz} ancho=${v.anchoRaiz} radio=${v.radioCard} tablas=${JSON.stringify(v.tablas)} botones=${v.numBotones} sinType=${v.botonesSinType} iconos=${v.numIconos}`,
    );
  }
}

writeFileSync(resolve(aqui, "_medidas.json"), JSON.stringify(informe, null, 2));

await navegador.close();
console.log("\nCapturas en", dirCapturas);
console.log("Medidas en frontend/demo/_medidas.json");
