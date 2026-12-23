import { useEffect, useRef, useState } from "react";

const prefersReducedMotion = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

/** Mounts a three.js scene in a container. The 3D code loads on demand, apart from the catalog. */
function useScene(create, dependency) {
  const holder = useRef(null);
  const [status, setStatus] = useState("loading");

  useEffect(() => {
    const controller = new AbortController();
    let scene = null;
    setStatus("loading");
    create(holder.current, { signal: controller.signal, reducedMotion: prefersReducedMotion() })
      .then((created) => {
        if (!created) return;
        if (controller.signal.aborted) {
          created.dispose();
          return;
        }
        scene = created;
        setStatus("ready");
      })
      .catch(() => {
        if (!controller.signal.aborted) setStatus("unavailable");
      });
    return () => {
      controller.abort();
      scene?.dispose();
    };
  }, [dependency]);

  return [holder, status];
}

const createHero = (container, options) =>
  import("./three/portada.js").then(({ createHero: create }) => create(container, options));

export function HeroScene() {
  const [holder, status] = useScene(createHero, "hero");
  return <div ref={holder} className={`hero-3d is-${status}`} aria-hidden="true" />;
}

export function ModelViewer({ url, label, onStatus }) {
  const [holder, status] = useScene(
    (container, options) => import("./three/visor.js").then(({ createViewer }) => createViewer(container, url, options)),
    url,
  );

  useEffect(() => {
    onStatus?.(status);
  }, [status]);

  return (
    <div className={`model-viewer is-${status}`}>
      <div
        ref={holder}
        className="model-viewer-stage"
        role="img"
        tabIndex={status === "ready" ? 0 : -1}
        aria-label={`${label}. Modelo 3D: arrastra o usa las flechas del teclado para girarlo.`}
      />
      {status === "loading" && <p className="model-viewer-note" role="status">Cargando modelo 3D…</p>}
      {status === "ready" && (
        <p className="model-viewer-hint" aria-hidden="true">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
            <path d="M3 12a9 4 0 0 0 9 4 9 4 0 0 0 9-4" />
            <path d="m18 13 3-1 0 3" />
            <path d="M12 4v8" />
          </svg>
          Arrastra para girar
        </p>
      )}
    </div>
  );
}
