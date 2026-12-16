[English](README.md) | [Español](README.es.md)

# DriveRip

Herramienta ligera para Windows que permite descargar para uso offline vídeos de Google Drive a los que ya tienes acceso desde tu navegador, sin modificar el proxy del sistema ni instalar certificados SSL.

## Características

- **Modo individual o por lotes**: descarga un solo vídeo o un listado completo de enlaces (pegados en consola o desde un archivo `.txt`) en una misma sesión del navegador.
- **Sin proxy del sistema**: captura los flujos directamente desde tu propio Chrome/Edge mediante CDP, evitando cortes de internet o errores de certificados.
- **Descarga rápida en paralelo**: descarga los flujos en bloques concurrentes con reintentos automáticos e indicador de velocidad (`MB/s`).
- **Sesión persistente**: guarda un perfil local en `perfil_chrome/` para no tener que iniciar sesión cada vez.
- **Unión automática con FFmpeg**: combina vídeo y audio sin recodificar (`-c copy`) con respaldo automático a AAC si el contenedor MP4 lo requiere.
- **Bilingüe (Español / Inglés)**: elige el idioma en el instalador o usa `--lang es` / `--lang en` (detecta automáticamente el idioma de Windows si se omite).
- **Instalador autocontenido**: un único archivo `DriveRip.bat` instala dependencias y genera el script y el lanzador.

## Requisitos

- Windows 10 / 11
- [Python 3](https://www.python.org/downloads/) (con el lanzador `py` disponible en consola)
- Google Chrome o Microsoft Edge
- [FFmpeg](https://ffmpeg.org/) en el `PATH` (puedes instalarlo con `winget install Gyan.FFmpeg`)

## Instalación y uso

1. Descarga `DriveRip.bat` en una carpeta vacía y ejecútalo con doble clic.
   - Elige el idioma (`English` o `Español`).
   - Instalará `playwright` y `requests`, y generará `auto_drive.py` e `Iniciar_DriveRip.bat`.
2. Ejecuta **`Iniciar_DriveRip.bat`** y elige el modo:
   - **`[1]` Un solo vídeo**: escribe el nombre, pega el enlace de Drive (o pulsa Enter para abrir `drive.google.com`) y dale al **Play** unos segundos.
   - **`[2]` Listado de enlaces (varios vídeos)**: pega los enlaces uno por línea (pulsa Enter en una línea vacía para empezar) **o** escribe/arrastra un archivo `.txt` (ej. `enlaces.txt`).
     - También puedes lanzarlo por consola: `py auto_drive.py --list enlaces.txt`
     - Formato opcional con nombre personalizado por línea (si se omite, toma automáticamente el título del vídeo en Drive):
       ```text
       # Las líneas que empiezan por # se ignoran
       https://drive.google.com/file/d/ID_VIDEO_1/view
       Tema 02 | https://drive.google.com/file/d/ID_VIDEO_2/view
       ```

## Aviso legal

Este proyecto se ofrece únicamente con fines educativos y de respaldo personal de contenidos propios o para los que cuentes con autorización expresa. El usuario es el único responsable de respetar los derechos de autor, las licencias y los Términos de Servicio de las plataformas utilizadas. No redistribuyas contenido protegido sin permiso de su titular.

## Licencia

Distribuido bajo licencia [MIT](LICENSE).
