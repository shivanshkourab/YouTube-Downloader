# YouTube Downloader (Windows & Android)

A cross-platform YouTube Video & Audio Downloader built with Python.

- **Windows / Desktop App (`youtube_downloader.py`):** Built with CustomTkinter & `yt-dlp`. Automatically detects or downloads FFmpeg on Windows so users never have to install FFmpeg manually.
- **Android App (`main.py` + `buildozer.spec`):** Built with Kivy & `yt-dlp` for Android devices.
- **GitHub Actions CI/CD (`.github/workflows/build.yml`):** Automatically builds both `YouTubeDownloader-Windows.exe` and `YouTubeDownloader.apk` whenever you push to GitHub.

---

## Features
- Download single videos or entire playlists
- Choose quality: Best Quality, 1080p, 720p, 480p, 360p, or Audio (MP3 / M4A)
- Automatic FFmpeg detection and setup on Windows
- Real-time download progress bar

---

## Run on Desktop (Windows / Linux / macOS)

1. Install Python 3.10 or newer.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the desktop app:
   ```bash
   python youtube_downloader.py
   ```

---

## Build Standalone Installers Automatically via GitHub

1. Push all files in this repository to GitHub (`main` branch).
2. Open the **Actions** tab in your GitHub repository.
3. Click the latest **Build Windows EXE & Android APK** workflow run.
4. Download both ready-to-use files from **Artifacts**:
   - `YouTubeDownloader-Windows-EXE` (`.exe` for Windows)
   - `YouTubeDownloader-Android-APK` (`.apk` for Android)

---

## Responsible Use
Use this project only for content you own or are authorized to download. Follow applicable copyright laws and YouTube's Terms of Service.
