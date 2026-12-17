"""CustomTkinter Light Theme Desktop Launcher for TK Studio."""

from __future__ import annotations

import os
import socket
import threading
import time
import webbrowser
from pathlib import Path

import customtkinter as ctk
import uvicorn

from muse2api.app import create_app
from muse2api.config import Settings


def _find_free_port(preferred: int = 8000) -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        if s.connect_ex(("127.0.0.1", preferred)) != 0:
            return preferred
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


class StudioLauncherApp(ctk.CTk):
    """Light-mode Desktop Launcher managing the embedded FastAPI/Uvicorn server."""

    def __init__(self, settings: Settings | None = None) -> None:
        super().__init__()
        ctk.set_appearance_mode("light")

        self.settings = settings or Settings()
        self.settings.ensure_dirs()
        self.port = _find_free_port(self.settings.port)
        self.studio_url = f"http://{self.settings.host}:{self.port}/studio"
        self._server: uvicorn.Server | None = None

        self.title("TK Studio Launcher")
        self.geometry("520x380")
        self.resizable(False, False)
        self.configure(fg_color="#F6F8FB")

        self._build_ui()
        self._start_server()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_ui(self) -> None:
        card = ctk.CTkFrame(
            self,
            fg_color="#FFFFFF",
            border_color="#E2E8F0",
            border_width=1,
            corner_radius=12,
        )
        card.pack(fill="both", expand=True, padx=24, pady=24)

        ctk.CTkLabel(
            card,
            text="TK Studio",
            font=("Segoe UI", 24, "bold"),
            text_color="#0F172A",
        ).pack(pady=(28, 4))

        ctk.CTkLabel(
            card,
            text="Local AI Creative Studio & Gateway",
            font=("Segoe UI", 13),
            text_color="#475569",
        ).pack(pady=(0, 18))

        self.status_badge = ctk.CTkLabel(
            card,
            text=f"● Server đang khởi động tại {self.settings.host}:{self.port}",
            font=("Segoe UI", 12, "bold"),
            text_color="#2563EB",
            fg_color="#DBEAFE",
            corner_radius=999,
            padx=14,
            pady=6,
        )
        self.status_badge.pack(pady=(0, 24))

        ctk.CTkButton(
            card,
            text="Mở Studio trên Trình duyệt",
            command=lambda: webbrowser.open(self.studio_url),
            height=42,
            width=260,
            corner_radius=8,
            fg_color="#2563EB",
            hover_color="#1D4ED8",
            text_color="#FFFFFF",
            font=("Segoe UI", 14, "bold"),
        ).pack(pady=(0, 12))

        ctk.CTkButton(
            card,
            text="Mở Thư mục Media",
            command=self._open_media_dir,
            height=36,
            width=260,
            corner_radius=8,
            fg_color="#FFFFFF",
            hover_color="#F1F5F9",
            border_color="#CBD5E1",
            border_width=1,
            text_color="#0F172A",
            font=("Segoe UI", 13),
        ).pack()

    def _open_media_dir(self) -> None:
        media_path = Path(self.settings.media_dir).resolve()
        media_path.mkdir(parents=True, exist_ok=True)
        os.startfile(str(media_path))  # type: ignore[attr-defined]

    def _start_server(self) -> None:
        import subprocess
        import sys

        cmd = [
            sys.executable,
            "-m",
            "uvicorn",
            "muse2api.app:create_app",
            "--factory",
            "--host",
            self.settings.host,
            "--port",
            str(self.port),
            "--reload",
        ]
        self._proc = subprocess.Popen(cmd, cwd=str(Path(__file__).resolve().parents[1]))
        self.after(500, self._poll_ready)

    def _poll_ready(self) -> None:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex((self.settings.host, self.port)) == 0:
                self.status_badge.configure(
                    text=f"● Running tại http://{self.settings.host}:{self.port} (Auto-Reload)",
                    text_color="#15803D",
                    fg_color="#DCFCE7",
                )
                if not getattr(self, "_opened_browser", False):
                    self._opened_browser = True
                    webbrowser.open(self.studio_url)
                return
        self.after(300, self._poll_ready)

    def _on_close(self) -> None:
        proc = getattr(self, "_proc", None)
        if proc is not None and proc.poll() is None:
            proc.terminate()
        self.destroy()


def main() -> None:
    app = StudioLauncherApp()
    app.mainloop()
