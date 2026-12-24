# Modelos 3D (Blender)

Los modelos de la web se generan con Blender desde estos scripts; no hay archivos `.blend`
que mantener a mano. Cada pieza se construye con medidas reales, se exporta como GLB y se
comprime con Meshopt.

| Modelo | Dónde se usa |
| --- | --- |
| `radiador-bhtb4763002` | Portada, bloque "Modelo 3D interactivo" del inicio y ficha del producto |
| `radiador-21146403`, `radiador-81061016515`, `radiador-bhtd5292`, `radiador-3a058080003` | Ficha y tarjeta de cada producto, y bloque 3D del inicio |
| Los otros 181 productos del catálogo (`../public/productos/<id>/modelo.glb`) | Ficha y tarjeta de cada producto |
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

## El catálogo completo

Cada producto se arma desde su ficha en `fichas.py`, que describe la foto del repuesto en un lenguaje
corto: hacia dónde corren los tubos, el perfil de cada tanque, sus tomas, tapones y soportes. Las
medidas no se escriben ahí: `medidas.py` las lee del nombre del producto en `data/catalog.json`.

```bash
python catalogo3d.py                     # los 181: modelo, renders, plano y foto
python catalogo3d.py 5733 5742           # solo esos
python catalogo3d.py --parte 1/4 --hilos 1   # un cuarto, para repartirlo en varios procesos
python catalogo3d.py --solo modelos      # sin volver a fotografiar
```

| Archivo | Qué hace |
| --- | --- |
| `fichas.py` | La descripción de cada producto |
| `medidas.py` | Lee y convierte las cotas del catálogo; `CORRECCIONES` anota las que no pueden ser literales |
| `nucleos.py` | Núcleos de aletas y tubos, tapas, orejas y colores |
| `productos.py` | Radiadores e intercoolers |
| `enfriadores.py` | Condensadores, enfriadores de placas, carcasas y piezas únicas |
| `sdf.py` | Campos de distancia: con ellos se funden tanques, tomas y nervios en una sola pieza |

Lo medido de cada núcleo queda en `../src/modelos/catalogo.json`, que es lo que lee la web. Un producto
sin medidas publicadas no tiene plano acotado y su tamaño es estimado.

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

## Vehículos

`camion.py` modela el camión de la portada: la carrocería sale de un campo de distancias (`sdf.py`), y
`vehiculos.py` hornea en los vértices la sombra que las piezas se hacen entre sí, así que la web no
carga texturas. Los teléfonos reciben `camion-convencional-movil`, el mismo modelo con la mitad de los
triángulos, que `construir.py` saca del grande. Los demás vehículos están en `vehiculos.py`.

## Convenciones

- Unidades en metros. En Blender, X es el ancho, −Y el frente y Z la altura; el GLB queda con el
  frente hacia +Z y la altura en +Y.
- En los vehículos, cada eje es un objeto `rueda_N` con el origen en el centro del eje: la portada
  los hace girar por ese nombre. Los vacíos `luz_*` marcan dónde van los destellos de faros y pilotos.
- Los materiales se comparten por nombre (`lib.material`); `vidrio` se atenúa en la portada.

## Añadir un producto con modelo 3D

1. Añade su ficha en `fichas.py` con el id del catálogo, mirando la foto (la cabecera del archivo
   explica el lenguaje).
2. `python catalogo3d.py <id>` y compara `render.webp` con `foto.webp`.
3. `npm test` comprueba que el producto existe, que tiene sus imágenes y que el núcleo mide lo publicado.

La web lo recoge sola a través de `catalogo.json`. Si el producto necesita un modelo propio, escribe su
función en `radiadores.py`, regístrala en `MODELOS` y declara el modelo y las fotos en
`../src/productMedia.js`, como BHTB4763002.
