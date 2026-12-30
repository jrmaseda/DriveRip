import argparse
import ctypes
import os
import re
import shutil
import socket
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse

import requests
from requests.adapters import HTTPAdapter
from playwright.sync_api import sync_playwright

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROFILE_DIR = os.path.join(BASE_DIR, "perfil_chrome")
CHUNK_SIZE = 8 * 1024 * 1024  # 8 MB per chunk
MAX_WORKERS = 6

TEXTOS = {
    "es": {
        "banner": "=== DRIVERIP - DESCARGADOR DE GOOGLE DRIVE ===",
        "err_ffmpeg": "No se encontro 'ffmpeg' en el sistema. Instalalo con: winget install Gyan.FFmpeg",
        "err_browser": "No se encontro Google Chrome ni Microsoft Edge instalado.",
        "err_cdp": "No se pudo conectar con el navegador. Cierra otras instancias e intentalo de nuevo.",
        "err_closed": "Se cerro el navegador antes de detectar el video y el audio.",
        "err_chunk": "Bloque incompleto ({got}/{exp} bytes)",
        "err_chunk_fail": "Fallo descargando bloque {start}-{end}: {err}",
        "mode_prompt": "\nElige modo:\n  [1] Un solo video\n  [2] Listado de enlaces (varios videos)\n> ",
        "prompt_name": "\n1. Nombre del video final (por defecto 'video_drive'):\n> ",
        "prompt_url": "\n2. Pega el enlace del video de Drive (o pulsa Enter para abrir Google Drive):\n> ",
        "batch_prompt": (
            "\nPega la ruta de un archivo .txt (ej. enlaces.txt) o pega los enlaces uno por linea.\n"
            "Formato opcional con nombre:  Mi Clase 1 | https://drive.google.com/...\n"
            "Cuando termines, pulsa Enter en una linea vacia:\n"
        ),
        "batch_loaded_file": "[INFO] Cargados {count} enlaces desde: {path}",
        "batch_empty": "No se introdujo ningun enlace valido.",
        "batch_item": "\n================ [{idx}/{total}] {label} ================",
        "batch_item_err": "[ERROR] No se pudo descargar el enlace {idx} ({url}): {err}",
        "batch_summary": "\n=== RESUMEN: {ok}/{total} videos descargados correctamente ===",
        "batch_failed_list": "Enlaces fallidos:",
        "opening_browser": "\n[INFO] Abriendo navegador seguro (sin tocar el proxy de Windows)...",
        "navigating": "[INFO] Abriendo enlace en el navegador...",
        "video_detected": "\n[+] Flujo de VIDEO detectado.",
        "audio_detected": "\n[+] Flujo de AUDIO detectado.",
        "instructions_1": "\n>>> En la ventana del navegador:",
        "instructions_2": "    1. Inicia sesion en Google Drive (solo hace falta la primera vez).",
        "instructions_3": "    2. Abre el video y dale al PLAY unos segundos.",
        "instructions_4": "    3. Espera aqui; en cuanto se detecten video y audio, empezara la descarga.",
        "batch_wait": ">>> Si el video no empieza solo, dale al PLAY unos segundos en el navegador...",
        "downloading_simple": "\nDescargando {name}...",
        "downloading_parallel": "\nDescargando {name} ({mb:.1f} MB en {workers} conexiones paralelas)...",
        "progress_total": "\rProgreso: {done:.1f} / {total:.1f} MB ({pct:.1f}%) - {speed:.1f} MB/s   ",
        "progress_unknown": "\rProgreso: {done:.1f} MB - {speed:.1f} MB/s   ",
        "completed": "\nCompletado.",
        "merging": "\nUniendo video y audio con FFmpeg...",
        "merging_aac": "[INFO] Reempaquetando audio a AAC para compatibilidad con MP4...",
        "done": "\n[LISTO] Guardado como: {path}",
        "cancelled": "\n[CANCELADO] Proceso detenido por el usuario.",
        "error": "\n[ERROR]: {err}",
        "press_enter": "\nPulsa Enter para cerrar...",
    },
    "en": {
        "banner": "=== DRIVERIP - GOOGLE DRIVE VIDEO DOWNLOADER ===",
        "err_ffmpeg": "'ffmpeg' was not found on your system. Install it with: winget install Gyan.FFmpeg",
        "err_browser": "Neither Google Chrome nor Microsoft Edge was found on this system.",
        "err_cdp": "Could not connect to the browser. Close other instances and try again.",
        "err_closed": "Browser was closed before both video and audio streams were detected.",
        "err_chunk": "Incomplete chunk ({got}/{exp} bytes)",
        "err_chunk_fail": "Failed downloading chunk {start}-{end}: {err}",
        "mode_prompt": "\nSelect mode:\n  [1] Single video\n  [2] List of links (batch download)\n> ",
        "prompt_name": "\n1. Output video filename (default 'video_drive'):\n> ",
        "prompt_url": "\n2. Paste the Google Drive video link (or press Enter to open Google Drive):\n> ",
        "batch_prompt": (
            "\nPaste a .txt file path (e.g. links.txt) or paste links one per line.\n"
            "Optional custom name format:  My Video 1 | https://drive.google.com/...\n"
            "Press Enter on an empty line when done:\n"
        ),
        "batch_loaded_file": "[INFO] Loaded {count} links from: {path}",
        "batch_empty": "No valid links were provided.",
        "batch_item": "\n================ [{idx}/{total}] {label} ================",
        "batch_item_err": "[ERROR] Failed to download link {idx} ({url}): {err}",
        "batch_summary": "\n=== SUMMARY: {ok}/{total} videos downloaded successfully ===",
        "batch_failed_list": "Failed links:",
        "opening_browser": "\n[INFO] Launching browser (Windows system proxy is NOT modified)...",
        "navigating": "[INFO] Opening link in browser...",
        "video_detected": "\n[+] VIDEO stream detected.",
        "audio_detected": "\n[+] AUDIO stream detected.",
        "instructions_1": "\n>>> In the browser window:",
        "instructions_2": "    1. Sign in to Google Drive (only required the first time).",
        "instructions_3": "    2. Open the video and press PLAY for a few seconds.",
        "instructions_4": "    3. Wait here; once video and audio are detected, the download will start automatically.",
        "batch_wait": ">>> If playback does not start automatically, press PLAY for a few seconds in the browser...",
        "downloading_simple": "\nDownloading {name}...",
        "downloading_parallel": "\nDownloading {name} ({mb:.1f} MB across {workers} parallel connections)...",
        "progress_total": "\rProgress: {done:.1f} / {total:.1f} MB ({pct:.1f}%) - {speed:.1f} MB/s   ",
        "progress_unknown": "\rProgress: {done:.1f} MB - {speed:.1f} MB/s   ",
        "completed": "\nCompleted.",
        "merging": "\nMerging video and audio with FFmpeg...",
        "merging_aac": "[INFO] Re-encoding audio to AAC for MP4 compatibility...",
        "done": "\n[DONE] Saved to: {path}",
        "cancelled": "\n[CANCELLED] Process stopped by user.",
        "error": "\n[ERROR]: {err}",
        "press_enter": "\nPress Enter to close...",
    },
}

