import os
import sys
import shutil
import zipfile
import threading
import requests
import customtkinter as ctk
import yt_dlp
from tkinter import filedialog, messagebox

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

WINDOWS_FFMPEG_ZIP_URL = (
    "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/"
    "ffmpeg-master-latest-win64-gpl.zip"
)


class YouTubeDownloader(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("YouTube Downloader")
        self.geometry("650x520")
        self.resizable(False, False)

        self.folder = os.path.join(os.path.expanduser("~"), "Downloads")
        self.bin_dir = os.path.join(os.path.expanduser("~"), ".yt_downloader_bin")
        self.is_playlist = ctk.BooleanVar(value=False)

        ctk.CTkLabel(
            self, text="YouTube Downloader",
            font=("Arial", 28, "bold")
        ).pack(pady=25)

        self.url_entry = ctk.CTkEntry(
            self, placeholder_text="Paste video or playlist URL",
            width=520, height=45
        )
        self.url_entry.pack(pady=12)

        self.quality_menu = ctk.CTkOptionMenu(
            self,
            values=["Best Quality", "1080p", "720p", "480p", "360p", "MP3"]
        )
        self.quality_menu.pack(pady=12)

        ctk.CTkCheckBox(
            self, text="Download entire playlist",
            variable=self.is_playlist
        ).pack(pady=12)

        self.folder_label = ctk.CTkLabel(
            self, text=f"Save folder: {self.folder}"
        )
        self.folder_label.pack(pady=10)

        ctk.CTkButton(
            self, text="Choose Download Folder",
            command=self.choose_folder
        ).pack(pady=8)

        self.progress = ctk.CTkProgressBar(self, width=480)
        self.progress.pack(pady=20)
        self.progress.set(0)

        self.status = ctk.CTkLabel(self, text="Ready")
        self.status.pack(pady=10)

        self.download_button = ctk.CTkButton(
            self, text="DOWNLOAD", width=220, height=48,
            font=("Arial", 17, "bold"), command=self.start_download
        )
        self.download_button.pack(pady=20)

    def set_status(self, text):
        self.after(0, lambda t=text: self.status.configure(text=t))

    def get_ffmpeg_path(self):
        exe_name = "ffmpeg.exe" if sys.platform.startswith("win") else "ffmpeg"

        search_dirs = []
        if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
            search_dirs.append(sys._MEIPASS)
        search_dirs.append(os.path.dirname(os.path.abspath(__file__)))
        search_dirs.append(self.bin_dir)

        for directory in search_dirs:
            candidate = os.path.join(directory, exe_name)
            if os.path.isfile(candidate):
                return candidate

        system_ffmpeg = shutil.which("ffmpeg")
        if system_ffmpeg:
            return system_ffmpeg

        if sys.platform.startswith("win"):
            return self.auto_download_windows_ffmpeg()

        return None

    def auto_download_windows_ffmpeg(self):
        os.makedirs(self.bin_dir, exist_ok=True)
        zip_path = os.path.join(self.bin_dir, "ffmpeg.zip")
        target_ffmpeg = os.path.join(self.bin_dir, "ffmpeg.exe")
        target_ffprobe = os.path.join(self.bin_dir, "ffprobe.exe")

        self.set_status("FFmpeg not found. Downloading FFmpeg automatically...")
        response = requests.get(WINDOWS_FFMPEG_ZIP_URL, stream=True, timeout=120)
        response.raise_for_status()

        total_size = int(response.headers.get("content-length", 0))
        downloaded = 0

        with open(zip_path, "wb") as f:
            for chunk in response.iter_content(chunk_size=65536):
                if chunk:
                    f.write(chunk)
                    downloaded += len(chunk)
                    if total_size > 0:
                        pct = min(downloaded / total_size, 1.0)
                        self.after(0, lambda p=pct: self.progress.set(p))

        self.set_status("Extracting FFmpeg...")
        with zipfile.ZipFile(zip_path, "r") as zf:
            for member in zf.namelist():
                base = os.path.basename(member)
                if base == "ffmpeg.exe":
                    with zf.open(member) as src, open(target_ffmpeg, "wb") as dst:
                        shutil.copyfileobj(src, dst)
                elif base == "ffprobe.exe":
                    with zf.open(member) as src, open(target_ffprobe, "wb") as dst:
                        shutil.copyfileobj(src, dst)

        if os.path.exists(zip_path):
            os.remove(zip_path)

        self.after(0, self.progress.set, 0)
        if os.path.isfile(target_ffmpeg):
            return target_ffmpeg
        raise RuntimeError("FFmpeg extraction failed.")

    def choose_folder(self):
        folder = filedialog.askdirectory()
        if folder:
            self.folder = folder
            self.folder_label.configure(text=f"Save folder: {folder}")

    def start_download(self):
        url = self.url_entry.get().strip()
        if not url.startswith(("https://", "http://")):
            messagebox.showerror("Invalid link", "Please paste a valid URL.")
            return

        self.download_button.configure(state="disabled")
        self.progress.set(0)
        self.status.configure(text="Starting...")
        threading.Thread(
            target=self.download,
            args=(url, self.quality_menu.get(), self.is_playlist.get()),
            daemon=True,
        ).start()

    def progress_hook(self, data):
        if data["status"] == "downloading":
            total = data.get("total_bytes") or data.get("total_bytes_estimate")
            if total:
                percent = data.get("downloaded_bytes", 0) / total
                self.after(0, lambda p=percent: self.progress.set(p))
            self.set_status("Downloading...")
        elif data["status"] == "finished":
            self.set_status("Processing...")

    def download(self, url, quality, playlist):
        try:
            ffmpeg_path = self.get_ffmpeg_path()
        except Exception as exc:
            self.set_status("FFmpeg setup failed")
            self.after(0, lambda e=str(exc): messagebox.showerror(
                "FFmpeg error", f"Could not prepare FFmpeg:\n{e}"
            ))
            self.after(0, lambda: self.download_button.configure(state="normal"))
            return

        if quality == "MP3":
            options = {
                "format": "bestaudio/best",
                "outtmpl": os.path.join(self.folder, "%(title)s.%(ext)s"),
                "postprocessors": [{
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": "192",
                }],
                "progress_hooks": [self.progress_hook],
                "noplaylist": not playlist,
            }
        else:
            height = {
                "1080p": 1080, "720p": 720,
                "480p": 480, "360p": 360
            }.get(quality)

            if height is None:
                fmt = "bestvideo*+bestaudio/best"
            else:
                fmt = (
                    f"bestvideo[height<={height}]+bestaudio/"
                    f"best[height<={height}]"
                )

            options = {
                "format": fmt,
                "merge_output_format": "mp4",
                "outtmpl": os.path.join(self.folder, "%(title)s.%(ext)s"),
                "progress_hooks": [self.progress_hook],
                "noplaylist": not playlist,
            }

        if ffmpeg_path:
            options["ffmpeg_location"] = ffmpeg_path

        try:
            with yt_dlp.YoutubeDL(options) as ydl:
                ydl.download([url])

            self.after(0, self.progress.set, 1)
            self.set_status("Download complete!")
            self.after(0, lambda: messagebox.showinfo(
                "Success", f"Finished. Files saved in:\n{self.folder}"
            ))
        except Exception as exc:
            self.set_status("Download failed")
            self.after(0, lambda e=str(exc): messagebox.showerror(
                "Download error", e
            ))
        finally:
            self.after(0, lambda: self.download_button.configure(state="normal"))


if __name__ == "__main__":
    app = YouTubeDownloader()
    app.mainloop()
