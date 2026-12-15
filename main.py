import os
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
    if platform == "android":
        from android.storage import primary_external_storage_path
        path = os.path.join(primary_external_storage_path(), "Download", "YTDownloader")
    else:
        path = os.path.join(os.path.expanduser("~"), "Downloads", "YTDownloader")
    os.makedirs(path, exist_ok=True)
    return path


class DownloaderUI(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(orientation="vertical", padding=20, spacing=14, **kwargs)
        self.folder = get_download_dir()

        self.add_widget(Label(
            text="YouTube Downloader",
            font_size="24sp",
            bold=True,
            size_hint_y=None,
            height=50
        ))

        self.url_input = TextInput(
            hint_text="Paste video or playlist URL",
            multiline=False,
            size_hint_y=None,
            height=48,
        )
        self.add_widget(self.url_input)

        self.quality_spinner = Spinner(
            text="Best Quality",
            values=("Best Quality", "1080p", "720p", "480p", "360p", "MP3"),
            size_hint_y=None,
            height=48,
        )
        self.add_widget(self.quality_spinner)

        playlist_row = BoxLayout(orientation="horizontal", size_hint_y=None, height=40)
        self.playlist_cb = CheckBox(active=False, size_hint_x=None, width=48)
        playlist_row.add_widget(self.playlist_cb)
        playlist_row.add_widget(Label(text="Download entire playlist", halign="left"))
        self.add_widget(playlist_row)

        self.folder_label = Label(
            text=f"Save to: {self.folder}",
            size_hint_y=None,
            height=40
        )
        self.add_widget(self.folder_label)

        self.progress = ProgressBar(max=100, value=0, size_hint_y=None, height=24)
        self.add_widget(self.progress)

        self.status_label = Label(text="Ready", size_hint_y=None, height=36)
        self.add_widget(self.status_label)

        self.download_btn = Button(
            text="DOWNLOAD",
            font_size="18sp",
            bold=True,
            size_hint_y=None,
            height=54
        )
        self.download_btn.bind(on_press=self.start_download)
        self.add_widget(self.download_btn)

    def set_status(self, text):
        Clock.schedule_once(lambda dt: setattr(self.status_label, "text", text), 0)

    def set_progress(self, val):
        Clock.schedule_once(lambda dt: setattr(self.progress, "value", val), 0)

    def set_button_disabled(self, disabled):
        Clock.schedule_once(lambda dt: setattr(self.download_btn, "disabled", disabled), 0)

    def start_download(self, _instance):
        url = self.url_input.text.strip()
        if not url.startswith(("https://", "http://")):
            self.set_status("Please paste a valid URL.")
            return

        if platform == "android":
            from android.permissions import Permission, request_permissions
            request_permissions([
                Permission.INTERNET,
                Permission.READ_EXTERNAL_STORAGE,
                Permission.WRITE_EXTERNAL_STORAGE,
            ])

        self.set_button_disabled(True)
        self.set_progress(0)
        self.set_status("Starting...")
        threading.Thread(
            target=self.run_download,
            args=(url, self.quality_spinner.text, self.playlist_cb.active),
            daemon=True,
        ).start()

    def progress_hook(self, data):
        if data["status"] == "downloading":
            total = data.get("total_bytes") or data.get("total_bytes_estimate")
            if total:
                pct = (data.get("downloaded_bytes", 0) / total) * 100
                self.set_progress(pct)
            self.set_status("Downloading...")
        elif data["status"] == "finished":
            self.set_status("Processing...")

    def run_download(self, url, quality, playlist):
        base_dir = os.path.dirname(os.path.abspath(__file__))
        bundled_ffmpeg = os.path.join(base_dir, "ffmpeg")
        has_ffmpeg = os.path.isfile(bundled_ffmpeg)

        if has_ffmpeg:
            try:
                os.chmod(bundled_ffmpeg, 0o755)
            except OSError:
                pass

        if quality == "MP3":
            if has_ffmpeg:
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
                options = {
                    "format": "bestaudio[ext=m4a]/bestaudio/best",
                    "outtmpl": os.path.join(self.folder, "%(title)s.%(ext)s"),
                    "progress_hooks": [self.progress_hook],
                    "noplaylist": not playlist,
                }
        else:
            height = {"1080p": 1080, "720p": 720, "480p": 480, "360p": 360}.get(quality)
            if has_ffmpeg:
                fmt = (
                    "bestvideo*+bestaudio/best"
                    if height is None
                    else f"bestvideo[height<={height}]+bestaudio/best[height<={height}]"
                )
            else:
                fmt = (
                    "best[ext=mp4]/best"
                    if height is None
                    else f"best[height<={height}][ext=mp4]/best[height<={height}]/best"
                )

            options = {
                "format": fmt,
                "outtmpl": os.path.join(self.folder, "%(title)s.%(ext)s"),
                "progress_hooks": [self.progress_hook],
                "noplaylist": not playlist,
            }
            if has_ffmpeg:
                options["merge_output_format"] = "mp4"

        if has_ffmpeg:
            options["ffmpeg_location"] = bundled_ffmpeg

        try:
            with yt_dlp.YoutubeDL(options) as ydl:
                ydl.download([url])
            self.set_progress(100)
            self.set_status(f"Done! Saved in {self.folder}")
        except Exception as exc:
            self.set_status(f"Error: {exc}")
        finally:
            self.set_button_disabled(False)


class YouTubeDownloaderApp(App):
    def build(self):
        return DownloaderUI()


if __name__ == "__main__":
    YouTubeDownloaderApp().run()
