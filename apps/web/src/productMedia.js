import radiadorBhtb4763002 from "./modelos/radiador-bhtb4763002.glb?url";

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
};

export const FEATURED_3D_SKU = "BHTB4763002";

export function withMedia(product) {
  const media = MEDIA_BY_SKU[String(product.sku || "").trim().toUpperCase()];
  return media ? { ...product, image: media.cover, media } : product;
}
