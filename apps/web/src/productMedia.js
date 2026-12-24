import medidas from "./modelos/medidas.json";
import radiador21146403 from "./modelos/radiador-21146403.glb?url";
import radiador3a058080003 from "./modelos/radiador-3a058080003.glb?url";
import radiador81061016515 from "./modelos/radiador-81061016515.glb?url";
import radiadorBhtb4763002 from "./modelos/radiador-bhtb4763002.glb?url";
import radiadorBhtd5292 from "./modelos/radiador-bhtd5292.glb?url";

const millimetres = (value) => String(Math.round(value * 100) / 100).replace(".", ",");

// A radiator built from the catalog measurements (see blender/radiadores.py). Its core size
// comes from `medidas.json`, which the Blender build writes after measuring the model.
function catalogRadiator(name, model, photoAlt) {
  const { sku, nucleo_mm: [width, height, depth] } = medidas[name];
  const folder = `/productos/${sku.toLowerCase()}`;
  const size = `${millimetres(width)} × ${millimetres(height)} × ${millimetres(depth)} mm`;
  return {
    model,
    cover: `${folder}/render-tarjeta.webp`,
    render: `${folder}/render.webp`,
    measures: size,
    drawing: {
      src: `${folder}/medidas.webp`,
      thumb: `${folder}/medidas-mini.webp`,
      alt: `Vista frontal del radiador ${sku} con el núcleo acotado: ${size} (ancho × alto × espesor)`,
    },
    photos: [{ src: `${folder}/foto.webp`, thumb: `${folder}/foto-mini.webp`, alt: photoAlt, label: "Foto del repuesto" }],
  };
}

// Extra media that ships with the site, keyed by part code. The catalog (API or
// JSON snapshot) keeps one image per product; this adds a 3D model and photos.
const MEDIA_BY_SKU = {
  BHTB4763002: {
    model: radiadorBhtb4763002,
    // Cycles render of the same model: small for cards and thumbnails, full for the product page.
    cover: "/productos/bhtb4763002/render-tarjeta.webp",
    render: "/productos/bhtb4763002/render.webp",
    measures: "36″ × 30 3/4″ × 2 1/4″",
    photos: [
      {
        src: "/productos/bhtb4763002/foto-frontal.webp",
        thumb: "/productos/bhtb4763002/foto-frontal-mini.webp",
        alt: "Radiador BHTB4763002 de pie en su caja: tanque superior con tres tapas negras y una azul",
        label: "Foto del radiador",
      },
      {
        src: "/productos/bhtb4763002/foto-embalaje.webp",
        thumb: "/productos/bhtb4763002/foto-embalaje-mini.webp",
        alt: "Radiador BHTB4763002 dentro de su caja con protecciones en los extremos",
        label: "Foto del embalaje",
      },
    ],
  },
  21146403: catalogRadiator(
    "radiador-21146403",
    radiador21146403,
    "Radiador Mack Vision 21146403: tubos verticales, tanque inferior con tapones y dos racores de aceite",
  ),
  81061016515: catalogRadiator(
    "radiador-81061016515",
    radiador81061016515,
    "Radiador MAN Bus 81061016515: tanques laterales negros con una toma arriba a la derecha y otra abajo a la izquierda",
  ),
  BHTD5292: catalogRadiator(
    "radiador-bhtd5292",
    radiadorBhtd5292,
    "Radiador Freightliner Argosy BHTD5292: núcleo apaisado con tanques laterales y dos tomas con tapa azul",
  ),
  "3A058080003": catalogRadiator(
    "radiador-3a058080003",
    radiador3a058080003,
    "Radiador Freightliner Cascadia 3A058080003: tanques laterales, dos tomas superiores y racores de aceite a la derecha",
  ),
};

export const FEATURED_3D_SKU = "BHTB4763002";

export function withMedia(product) {
  const media = MEDIA_BY_SKU[String(product.sku || "").trim().toUpperCase()];
  return media ? { ...product, image: media.cover, media } : product;
}
