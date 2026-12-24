import { useMemo, useRef, useState } from "react";
import { HeroScene, ModelViewer } from "./Model3D.jsx";
import { FEATURED_3D_SKU } from "./productMedia.js";
import { productFamilies } from "./productFamilies.js";
import { Icon, Link, ProductCard, SoundToggle, makeWhatsAppUrl } from "./shopUI.jsx";
import { playHorn, soundSupported } from "./sonido/sonido.js";

const byName = new Intl.Collator("es-PE", { sensitivity: "base" });

function HomeSearch({ navigate }) {
  const [query, setQuery] = useState("");
  return (
    <form
      className="home-search"
      role="search"
      onSubmit={(event) => {
        event.preventDefault();
        const term = query.trim();
        navigate(term ? `/store/?q=${encodeURIComponent(term)}` : "/store/");
      }}
    >
      <Icon name="search" size={21} />
      <label className="sr-only" htmlFor="home-query">Buscar producto, marca o código</label>
      <input
        id="home-query"
        type="search"
        enterKeyHint="search"
        autoComplete="off"
        maxLength={120}
        value={query}
        placeholder="Busca por marca, modelo o código"
        onChange={(event) => setQuery(event.target.value)}
      />
      <button type="submit">Buscar</button>
    </form>
  );
}

function Hero({ navigate }) {
  const scene = useRef(null);
  const honk = (options) => {
    playHorn(options);
    scene.current?.flash();
  };
  return (
    <section className="home-hero" aria-labelledby="home-title">
      <HeroScene ref={scene} onTruck={() => honk()} />
      <div className="home-hero-copy">
        <p className="home-kicker">Radiadores Clau S.A.C. · Lima, Perú</p>
        <h1 id="home-title">Radiadores para buses y camiones</h1>
        <p className="home-lead">
          Mantenimiento y venta de radiadores, intercoolers y enfriadores para transporte pesado.
        </p>
        <HomeSearch navigate={navigate} />
        <div className="home-actions">
          <Link to="/store/" navigate={navigate} className="home-button home-button-primary">
            Ver productos
            <Icon name="arrowRight" size={18} />
          </Link>
          <a href={makeWhatsAppUrl()} target="_blank" rel="noreferrer" className="home-button home-button-ghost">
            <Icon name="whatsapp" size={20} />
            Cotizar por WhatsApp
          </a>
        </div>
      </div>
      {soundSupported && (
        <div className="home-hero-sound">
          <SoundToggle withText />
          <button type="button" data-sound-control onClick={() => honk({ insist: true })}>
            <Icon name="horn" size={19} strokeWidth={2} />
            <span>Bocina</span>
          </button>
        </div>
      )}
    </section>
  );
}

function Families({ products, navigate }) {
  const families = useMemo(() => productFamilies.map((family) => {
    const members = products.filter((product) => product.familyId === family.id);
    return { ...family, count: members.length, photo: family.image || members.find((product) => product.image)?.image };
  }).filter((family) => family.photo).slice(0, 6), [products]);

  return (
    <section className="home-section" aria-labelledby="home-families">
      <div className="home-heading">
        <h2 id="home-families">Productos por tipo</h2>
        <Link to="/store/" navigate={navigate} className="home-more">
          Ver todos <Icon name="chevron" size={16} />
        </Link>
      </div>
      <div className="home-families">
        {families.map((family) => (
          <Link key={family.id} to={`/store/?tipo=${family.id}`} navigate={navigate} className="home-family">
            <span className="home-family-photo"><img src={family.photo} alt="" loading="lazy" /></span>
            <strong>{family.label}</strong>
            <small>{family.count ? `${family.count} ${family.count === 1 ? "producto" : "productos"}` : "Consultar"}</small>
          </Link>
        ))}
      </div>
    </section>
  );
}

