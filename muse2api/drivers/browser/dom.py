"""DOM helper utilities for BrowserDriver."""

from __future__ import annotations

from typing import Any


def detect_chrome_executable() -> str | None:
    """Locate Chrome or Edge executable on Windows without launching a browser."""
    import os
    from pathlib import Path

    candidates = [
        Path(os.environ.get("PROGRAMFILES", r"C:\Program Files")) / "Google/Chrome/Application/chrome.exe",
        Path(os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)")) / "Google/Chrome/Application/chrome.exe",
        Path(os.environ.get("LOCALAPPDATA", "")) / "Google/Chrome/Application/chrome.exe",
        Path(os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)")) / "Microsoft/Edge/Application/msedge.exe",
    ]
    for path in candidates:
        if path.exists():
            return str(path)
    return None


def normalize_cookies_for_cdp(cookies: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Normalize cookie dictionaries for CDP Network.setCookie."""
    normalized: list[dict[str, Any]] = []
    for c in cookies:
        if not c.get("name") or "value" not in c:
            continue
        normalized.append(
            {
                "name": str(c["name"]),
                "value": str(c["value"]),
                "domain": str(c.get("domain") or ".muse.ai"),
                "path": str(c.get("path") or "/"),
            }
        )
    return normalized
