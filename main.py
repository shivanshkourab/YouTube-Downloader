import os
import shutil
import threading

from kivy.app import App
from kivy.clock import Clock
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.checkbox import CheckBox
from kivy.uix.label import Label
from kivy.uix.progressbar import ProgressBar
from kivy.uix.spinner import Spinner
from kivy.uix.textinput import TextInput
from kivy.utils import platform

import yt_dlp


def get_download_dir():
    """Prefer Download/YTDownloader; fall back to app storage if Android blocks it."""
    candidates = []
    if platform == "android":
        try:
            from android.storage import primary_external_storage_path
            candidates.append(os.path.join(primary_external_storage_path(), "Download", "YTDownloader"))
        except Exception:
            pass
        try:
            from android.storage import app_storage_path
            candidates.append(os.path.join(app_storage_path(), "YTDownloader"))
        except Exception:
            pass
    else:
        candidates.append(os.path.join(os.path.expanduser("~"), "Downloads", "YTDownloader"))

    for path in candidates:
        try:
            os.makedirs(path, exist_ok=True)
            test_file = os.path.join(path, ".write_test")
            with open(test_file, "w", encoding="utf-8") as f:
                f.write("ok")
            os.remove(test_file)
            return path
        except (OSError, PermissionError):
            continue

    # Last-resort writable app-local folder.
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "downloads")
    os.makedirs(path, exist_ok=True)
    return path


def find_ffmpeg():
    """Find an executable FFmpeg binary; a folder named ffmpeg is not enough."""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    names = ("ffmpeg", "ffmpeg.exe")
    candidates = []
    for name in names:
        candidates.extend([
            os.path.join(base_dir, name),
            os.path.join(base_dir, "ffmpeg", name),
            os.path.join(base_dir, "ffmpeg", "bin", name),
        ])
    for candidate in candidates:
        if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
            return candidate
    return shutil.which("ffmpeg")


class DownloaderUI(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(orientation="vertical", padding=20, spacing=14, **kwargs)
        self.folder = get_download_dir()

        self.add_widget(Label(text="YouTube Downloader", font_size="24sp", bold=True,
                              size_hint_y=None, height=50))

        self.url_input = TextInput(hint_text="Paste video or playlist URL", multiline=False,
                                   size_hint_y=None, height=48)
        self.add_widget(self.url_input)

        self.quality_spinner = Spinner(text="Best Quality",
            values=("Best Quality", "1080p", "720p", "480p", "360p", "MP3"),
            size_hint_y=None, height=48)
        self.add_widget(self.quality_spinner)

        playlist_row = BoxLayout(orientation="horizontal", size_hint_y=None, height=40)
        self.playlist_cb = CheckBox(active=False, size_hint_x=None, width=48)
        playlist_row.add_widget(self.playlist_cb)
        playlist_row.add_widget(Label(text="Download entire playlist", halign="left"))
        self.add_widget(playlist_row)

        self.folder_label = Label(text=f"Save to: {self.folder}", size_hint_y=None, height=54)
        self.add_widget(self.folder_label)

        self.progress = ProgressBar(max=100, value=0, size_hint_y=None, height=24)
        self.add_widget(self.progress)
        self.status_label = Label(text="Ready", size_hint_y=None, height=54)
        self.add_widget(self.status_label)

        self.download_btn = Button(text="DOWNLOAD", font_size="18sp", bold=True,
                                   size_hint_y=None, height=54)
        self.download_btn.bind(on_press=self.start_download)
        self.add_widget(self.download_btn)

    def set_status(self, message):
        Clock.schedule_once(lambda _dt: setattr(self.status_label, "text", message), 0)

    def set_progress(self, value):
        Clock.schedule_once(lambda _dt: setattr(self.progress, "value", value), 0)

    def set_button_disabled(self, disabled):
        Clock.schedule_once(lambda _dt: setattr(self.download_btn, "disabled", disabled), 0)

    def start_download(self, _instance):
        url = self.url_input.text.strip()
        if not url.startswith(("https://", "http://")):
            self.set_status("Please paste a valid URL.")
            return

        if platform == "android":
            try:
                from android.permissions import request_permissions, Permission
                # Legacy storage permissions are used only on older Android versions.
                request_permissions([Permission.INTERNET, Permission.READ_EXTERNAL_STORAGE,
                                     Permission.WRITE_EXTERNAL_STORAGE])
            except Exception:
                pass

        self.set_button_disabled(True)
        self.set_progress(0)
        self.set_status("Starting download...")
        threading.Thread(target=self.run_download,
                         args=(url, self.quality_spinner.text, self.playlist_cb.active),
                         daemon=True).start()

    def progress_hook(self, data):
        if data.get("status") == "downloading":
            total = data.get("total_bytes") or data.get("total_bytes_estimate")
            if total:
                percent = (data.get("downloaded_bytes", 0) / total) * 100
                self.set_progress(max(0, min(100, percent)))
            self.set_status("Downloading...")
        elif data.get("status") == "finished":
            self.set_status("Processing file...")

    def run_download(self, url, quality, playlist):
        ffmpeg_path = find_ffmpeg()
        has_ffmpeg = bool(ffmpeg_path)
        output_template = os.path.join(self.folder, "%(title).180B [%(id)s].%(ext)s")

        options = {
            "outtmpl": output_template,
            "progress_hooks": [self.progress_hook],
            "noplaylist": not playlist,
            "ignoreerrors": False,
            "retries": 5,
            "fragment_retries": 5,
            "windowsfilenames": True,
            "quiet": True,
            "no_warnings": False,
        }

        if has_ffmpeg:
            options["ffmpeg_location"] = ffmpeg_path

        if quality == "MP3":
            if has_ffmpeg:
                options["format"] = "bestaudio/best"
                options["postprocessors"] = [{
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": "192",
                }]
            else:
                # Without Android-compatible FFmpeg, save the original audio stream.
                options["format"] = "bestaudio[ext=m4a]/bestaudio[ext=webm]/bestaudio"
                self.set_status("FFmpeg not found: downloading audio as M4A/original format...")
        else:
            height = {"1080p": 1080, "720p": 720, "480p": 480, "360p": 360}.get(quality)
            if has_ffmpeg:
                options["format"] = ("bestvideo*+bestaudio/best" if height is None else
                    f"bestvideo[height<={height}]+bestaudio/best[height<={height}]")
                options["merge_output_format"] = "mp4"
            else:
                # Single-file formats avoid requiring FFmpeg to merge audio and video.
                options["format"] = ("best[ext=mp4]/best" if height is None else
                    f"best[height<={height}][ext=mp4]/best[height<={height}]/best")
                self.set_status("FFmpeg not found: downloading a compatible single-file video...")

        try:
            with yt_dlp.YoutubeDL(options) as ydl:
                ydl.download([url])
            self.set_progress(100)
            self.set_status(f"Download complete! Saved in: {self.folder}")
        except Exception as exc:
            message = str(exc).replace("\n", " ")
            self.set_status(f"Download failed: {message[:220]}")
        finally:
            self.set_button_disabled(False)


class YouTubeDownloaderApp(App):
    def build(self):
        return DownloaderUI()


if __name__ == "__main__":
    YouTubeDownloaderApp().run()