function Featured3D({ products, navigate }) {
  const [status, setStatus] = useState("loading");
  const [sku, setSku] = useState(FEATURED_3D_SKU);
  // The featured radiator first, then every other part that has a 3D model.
  const models = useMemo(
    () => products.filter((item) => item.media?.model).sort((a, b) => (b.sku === FEATURED_3D_SKU) - (a.sku === FEATURED_3D_SKU)),
    [products],
  );
  const product = models.find((item) => item.sku === sku) || models[0];
  if (!product) return null;
  const [title] = product.name.split(" / ");
  const interactive = status !== "unavailable";
  return (
    <section className="home-section home-showcase" aria-labelledby="home-showcase-title">
      <div className="home-showcase-stage">
        {interactive ? (
          <ModelViewer url={product.media.model} label={title} onStatus={setStatus} />
        ) : (
          <img src={product.media.render} alt={title} loading="lazy" />
        )}
        {models.length > 1 && (
          <div className="home-showcase-picker" role="group" aria-label="Elegir modelo 3D">
            {models.map((item) => (
              <button
                key={item.sku}
                type="button"
                aria-pressed={item.sku === product.sku}
                aria-label={item.name.split(" / ")[0]}
                title={item.name.split(" / ")[0]}
                onClick={() => setSku(item.sku)}
              >
                <img src={item.media.cover} alt="" loading="lazy" />
              </button>
            ))}
          </div>
        )}
      </div>
      <div className="home-showcase-copy">
        <p className="home-eyebrow">{interactive ? "Modelo 3D interactivo" : "Modelo 3D"}</p>
        <h2 id="home-showcase-title">{title}</h2>
        <p>
          Gira el radiador para revisar tanques, tomas y soportes antes de cotizar. El modelo sigue las medidas y las
          fotos de la pieza real.
        </p>
        <dl className="home-specs">
          <div><dt>Marca</dt><dd>{product.brand}</dd></div>
          <div><dt>Código</dt><dd>{product.sku}</dd></div>
          {product.media.measures && <div><dt>Medidas</dt><dd>{product.media.measures}</dd></div>}
        </dl>
        <div className="home-actions">
          <Link to={`/producto/${product.slug}`} navigate={navigate} className="home-button home-button-primary">
            Ver ficha y fotos
            <Icon name="arrowRight" size={18} />
          </Link>
          <a href={makeWhatsAppUrl(product)} target="_blank" rel="noreferrer" className="home-button home-button-outline">
            <Icon name="whatsapp" size={20} />
            Cotizar
          </a>
        </div>
      </div>
    </section>
  );
}

export function HomePage({ products, navigate, onAdd }) {
  const featured = useMemo(() => {
    const picks = products.filter((product) => product.featured);
    return (picks.length ? picks : products).slice(0, 8);
  }, [products]);
  const brands = useMemo(
    () => [...new Set(products.map((product) => product.brand))].sort(byName.compare),
    [products],
  );

  return (
    <main className="home">
      <Hero navigate={navigate} />
      <div className="home-wrap">
        <Families products={products} navigate={navigate} />
        <Featured3D products={products} navigate={navigate} />
        {featured.length > 0 && (
          <section className="home-section" aria-labelledby="home-featured">
            <div className="home-heading">
              <h2 id="home-featured">Productos destacados</h2>
              <Link to="/store/?orden=destacados" navigate={navigate} className="home-more">
                Ver todos <Icon name="chevron" size={16} />
              </Link>
            </div>
            <div className="shop-grid">
              {featured.map((product) => (
                <ProductCard key={product.id} product={product} navigate={navigate} onAdd={onAdd} />
              ))}
            </div>
          </section>
        )}
        {brands.length > 0 && (
          <section className="home-section" aria-labelledby="home-brands">
            <div className="home-heading">
              <h2 id="home-brands">Marcas de vehículo</h2>
            </div>
            <div className="home-brands">
              {brands.map((brand) => (
                <Link key={brand} to={`/store/?marca=${encodeURIComponent(brand)}`} navigate={navigate}>
                  {brand}
                </Link>
              ))}
            </div>
          </section>
        )}
        <section className="home-contact" aria-labelledby="home-contact-title">
          <div>
            <h2 id="home-contact-title">¿No encuentras tu repuesto?</h2>
            <p>Envíanos la marca, el modelo, el año y el código de la pieza. Revisamos la compatibilidad antes de cotizar.</p>
          </div>
          <div className="home-actions">
            <a href={makeWhatsAppUrl()} target="_blank" rel="noreferrer" className="home-button home-button-primary">
              <Icon name="whatsapp" size={20} />
              Escribir por WhatsApp
            </a>
            <Link to="/contacto/" navigate={navigate} className="home-button home-button-ghost">
              Contacto y ubicación
            </Link>
          </div>
        </section>
      </div>
    </main>
  );
}
