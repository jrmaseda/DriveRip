[English](README.md) | [Español](README.es.md)

# DriveRip

Lightweight Windows utility to download Google Drive videos you already have access to in your browser for offline viewing — without modifying your Windows system proxy or installing SSL certificates.

## Features

- **Single or Batch mode**: download one video or a full list of links (pasted directly or from a `.txt` file) in a single browser session.
- **No system proxy**: captures media streams directly from your own Chrome/Edge via CDP, avoiding internet cutoffs or SSL certificate errors.
- **Fast parallel downloads**: downloads streams in concurrent byte-range chunks with automatic retries and a real-time speed indicator (`MB/s`).
- **Persistent login**: stores a local browser profile in `perfil_chrome/` so you only need to sign in once.
- **Automatic FFmpeg muxing**: merges video and audio losslessly (`-c copy`), automatically falling back to AAC audio if required for MP4 compatibility.
- **Bilingual (English / Spanish)**: choose your language in the installer or pass `--lang en` / `--lang es` (auto-detects your Windows language if omitted).
- **Single-file installer**: `DriveRip.bat` installs dependencies and generates the script and launcher automatically.

## Requirements

- Windows 10 / 11
- [Python 3](https://www.python.org/downloads/) (with the `py` launcher in `PATH`)
- Google Chrome or Microsoft Edge
- [FFmpeg](https://ffmpeg.org/) in `PATH` (installable via `winget install Gyan.FFmpeg`)

## Installation & Usage

1. Download `DriveRip.bat` into an empty folder and double-click it.
   - Choose your language (`English` or `Español`).
   - It installs `playwright` and `requests`, then generates `auto_drive.py` and `Start_DriveRip.bat` (or `Iniciar_DriveRip.bat`).
2. Run **`Start_DriveRip.bat`** and choose a mode:
   - **`[1]` Single video**: enter a filename, optionally paste a Google Drive link (or press Enter to open `drive.google.com`), and press **Play** for a few seconds.
   - **`[2]` List of links (batch)**: paste links one per line (press Enter on an empty line to start) **or** enter/drag a `.txt` file path (e.g. `links.txt`).
     - You can also run from CLI: `py auto_drive.py --list links.txt`
     - Optional custom filename format per line (if omitted, the Drive video title is used automatically):
       ```text
       # Lines starting with # are ignored
       https://drive.google.com/file/d/FILE_ID_1/view
       Lecture 02 | https://drive.google.com/file/d/FILE_ID_2/view
       ```

## Legal Disclaimer

This project is provided strictly for educational purposes and personal offline backup of content you own or have explicit permission to download. Users are solely responsible for respecting copyrights, licenses, and the Terms of Service of any platform they use. Do not redistribute copyrighted content without permission.

## License

Distributed under the [MIT License](LICENSE).
