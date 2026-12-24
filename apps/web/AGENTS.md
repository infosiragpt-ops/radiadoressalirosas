# Prototype Instructions

Run the local server yourself and open the preview in the browser available to this environment. Do not give the user server-start instructions when you can run it.

Before making substantial visual changes, use the Product Design plugin's `get-context` skill when the visual source is unclear or no longer matches the current goal. When the user gives durable prototype-specific design feedback, preferences, or decisions, record them in `AGENTS.md`.

When implementing from a selected generated mock, treat that image as the source of truth for layout, component anatomy, density, spacing, color, typography, visible content, and hierarchy.

Build app UI in `src/`. Keep `.openai/hosting.json`, `worker/index.js`, `scripts/prepare-sites-build.mjs`, and `tests/sites-worker.test.mjs` intact so the same local prototype can be handed to Sites. Before a Sites handoff, run `npm run build` and `npm run test:sites`; the build must leave `dist/client/index.html`, `dist/server/index.js`, and `dist/.openai/hosting.json`.

Design the storefront for phones first. The main navigation reads Inicio · Productos · Nosotros · Contacto. Inicio (`/`) opens with a moving 3D scene of radiators and trucks, then product types, the interactive 3D radiator, featured products and vehicle makes. The searchable catalog lives at `/store/` under the label "Productos"; organize items by product type and keep vehicle make as a separate filter. The primary families are Radiadores, Llantas, and Aceites.

3D models are generated with Blender from the scripts in `blender/` (see its README) and exported to `src/modelos/`; regenerate them there instead of editing the GLB files. Load three.js only through `src/Model3D.jsx` so it stays out of the catalog bundle, and keep a still image behind every 3D view for browsers without WebGL and for reduced motion. Every catalog product has its own model, studio render and photo in `public/productos/<id>/`, built from `blender/fichas.py`; five radiators have hand-written models declared in `src/productMedia.js`. Cores keep the exact size the catalog publishes: the Blender build measures it into `src/modelos/catalogo.json` and `medidas.json`, and `npm test` re-measures it inside each GLB, so never edit those sizes by hand.

Sound is part of the experience and is synthesized in `src/sonido/` (no audio files). Browsers only allow it after the visitor's first gesture: nothing may play before that, every sound must respect the mute button and the remembered choice, and it stays off in `/admin` and, unless the visitor turns it on, with reduced motion.
