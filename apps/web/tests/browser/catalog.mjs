import assert from "node:assert/strict";
import { mkdir, readFile } from "node:fs/promises";
import { join } from "node:path";
import { chromium } from "playwright-core";

const origin = process.env.CATALOG_URL || "http://127.0.0.1:8080";
const screenshots = process.env.SCREENSHOTS_DIR || "output/browser";
const catalog = JSON.parse(await readFile(new URL("../../../../data/catalog.json", import.meta.url), "utf8"));
const browser = await chromium.launch({ executablePath: process.env.CHROME_BIN || "google-chrome" });

try {
  await mkdir(screenshots, { recursive: true });
  const phone = { width: 390, height: 844 };
  const page = await browser.newPage({ viewport: phone, isMobile: true, hasTouch: true, locale: "es-PE" });
  const errors = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await page.goto(origin, { waitUntil: "domcontentloaded" });
  const count = page.locator(".result-count");
  const button = (name) => page.getByRole("button", { name, exact: true });
  const tabs = page.getByRole("navigation", { name: "Accesos de la aplicación" });
  const noOverflow = async (width) => {
    await page.setViewportSize({ width, height: phone.height });
    const scrollWidth = await page.evaluate(() => document.documentElement.scrollWidth);
    assert.equal(scrollWidth, width, "Desbordamiento a " + width + " px");
  };

  // Inicio: portada, accesos por tipo, radiador destacado y productos.
  await page.locator(".home-hero h1").waitFor();
  assert.equal(await tabs.locator('[aria-current="page"]').innerText(), "Inicio");
  await page.locator(".home .shop-grid article").first().waitFor();
  assert.equal(await page.locator(".home-family").count(), 6);
  assert.equal(await page.locator(".home .shop-grid article").count(), 8);
  // Con o sin WebGL, la portada termina de cargar sin dejar la página rota.
  await page.locator(".hero-3d.is-ready, .hero-3d.is-unavailable").waitFor();
  for (const width of [320, 390, 768, 1366]) await noOverflow(width);
  await page.setViewportSize(phone);
  await page.screenshot({ path: join(screenshots, "inicio.png") });

  // El sonido espera al visitante, se puede silenciar y recuerda lo que se eligió.
  const sound = page.locator(".home-hero-sound button").first();
  assert.equal(await sound.getAttribute("data-sound"), "waiting");
  for (const [label, state] of [["Activar sonido", "on"], ["Silenciar", "off"]]) {
    assert.equal(await sound.innerText(), label);
    await sound.click();
    await page.waitForFunction((wanted) => document.querySelector(".home-hero-sound button").dataset.sound === wanted, state);
  }
  await page.reload({ waitUntil: "domcontentloaded" });
  assert.equal(await sound.getAttribute("data-sound"), "off");

  // El bloque 3D del inicio deja elegir entre una pieza de cada tipo.
  const picker = page.locator(".home-showcase-picker button");
  assert.equal(await picker.count(), 5);
  await picker.nth(1).click();
  assert.equal(await picker.nth(1).getAttribute("aria-pressed"), "true");
  assert.match(await page.locator(".home-specs").innerText(), /\d mm/i);
  await picker.first().click();

  // Ficha con modelo 3D y fotos reales de la pieza.
  await page.locator(".home-showcase").getByText("Ver ficha y fotos").click();
  await page.locator(".product-view").first().waitFor();
  assert.ok((await page.locator(".product-meta").innerText()).includes("BHTB4763002"));
  for (const view of ["Foto del radiador", "Foto del embalaje"]) {
    await button(view).click();
    await page.waitForFunction(() => {
      const photo = document.querySelector(".product-gallery img.is-photo");
      return photo?.complete && photo.naturalWidth > 0;
    });
  }
  await noOverflow(320);
  await page.setViewportSize(phone);

  // Un radiador del catálogo modelado a medida: foto, vista de estudio y plano acotado.
  await page.goto(new URL("/producto/radiador-freightliner-argocy-1-194-x-0-668-x-0-05-bhtd5292/", page.url()).href);
  await button("Medidas").waitFor();
  assert.ok((await page.locator(".product-meta").innerText()).includes("1194 × 668 × 50 mm"));
  for (const view of ["Foto del repuesto", "Vista de estudio", "Medidas"]) {
    await button(view).click();
    await page.waitForFunction(() => {
      const image = document.querySelector(".product-gallery > img");
      return image?.complete && image.naturalWidth > 0;
    });
  }
  assert.match(await page.locator(".product-gallery > img").getAttribute("src"), /medidas\.webp$/);
  await noOverflow(320);
  await page.setViewportSize(phone);

  // Una pieza sin medidas publicadas: tiene modelo y vista de estudio, pero no plano.
  const cooler = catalog.products.find((product) => product.sku === "A0021888001");
  await page.goto(new URL("/producto/" + cooler.slug + "/", page.url()).href);
  await button("Vista de estudio").click();
  await page.waitForFunction(() => document.querySelector(".product-gallery > img")?.naturalWidth > 0);
  assert.equal(await button("Medidas").count(), 0);

  await tabs.getByText("Productos").click();
  await count.waitFor();
  assert.equal(await count.innerText(), "186 productos");
  assert.equal(await page.locator(".shop-grid .product-card-3d").count(), 24);
  assert.equal(await page.locator(".shop-grid article").count(), 24);
  assert.equal(await page.locator(".family-choice").count(), 3);
  await page.waitForFunction(() => document.fonts.status === "loaded" &&
    [...document.querySelectorAll(".family-photo img, .shop-grid article:first-child img")].every(img => img.complete && img.naturalWidth));
  await page.screenshot({ path: join(screenshots, "movil.png") });

  for (const [width, columns] of [[320, 2], [360, 2], [390, 2], [430, 2], [768, 3], [1366, 4]]) {
    await page.setViewportSize({ width, height: phone.height });
    const layout = await page.evaluate(() => ({
      scrollWidth: document.documentElement.scrollWidth,
      columns: getComputedStyle(document.querySelector(".shop-grid")).gridTemplateColumns.split(" ").length,
    }));
    assert.equal(layout.scrollWidth, width, "Desbordamiento a " + width + " px");
    assert.equal(layout.columns, columns);
    const fit = await page.locator(".family-choice").evaluateAll(cards => cards.every(card => {
      const image = card.querySelector("img").getBoundingClientRect();
      const frame = card.querySelector(".family-photo").getBoundingClientRect();
      return image.top >= frame.top - 1 && image.bottom <= frame.bottom + 1;
    }));
    assert.ok(fit, "Imágenes de categoría dentro de su espacio a " + width + " px");
  }
  await page.screenshot({ path: join(screenshots, "portada.png") });
  await page.setViewportSize(phone);

  await button("Radiadores").click();
  assert.equal(await count.innerText(), "72 productos");
  await page.getByLabel("Filtrar por marca").selectOption("Volvo");
  const volvo = await count.innerText();
  assert.match(volvo, /^[1-9]/);
  assert.ok((await page.locator(".shop-grid .product-category").allTextContents()).every(make => make === "Volvo"));
  await page.getByLabel("Ordenar productos").selectOption("inverso");
  await page.reload({ waitUntil: "domcontentloaded" });
  await count.waitFor();
  assert.equal(await count.innerText(), volvo);
  assert.equal(await page.getByLabel("Ordenar productos").inputValue(), "inverso");
  const code = (await page.locator(".product-code").first().innerText()).replace(/^Código /, "");
  await button("Limpiar filtros").click();
  await page.locator("#catalog-query").fill(code);
  await page.locator(".shop-grid article h3 a").first().click();
  assert.ok((await page.locator(".product-meta").innerText()).includes(code));
  const quote = new URL(await page.locator(".purchase-row a").getAttribute("href"));
  assert.equal(quote.origin + quote.pathname, "https://wa.me/51919475144");
  assert.ok(quote.searchParams.get("text").includes(code));

  await tabs.getByText("Productos").click();
  for (const family of ["Llantas", "Aceites"]) {
    await button(family).click();
    assert.equal(await count.innerText(), "0 productos");
    const href = await page.locator(".catalog-inquiry").getAttribute("href");
    assert.ok(decodeURIComponent(href).includes(family.toLowerCase()));
    await button("Ver todos los productos").click();
  }
  await button("Ver todas").click();
  await button("Enfriadores").click();
  assert.equal(await count.innerText(), "33 productos");
  await button("Limpiar filtros").click();
  await button("Siguiente").click();
  assert.match(await page.locator(".catalog-pages").innerText(), /Página 2 de 8/);
  await button("Anterior").click();

  await tabs.getByText("Carrito").click();
  assert.equal(new URL(page.url()).pathname, "/cart/");
  await tabs.getByText("Contacto").click();
  await page.locator('.contact-info a[href^="https://wa.me/51919475144"]').waitFor();
  await tabs.getByText("Mi cuenta").click();
  await page.locator('main input[type="password"]').first().waitFor();
  await button("Abrir menú").click();
  await page.locator("#mobile-menu.is-open").waitFor();
  await button("Cerrar menú").click();
  await page.goto(origin + "/categoria-producto/volvo/", { waitUntil: "domcontentloaded" });
  await count.waitFor();
  assert.match(await count.innerText(), /^[1-9]/);
  assert.ok((await page.locator(".shop-grid .product-category").allTextContents()).every(make => make === "Volvo"));
  assert.deepEqual(errors, []);
  console.log("Inicio, ficha con fotos, productos, categorías, orden, marcas, búsqueda por código, cotización y navegación verificados en seis anchos.");
} finally {
  await browser.close();
}
