# Publicaciones en Hostinger

La web de producción se sirve desde el volumen `radiadores-clau_release` del VPS. Cada archivo
`publicar-*.yaml` es una tarea de Docker Compose de un solo uso que actualiza la interfaz en ese
volumen sin tocar la base de datos, las imágenes del inventario ni la API.

| Tarea | Qué publica |
| --- | --- |
| `publicar-catalogo-movil.yaml` | Catálogo móvil por tipo de producto |
| `publicar-inicio-3d.yaml` | Inicio con escena 3D, ficha con modelo 3D y menú "Productos" |
| `publicar-radiadores-a-medida.yaml` | Cuatro radiadores modelados a medida, vista "Medidas" y selector 3D en el inicio |
| `publicar-catalogo-3d.yaml` | Camión nuevo, sonido y modelo 3D de todo el catálogo |

## Cómo se ejecuta

En el Administrador de Docker del VPS, cree un proyecto Compose a partir de la URL de la tarea en la
rama `main`, por ejemplo:

    https://raw.githubusercontent.com/infosiragpt-ops/radiadoressalirosas/main/deploy/hostinger/publicar-inicio-3d.yaml

El registro termina con el mensaje de publicación. La tarea se puede repetir: si la versión ya está
activa, lo indica y no cambia nada.

## Qué hace cada tarea

1. Comprueba que el servidor tenga la versión anterior esperada; si encuentra otra cosa, se detiene.
2. Descarga el paquete y verifica su suma SHA-256.
3. Copia los recursos nuevos, guarda el `index.html` anterior en el volumen `respaldo` y activa el
   nuevo al final, de modo que la web nunca queda a medias.

Para volver atrás, restaure `index-anterior.html` del volumen `respaldo` como `index.html`: los
recursos de la versión anterior siguen en el servidor.

## Cómo se arma un paquete

Con la versión ya compilada (`npm run build --workspace=apps/web`), el paquete lleva solo lo nuevo o
cambiado de `apps/web/dist/client`: `index.html`, los archivos de `assets/` generados por la
compilación y las carpetas o imágenes añadidas a `public/`. Se empaqueta de forma reproducible:

    tar --sort=name --owner=0 --group=0 --numeric-owner --mtime='2026-12-24 00:00:00Z' -czf paquete.tgz -C carpeta .

Cada tarea descarga su paquete de `paquetes/` y lleva dentro las sumas que verifica:
`inicio-3d-web.tgz` es el de `publicar-inicio-3d.yaml`; `radiadores-a-medida-web.tgz`, el de
`publicar-radiadores-a-medida.yaml`, y `catalogo-3d-web.tgz`, el de `publicar-catalogo-3d.yaml`. Este
último trae además `SUMAS`, la lista SHA-256 de cada archivo, que la tarea comprueba ya copiada en el
servidor antes de activar el `index.html`.
