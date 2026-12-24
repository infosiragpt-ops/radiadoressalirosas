import catalogo from "./modelos/catalogo.json";
import medidas from "./modelos/medidas.json";
import radiador21146403 from "./modelos/radiador-21146403.glb?url";
import radiador3a058080003 from "./modelos/radiador-3a058080003.glb?url";
import radiador81061016515 from "./modelos/radiador-81061016515.glb?url";
import radiadorBhtb4763002 from "./modelos/radiador-bhtb4763002.glb?url";
import radiadorBhtd5292 from "./modelos/radiador-bhtd5292.glb?url";

const millimetres = (value) => String(Math.round(value * 100) / 100).replace(".", ",");

// Everything the Blender build leaves in a product folder. The core size comes from a manifest
// written after measuring the model; parts without published measurements have no drawing.
function builtInBlender({ folder, model, sku, size, photoAlt }) {
  const measures = size && `${size.map(millimetres).join(" × ")} mm`;
  return {
    model,
    cover: `${folder}/render-tarjeta.webp`,
    render: `${folder}/render.webp`,
    measures,
    drawing: measures && {
      src: `${folder}/medidas.webp`,
      thumb: `${folder}/medidas-mini.webp`,
      alt: `Vista frontal del repuesto ${sku} con el núcleo acotado: ${measures} (ancho × alto × espesor)`,
    },
    photos: [{ src: `${folder}/foto.webp`, thumb: `${folder}/foto-mini.webp`, alt: photoAlt, label: "Foto del repuesto" }],
  };
}

// A radiator with its own model (see blender/radiadores.py).
function catalogRadiator(name, model, photoAlt) {
  const { sku, nucleo_mm: size } = medidas[name];
  return builtInBlender({ folder: `/productos/${sku.toLowerCase()}`, model, sku, size, photoAlt });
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

const code = (sku) => String(sku || "").trim().toUpperCase();

// The rest of the catalog, built from blender/fichas.py. The manifest is keyed by product id,
// which names the folder, and matched here by part code like the entries above.
const FOLDER_BY_SKU = new Map(Object.entries(catalogo).map(([id, part]) => [code(part.sku), { id, ...part }]));

// Parts that the home page lets you turn around, in order: one per kind of product.
export const FEATURED_3D_SKUS = ["BHTB4763002", "BHTD5292", "2591777C91", "MOD1E5864", "A0021888001"];

// The photo each product had when its model was built. Any other image was uploaded later by the store.
const CATALOG_PHOTO = "/assets/original/products/";

function mediaFor(product) {
  const sku = code(product.sku);
  if (MEDIA_BY_SKU[sku]) return MEDIA_BY_SKU[sku];
  const part = FOLDER_BY_SKU.get(sku);
  if (!part) return null;
  const folder = `/productos/${part.id}`;
  return builtInBlender({ folder, model: `${folder}/modelo.glb`, sku: part.sku, size: part.nucleo_mm, photoAlt: `Foto de ${product.name}` });
}

export function withMedia(product) {
  const media = mediaFor(product);
  if (!media) return product;
  const { image } = product;
  if (!image || image.includes(CATALOG_PHOTO)) return { ...product, image: media.cover, media };
  const uploaded = { src: image, thumb: image, alt: `Foto de ${product.name}`, label: "Foto del repuesto" };
  return { ...product, media: { ...media, photos: [uploaded] } };
}
