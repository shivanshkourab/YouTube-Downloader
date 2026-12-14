import os
import shutil
import subprocess
import threading
import os

"ffmpeg_location": FFMPEG_DIR,
APP_DIR = os.path.dirname(os.path.abspath(__file__))
FFMPEG_DIR = os.path.join(APP_DIR, "ffmpeg", "bin")

FFMPEG_EXE = os.path.join(FFMPEG_DIR, "ffmpeg.exe")

if os.path.exists(FFMPEG_EXE):
    os.environ["PATH"] = FFMPEG_DIR + os.pathsep + os.environ.get("PATH", "")
import customtkinter as ctk
import yt_dlp
from tkinter import filedialog, messagebox

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class YouTubeDownloader(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("YouTube Downloader")
        self.geometry("650x520")
        self.resizable(False, False)

        self.folder = os.path.join(os.path.expanduser("~"), "Downloads")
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
            target=self.download, args=(url, self.quality_menu.get(),
                                        self.is_playlist.get()),
            daemon=True
        ).start()

    def progress_hook(self, data):
        if data["status"] == "downloading":
            total = data.get("total_bytes") or data.get("total_bytes_estimate")
            if total:
                percent = data.get("downloaded_bytes", 0) / total
                self.after(0, lambda p=percent: self.progress.set(p))
            self.after(0, lambda: self.status.configure(text="Downloading..."))
        elif data["status"] == "finished":
            self.after(0, lambda: self.status.configure(text="Processing..."))

    def download(self, url, quality, playlist):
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

        try:
            with yt_dlp.YoutubeDL(options) as ydl:
                ydl.download([url])

            self.after(0, self.progress.set, 1)
            self.after(0, lambda: self.status.configure(text="Download complete!"))
            self.after(0, lambda: messagebox.showinfo(
                "Success", f"Finished. Files saved in:\n{self.folder}"
            ))
        except Exception as exc:
            self.after(0, lambda: self.status.configure(text="Download failed"))
            self.after(0, lambda e=str(exc): messagebox.showerror(
                "Download error", e
            ))
        finally:
            self.after(0, lambda: self.download_button.configure(state="normal"))


if __name__ == "__main__":
    app = YouTubeDownloader()
    app.mainloop()
