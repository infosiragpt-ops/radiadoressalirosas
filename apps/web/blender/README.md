# Modelos 3D (Blender)

Los modelos de la web se generan con Blender desde estos scripts; no hay archivos `.blend`
que mantener a mano. Cada pieza se construye con medidas reales, se exporta como GLB y se
comprime con Meshopt.

| Modelo | Dónde se usa |
| --- | --- |
| `radiador-bhtb4763002` | Portada, bloque "Modelo 3D interactivo" del inicio y ficha del producto |
| `radiador-21146403`, `radiador-81061016515`, `radiador-bhtd5292`, `radiador-3a058080003` | Ficha y tarjeta de cada producto, y selector del bloque 3D del inicio |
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

Las imágenes de cada producto (render de estudio para la ficha y la tarjeta, plano frontal
acotado y copia optimizada de la foto del catálogo) salen de:

```bash
python render_producto.py                    # todos
python render_producto.py radiador-bhtd5292  # uno solo
```

## Medidas

Los radiadores de `CATALOGO` (en `radiadores.py`) se arman con `radiador_plastico`. El núcleo mide
exactamente lo que dice el nombre del producto en el catálogo (ancho × alto × espesor) y se exporta
como un objeto aparte llamado `nucleo`:

- `construir.py` mide ese objeto y se detiene si se aparta más de 0,01 mm del catálogo; lo medido
  queda en `../src/modelos/medidas.json`, de donde la web toma las medidas que muestra.
- `npm test` vuelve a medir el `nucleo` dentro de cada GLB ya comprimido (tolerancia de 0,05 mm) y
  comprueba que el texto de medidas coincida con el nombre del producto en `data/catalog.json`.

Lo exacto es el núcleo. Tanques, tomas, tapones, racores y soportes siguen la foto de cada repuesto y
sus cotas son estimadas; la cantidad de tubos también sale de contar los de la foto.

## Convenciones

- Unidades en metros. En Blender, X es el ancho, −Y el frente y Z la altura; el GLB queda con el
  frente hacia +Z y la altura en +Y.
- En los vehículos, cada eje es un objeto `rueda_N` con el origen en el centro del eje: la portada
  los hace girar por ese nombre. Los vacíos `luz_*` marcan dónde van los destellos de faros y pilotos.
- Los materiales se comparten por nombre (`lib.material`); `vidrio` se atenúa en la portada.

## Añadir un producto con modelo 3D

Para un radiador de núcleo de aluminio y tanques plásticos:

1. Añade su entrada a `CATALOGO` en `radiadores.py`: código, texto de medidas tal como figura en el
   catálogo, medidas del núcleo en metros, sentido de los tubos (`vertical` o `cruzado`), cantidad de
   tubos y las piezas de cada tanque (tomas, tapones, racores de aceite, ojales, bloques) según la foto.
2. `python construir.py <nombre> --vista` y compara la vista previa con la foto.
3. `python render_producto.py <nombre>` para sus imágenes.
4. Declara el producto en `../src/productMedia.js` con `catalogRadiator`.

Para otra clase de pieza, escribe su función en `radiadores.py`, regístrala en `MODELOS` y declara a
mano el modelo, la imagen de estudio y las fotos en `productMedia.js`. Las fotos van en
`../public/productos/<código>/`, con una miniatura de unos 360 px (`*-mini.webp`) por cada una.