LANG = "en"


def detectar_idioma_sistema():
    try:
        lang_id = ctypes.windll.kernel32.GetUserDefaultUILanguage()
        # Primary language ID 0x0A is Spanish
        if (lang_id & 0x3FF) == 0x0A:
            return "es"
    except Exception:
        pass
    return "en"


def t(clave, **kwargs):
    texto = TEXTOS.get(LANG, TEXTOS["en"])[clave]
    return texto.format(**kwargs) if kwargs else texto


def buscar_navegador():
    """Finds installed Google Chrome or Microsoft Edge on Windows."""
    candidatos = [
        os.path.join(os.environ.get("PROGRAMFILES", ""), "Google", "Chrome", "Application", "chrome.exe"),
        os.path.join(os.environ.get("PROGRAMFILES(X86)", ""), "Google", "Chrome", "Application", "chrome.exe"),
        os.path.join(os.environ.get("LOCALAPPDATA", ""), "Google", "Chrome", "Application", "chrome.exe"),
        os.path.join(os.environ.get("PROGRAMFILES", ""), "Microsoft", "Edge", "Application", "msedge.exe"),
        os.path.join(os.environ.get("PROGRAMFILES(X86)", ""), "Microsoft", "Edge", "Application", "msedge.exe"),
    ]
    for ruta in candidatos:
        if ruta and os.path.isfile(ruta):
            return ruta
    for binario in ("chrome", "msedge"):
        encontrado = shutil.which(binario)
        if encontrado:
            return encontrado
    return None


