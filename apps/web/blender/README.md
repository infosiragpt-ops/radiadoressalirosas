# Modelos 3D (Blender)

Los modelos de la web se generan con Blender desde estos scripts; no hay archivos `.blend`
que mantener a mano. Cada pieza se construye con medidas reales, se exporta como GLB y se
comprime con Meshopt.

| Modelo | Dónde se usa |
| --- | --- |
| `radiador-bhtb4763002` | Portada, bloque "Modelo 3D interactivo" del inicio y ficha del producto |
| `intercooler`, `radiador-flujo-cruzado` | Portada |
| `camion-convencional`, `camion-cabina-avanzada`, `bus-interprovincial` | Portada (carretera) |

Los vehículos son genéricos, sin emblemas de fabricante; el furgón lleva el rótulo de Radiadores Clau.

## Regenerar

Hace falta Python 3.13 y, para comprimir, Node (usa `npx`).

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
```

```bash
python construir.py
```

Eso reescribe `../src/modelos/*.glb`. Con un nombre se genera solo ese modelo, y con
`--vista` se guarda además una vista previa de Cycles en `vistas/`:

```bash
python construir.py camion-convencional --vista
```

La imagen de estudio del radiador (ficha y tarjeta del catálogo) sale de:

```bash
python render_producto.py
```

## Convenciones

- Unidades en metros. En Blender, X es el ancho, −Y el frente y Z la altura; el GLB queda con el
  frente hacia +Z y la altura en +Y.
- En los vehículos, cada eje es un objeto `rueda_N` con el origen en el centro del eje: la portada
  los hace girar por ese nombre. Los vacíos `luz_*` marcan dónde van los destellos de faros y pilotos.
- Los materiales se comparten por nombre (`lib.material`); `vidrio` se atenúa en la portada.

## Añadir un producto con modelo 3D

1. Escribe su función en `radiadores.py` y regístrala en `MODELOS`.
2. `python construir.py <nombre>` y revisa la vista previa.
3. Declara el modelo, la imagen de estudio y las fotos en `../src/productMedia.js`, con el código del
   producto como clave. Las fotos van en `../public/productos/<código>/`, con una miniatura de unos
   360 px (`*-mini.webp`) por cada una.