def puerto_libre():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def sanitizar_nombre(nombre, defecto="video_drive"):
    nombre = (nombre or "").strip()
    nombre = re.sub(r"\s*-\s*Google Drive\s*$", "", nombre, flags=re.IGNORECASE).strip()
    nombre = re.sub(r'[<>:"/\\|?*]+', "_", nombre)
    nombre = nombre.strip(" .")
    if not nombre:
        nombre = defecto
    if not nombre.lower().endswith(".mp4"):
        nombre += ".mp4"
    return nombre


def ruta_unica(directorio, nombre_archivo):
    base, ext = os.path.splitext(nombre_archivo)
    candidato = os.path.join(directorio, nombre_archivo)
    contador = 2
    while os.path.exists(candidato):
        candidato = os.path.join(directorio, f"{base}_{contador}{ext}")
        contador += 1
    return candidato


def parsear_linea_enlace(linea):
    """
    Parses a line containing a Drive/HTTP link in any common format:
      - 'https://...'
      - 'Custom Name | https://...'
      - '* **Label:** [Video Title](https://...)' (Markdown / chat copy-paste)
      - 'Label: https://...'
    Returns (custom_name_or_None, url) or None.
    """
    linea = linea.strip()
    if not linea or linea.startswith("#"):
        return None

    # 1. Explicit 'Name | URL'
    if "|" in linea:
        izq, der = linea.split("|", 1)
        izq, der = izq.strip(), der.strip()
        m_url = re.search(r"https?://[^\s)\]>\"']+", der)
        if m_url:
            return (izq or None, m_url.group(0))

    # 2. Markdown link: [Title](https://...) or @[Title](https://...)
    m_md = re.search(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", linea)
    if m_md:
        titulo = m_md.group(1).strip()
        url = m_md.group(2).strip()
        return (titulo or None, url)

    # 3. Any URL embedded in the line
    m_any = re.search(r"https?://[^\s)\]>\"']+", linea)
    if m_any:
        url = m_any.group(0).rstrip(".,;")
        prefijo = linea[: m_any.start()].strip(" \t-*•:()")
        prefijo = re.sub(r"[*_`]+", "", prefijo).strip(" :-")
        return (prefijo or None, url)

    return None


def parsear_lista_lineas(lineas):
    items = []
    vistos = set()
    for linea in lineas:
        parsed = parsear_linea_enlace(linea)
        if parsed and parsed[1] not in vistos:
            vistos.add(parsed[1])
            items.append(parsed)
    return items


def resolver_archivo_lista(texto):
    candidato = texto.strip().strip('"').strip("'")
    if not candidato:
        return None
    if os.path.isfile(candidato):
        return candidato
    en_base = os.path.join(BASE_DIR, candidato)
    if os.path.isfile(en_base):
        return en_base
    return None


def pedir_listado_enlaces():
    print(t("batch_prompt"), end="")
    primera = input("> ").strip()
    if not primera:
        return []

    ruta_txt = resolver_archivo_lista(primera)
    if ruta_txt:
        with open(ruta_txt, "r", encoding="utf-8-sig") as f:
            items = parsear_lista_lineas(f.readlines())
        print(t("batch_loaded_file", count=len(items), path=ruta_txt))
        return items

    lineas = [primera]
    while True:
        siguiente = input("> ").strip()
        if not siguiente:
            break
        lineas.append(siguiente)
    return parsear_lista_lineas(lineas)


def preparar_url(url_sucia):
    """Strips streaming query params and returns (base_url_without_range, clen_or_None)."""
    parsed = urlparse(url_sucia)
    params = parse_qs(parsed.query)
    for clave in (
        "range",
        "rn",
        "rbuf",
        "ump",
        "srfvp",
        "alr",
        "redirect_counter",
        "cms_redirect",
    ):
        params.pop(clave, None)

    clen_raw = params.get("clen", [None])[0]
    clen = int(clen_raw) if clen_raw and str(clen_raw).isdigit() else None
    url_base = urlunparse(parsed._replace(query=urlencode(params, doseq=True)))
    return url_base, clen


def url_con_rango(url_base, inicio, fin):
    sep = "&" if "?" in url_base else "?"
    return f"{url_base}{sep}range={inicio}-{fin}"


def extraer_drive_id(url):
    """Extracts the Google Drive file ID from a Drive URL, or None if not a direct file URL."""
    m = re.search(r"/file/d/([a-zA-Z0-9_-]+)", url)
    if m:
        return m.group(1)
    qs = parse_qs(urlparse(url).query)
    if "id" in qs and qs["id"]:
        return qs["id"][0]
    return None


def formatear_cookies(lista_cookies):
    vistos = {}
    for c in lista_cookies:
        if c.get("name"):
            vistos[c["name"]] = c["value"]
    return "; ".join(f"{k}={v}" for k, v in vistos.items())


def crear_sesion(cookies_str, ua, referer):
    sesion = requests.Session()
    adaptador = HTTPAdapter(pool_connections=MAX_WORKERS * 2, pool_maxsize=MAX_WORKERS * 2)
    sesion.mount("http://", adaptador)
    sesion.mount("https://", adaptador)
    headers = {
        "User-Agent": ua or "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Referer": referer or "https://drive.google.com/",
        "Origin": "https://drive.google.com",
    }
    if cookies_str:
        headers["Cookie"] = cookies_str
    sesion.headers.update(headers)
    return sesion


def descargar_simple(sesion, url, archivo_salida):
    inicio_t = time.monotonic()
    with sesion.get(url, stream=True, timeout=60) as r:
        r.raise_for_status()
        total = int(r.headers.get("content-length", 0))
        desc = 0
        with open(archivo_salida, "wb") as f:
            for chunk in r.iter_content(chunk_size=262144):
                if chunk:
                    f.write(chunk)
                    desc += len(chunk)
                    vel = (desc / 1048576) / max(time.monotonic() - inicio_t, 0.01)
                    if total:
                        pct = desc / total * 100
                        print(
                            t("progress_total", done=desc / 1048576, total=total / 1048576, pct=pct, speed=vel),
                            end="",
                            flush=True,
                        )
                    else:
                        print(
                            t("progress_unknown", done=desc / 1048576, speed=vel),
                            end="",
                            flush=True,
                        )


def descargar(url_sucia, archivo_salida, cookies_str, ua, referer):
    url_base, clen = preparar_url(url_sucia)
    nombre_mostrar = os.path.basename(archivo_salida)
    sesion = crear_sesion(cookies_str, ua, referer)

    try:
        if not clen or clen <= CHUNK_SIZE:
            print(t("downloading_simple", name=nombre_mostrar))
            url_final = url_con_rango(url_base, 0, clen - 1) if clen else url_base
            descargar_simple(sesion, url_final, archivo_salida)
            print(t("completed"))
            return

        rangos = []
        pos = 0
        while pos < clen:
            fin = min(pos + CHUNK_SIZE - 1, clen - 1)
            rangos.append((pos, fin))
            pos = fin + 1

        workers = min(MAX_WORKERS, len(rangos))
        print(t("downloading_parallel", name=nombre_mostrar, mb=clen / 1048576, workers=workers))

        lock_archivo = threading.Lock()
        lock_progreso = threading.Lock()
        descargado = [0]
        inicio_t = time.monotonic()

        with open(archivo_salida, "wb") as f:
            f.truncate(clen)

            def bajar_bloque(inicio, fin):
                esperado = fin - inicio + 1
                url_bloque = url_con_rango(url_base, inicio, fin)
                ultimo_error = None

                for intento in range(1, 5):
                    recibido_intento = 0
                    partes = []
                    try:
                        with sesion.get(url_bloque, stream=True, timeout=60) as r:
                            r.raise_for_status()
                            for trozo in r.iter_content(chunk_size=262144):
                                if trozo:
                                    partes.append(trozo)
                                    n = len(trozo)
                                    recibido_intento += n
                                    with lock_progreso:
                                        descargado[0] += n
                                        vel = (descargado[0] / 1048576) / max(time.monotonic() - inicio_t, 0.01)
                                        pct = min(descargado[0] / clen * 100, 100.0)
                                        print(
                                            t(
                                                "progress_total",
                                                done=descargado[0] / 1048576,
                                                total=clen / 1048576,
                                                pct=pct,
                                                speed=vel,
                                            ),
                                            end="",
                                            flush=True,
                                        )
                        datos = b"".join(partes)
                        if len(datos) != esperado:
                            raise IOError(t("err_chunk", got=len(datos), exp=esperado))
                        with lock_archivo:
                            f.seek(inicio)
                            f.write(datos)
                        return
                    except Exception as e:
                        ultimo_error = e
                        if recibido_intento:
                            with lock_progreso:
                                descargado[0] = max(0, descargado[0] - recibido_intento)
                        if intento < 4:
                            time.sleep(min(2 ** (intento - 1), 5))
                raise RuntimeError(t("err_chunk_fail", start=inicio, end=fin, err=ultimo_error))

            with ThreadPoolExecutor(max_workers=workers) as pool:
                futuros = [pool.submit(bajar_bloque, ini, fin) for ini, fin in rangos]
                for fut in as_completed(futuros):
                    fut.result()

        print(t("completed"))
    finally:
        sesion.close()


def esperar_puerto(puerto, timeout=15):
    limite = time.time() + timeout
    while time.time() < limite:
        try:
            with socket.create_connection(("127.0.0.1", puerto), timeout=0.5):
                return True
        except OSError:
            time.sleep(0.25)
    return False


def unir_con_ffmpeg(ruta_video, ruta_audio, ruta_salida):
    print(t("merging"))
    cmd_copy = [
        "ffmpeg",
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        ruta_video,
        "-i",
        ruta_audio,
        "-c",
        "copy",
        ruta_salida,
    ]
    res = subprocess.run(cmd_copy)
    if res.returncode == 0:
        return

    print(t("merging_aac"))
    cmd_aac = [
        "ffmpeg",
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        ruta_video,
        "-i",
        ruta_audio,
        "-c:v",
        "copy",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        ruta_salida,
    ]
    subprocess.run(cmd_aac, check=True)


def intentar_reproducir(page):
    """Best-effort click on Drive's Play button (including nested player iframes)."""
    selectores_iframe = [
        "button.ytp-large-play-button",
        "button.ytp-play-button",
        'button[aria-label*="Play" i]',
        'button[aria-label*="Reproducir" i]',
        'div[aria-label*="Play" i]',
        'div[aria-label*="Reproducir" i]',
        "video",
    ]
    # 1. Try inside all frames (Google Drive embeds the video player in an iframe)
    for frame in page.frames:
        for sel in selectores_iframe:
            try:
                loc = frame.locator(sel).first
                if loc.is_visible(timeout=300):
                    loc.click(timeout=800)
                    return True
            except Exception:
                pass

    # 2. Fallback: click the center of Drive's preview container / viewport
    try:
        box = page.locator("iframe").first.bounding_box(timeout=400)
        if box and box["width"] > 100 and box["height"] > 100:
            page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
            return True
    except Exception:
        pass
    return False


def descargar_y_unir(datos, ruta_salida):
    temp_v = os.path.join(BASE_DIR, "temp_v.mp4")
    temp_a = os.path.join(BASE_DIR, "temp_a.m4a")
    for arch in (temp_v, temp_a):
        if os.path.exists(arch):
            os.remove(arch)
    try:
        descargar(datos["video"], temp_v, datos["cookie"], datos["ua"], datos["referer"])
        descargar(datos["audio"], temp_a, datos["cookie"], datos["ua"], datos["referer"])
        unir_con_ffmpeg(temp_v, temp_a, ruta_salida)
        print(t("done", path=ruta_salida))
    finally:
        for arch in (temp_v, temp_a):
            if os.path.exists(arch):
                try:
                    os.remove(arch)
                except OSError:
                    pass


def ejecutar_con_navegador(elementos, es_lote=False):
    """
    elementos: list of (custom_name_or_None, url)
    Keeps one browser session open for all items.
    """
    navegador = buscar_navegador()
    if not navegador:
        raise RuntimeError(t("err_browser"))

    puerto = puerto_libre()
    os.makedirs(PROFILE_DIR, exist_ok=True)

    print(t("opening_browser"))
    proc = subprocess.Popen(
        [
            navegador,
            f"--remote-debugging-port={puerto}",
            f"--user-data-dir={PROFILE_DIR}",
            "--no-first-run",
            "--no-default-browser-check",
            "about:blank",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    if not esperar_puerto(puerto):
        proc.terminate()
        raise RuntimeError(t("err_cdp"))

    estado = {"activo": False, "datos": None, "drive_id": None}
    completados = 0
    fallidos = []

    try:
        with sync_playwright() as p:
            browser = p.chromium.connect_over_cdp(f"http://127.0.0.1:{puerto}")
            context = browser.contexts[0]
            page = context.pages[0] if context.pages else context.new_page()

            def al_recibir_peticion(req):
                if not estado["activo"]:
                    return
                datos = estado["datos"]
                u = req.url
                if "videoplayback" not in u:
                    return
                if datos["video"] and datos["audio"]:
                    return

                qs = parse_qs(urlparse(u).query)

                # Ignore leftover requests from a previous video in batch mode
                esperado_id = estado["drive_id"]
                req_drive_id = (qs.get("driveid", [""])[0] or "").strip()
                if esperado_id and req_drive_id and req_drive_id != esperado_id:
                    return

                mime = (qs.get("mime", [""])[0] or "").lower()

                es_video = mime.startswith("video/") or "mime=video" in u
                es_audio = mime.startswith("audio/") or "mime=audio" in u

                if es_video and not datos["video"]:
                    datos["video"] = u
                    print(t("video_detected"))
                elif es_audio and not datos["audio"]:
                    datos["audio"] = u
                    print(t("audio_detected"))
                else:
                    return

                try:
                    headers = req.all_headers()
                    if headers.get("user-agent"):
                        datos["ua"] = headers["user-agent"]
                    if headers.get("referer"):
                        datos["referer"] = headers["referer"]
                    if headers.get("cookie") and not datos["cookie"]:
                        datos["cookie"] = headers["cookie"]
                except Exception:
                    pass

            context.on("request", al_recibir_peticion)

            total = len(elementos)
            for idx, (nombre_custom, url_objetivo) in enumerate(elementos, start=1):
                if es_lote:
                    etiqueta = nombre_custom or url_objetivo
                    print(t("batch_item", idx=idx, total=total, label=etiqueta))

                # Unload previous video completely before listening for the next one
                estado["activo"] = False
                if idx > 1:
                    try:
                        page.goto("about:blank", wait_until="load", timeout=10000)
                        page.wait_for_timeout(300)
                    except Exception:
                        pass

                datos = {
                    "video": None,
                    "audio": None,
                    "cookie": "",
                    "ua": "",
                    "referer": "https://drive.google.com/",
                }
                estado["datos"] = datos
                estado["drive_id"] = extraer_drive_id(url_objetivo)
                estado["activo"] = True

                try:
                    if es_lote:
                        print(t("navigating"))
                    page.goto(url_objetivo, wait_until="domcontentloaded", timeout=30000)

                    ultimo_intento_play = 0.0
                    intentos_play = 0
                    if es_lote:
                        print(t("batch_wait"))
                    else:
                        print(t("instructions_1"))
                        print(t("instructions_2"))
                        print(t("instructions_3"))
                        print(t("instructions_4"))

                    while not (datos["video"] and datos["audio"]):
                        if proc.poll() is not None:
                            raise RuntimeError(t("err_closed"))
                        if es_lote and intentos_play < 5 and (time.monotonic() - ultimo_intento_play) >= 3.0:
                            ultimo_intento_play = time.monotonic()
                            intentos_play += 1
                            intentar_reproducir(page)
                        try:
                            page.wait_for_timeout(300)
                        except Exception:
                            time.sleep(0.3)

                    estado["activo"] = False

                    # Capture page title before unloading the page
                    titulo_pagina = ""
                    if not nombre_custom:
                        try:
                            titulo_pagina = page.title() or ""
                        except Exception:
                            pass

                    # Always collect full Drive cookies (including DRIVE_STREAM) to avoid 403
                    try:
                        cookies = context.cookies([datos["video"], "https://drive.google.com"])
                        if cookies:
                            datos["cookie"] = formatear_cookies(cookies)
                    except Exception:
                        pass

                    # Pause playback right away so it doesn't waste bandwidth while downloading
                    try:
                        page.goto("about:blank", wait_until="load", timeout=10000)
                    except Exception:
                        pass

                    if nombre_custom:
                        nombre_final = sanitizar_nombre(nombre_custom, defecto=f"video_{idx:02d}")
                    else:
                        nombre_final = sanitizar_nombre(titulo_pagina, defecto=f"video_{idx:02d}")

                    ruta_salida = ruta_unica(BASE_DIR, nombre_final) if es_lote else os.path.join(BASE_DIR, nombre_final)
                    descargar_y_unir(datos, ruta_salida)
                    completados += 1
                except Exception as e:
                    estado["activo"] = False
                    if not es_lote or proc.poll() is not None:
                        raise
                    print(t("batch_item_err", idx=idx, url=url_objetivo, err=e))
                    fallidos.append(url_objetivo)

            try:
                browser.close()
            except Exception:
                pass
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()

    if es_lote:
        print(t("batch_summary", ok=completados, total=len(elementos)))
        if fallidos:
            print(t("batch_failed_list"))
            for u in fallidos:
                print(f"  - {u}")


def main(archivo_lista=None):
    print(t("banner"))

    if not shutil.which("ffmpeg"):
        raise RuntimeError(t("err_ffmpeg"))

    if archivo_lista:
        ruta_txt = resolver_archivo_lista(archivo_lista)
        if not ruta_txt:
            raise RuntimeError(f"File not found: {archivo_lista}")
        with open(ruta_txt, "r", encoding="utf-8-sig") as f:
            items = parsear_lista_lineas(f.readlines())
        if not items:
            raise RuntimeError(t("batch_empty"))
        print(t("batch_loaded_file", count=len(items), path=ruta_txt))
        ejecutar_con_navegador(items, es_lote=True)
        return

    modo = input(t("mode_prompt")).strip()
    if modo == "2":
        items = pedir_listado_enlaces()
        if not items:
            raise RuntimeError(t("batch_empty"))
        ejecutar_con_navegador(items, es_lote=True)
    else:
        nombre_input = input(t("prompt_name"))
        nombre = sanitizar_nombre(nombre_input)
        url_inicial = input(t("prompt_url")).strip() or "https://drive.google.com"
        ejecutar_con_navegador([(nombre, url_inicial)], es_lote=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="DriveRip - Google Drive Video Downloader")
    parser.add_argument("--lang", choices=("en", "es"), default=None, help="Interface language (en/es)")
    parser.add_argument("--list", dest="list_file", default=None, help="Path to a .txt file with Drive links")
    args = parser.parse_args()
    LANG = args.lang or detectar_idioma_sistema()

    try:
        main(archivo_lista=args.list_file)
    except KeyboardInterrupt:
        print(t("cancelled"))
    except Exception as e:
        print(t("error", err=e))
    input(t("press_enter"))
