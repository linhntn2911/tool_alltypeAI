"""Voice-First HTML5 Canvas scene generator & Headless Chrome -> FFmpeg MP4 renderer (matching TK Studio.exe)."""

from __future__ import annotations

import asyncio
import base64
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from muse2api.core.video_merge import get_ffmpeg_exe


def find_chrome_executable() -> str | None:
    for candidate in ("chrome", "google-chrome", "chromium", "msedge"):
        found = shutil.which(candidate)
        if found:
            return found
    win_paths = [
        Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
        Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
        Path(os.environ.get("LOCALAPPDATA", "")) / "Google/Chrome/Application/chrome.exe",
        Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    ]
    for path in win_paths:
        if path.exists():
            return str(path)
    return None


def _theme_for_category(category: str, style_name: str) -> dict[str, Any]:
    cat = (category + " " + style_name).lower()
    if "người que" in cat or "vẽ tay" in cat or "doodle" in cat or "bảng trắng" in cat:
        return {
            "mode": "stick",
            "bg1": "#FFFDF7",
            "bg2": "#F1F5F9",
            "card": "#FFFFFF",
            "text": "#0F172A",
            "muted": "#475569",
            "accent": "#0D9488",
            "accent2": "#F97316",
            "skin": "#FFFFFF",
            "suit": "#0F172A",
        }
    if "bí ẩn" in cat or "kể chuyện" in cat or "noir" in cat:
        return {
            "mode": "noir",
            "bg1": "#090B14",
            "bg2": "#1A162B",
            "card": "#131726",
            "text": "#F8FAFC",
            "muted": "#94A3B8",
            "accent": "#F59E0B",
            "accent2": "#EF4444",
            "skin": "#FDE68A",
            "suit": "#1E293B",
        }
    if "quảng cáo" in cat or "bán hàng" in cat:
        return {
            "mode": "promo",
            "bg1": "#111827",
            "bg2": "#1E1B4B",
            "card": "#1F2937",
            "text": "#FFFFFF",
            "muted": "#CBD5E1",
            "accent": "#F97316",
            "accent2": "#10B981",
            "skin": "#FED7AA",
            "suit": "#0F172A",
        }
    if "văn hóa" in cat:
        return {
            "mode": "heritage",
            "bg1": "#2B0909",
            "bg2": "#450A0A",
            "card": "#3B0D0D",
            "text": "#FEF3C7",
            "muted": "#FDE68A",
            "accent": "#FBBF24",
            "accent2": "#14B8A6",
            "skin": "#FDE68A",
            "suit": "#7F1D1D",
        }
    if "tài chính" in cat or "giáo dục" in cat:
        return {
            "mode": "finance",
            "bg1": "#071324",
            "bg2": "#0B1E36",
            "card": "#102A4A",
            "text": "#F8FAFC",
            "muted": "#94A3B8",
            "accent": "#10B981",
            "accent2": "#38BDF8",
            "skin": "#FDBA74",
            "suit": "#1E293B",
        }
    return {
        "mode": "news",
        "bg1": "#081426",
        "bg2": "#0B1E36",
        "card": "#122947",
        "text": "#FFFFFF",
        "muted": "#CBD5E1",
        "accent": "#0D9488",
        "accent2": "#F97316",
        "skin": "#FDBA74",
        "suit": "#0F172A",
    }


def build_scene_html(
    *,
    width: int,
    height: int,
    duration_s: float,
    style_id: str,
    style_name: str,
    category: str,
    host_name: str,
    topic: str,
    timeline: list[dict[str, Any]],
) -> str:
    """Build a deterministic, 100% self-contained animated HTML5 Canvas scene synced to voice timeline."""
    theme = _theme_for_category(category, style_name)
    cfg = {
        "width": width,
        "height": height,
        "duration": round(float(duration_s), 2),
        "styleId": style_id,
        "styleName": style_name,
        "hostName": host_name.strip() or "TK STUDIO",
        "topic": topic,
        "theme": theme,
        "scenes": timeline,
    }
    cfg_json = json.dumps(cfg, ensure_ascii=False)
    return f"""<!doctype html>
<html lang="vi">
<head>
<meta charset="utf-8" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{ width: {width}px; height: {height}px; overflow: hidden; background: {theme["bg1"]}; font-family: "Segoe UI", Arial, sans-serif; }}
  canvas {{ display: block; width: {width}px; height: {height}px; }}
</style>
</head>
<body>
<canvas id="stage" width="{width}" height="{height}"></canvas>
<script>
const CFG = {cfg_json};
const canvas = document.getElementById("stage");
const ctx = canvas.getContext("2d");

function roundRect(x, y, w, h, r) {{
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.arcTo(x + w, y, x + w, y + h, r);
  ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r);
  ctx.arcTo(x, y, x + w, y, r);
  ctx.closePath();
}}

function wrapText(text, maxWidth, font) {{
  ctx.font = font;
  const words = String(text || "").split(/\\s+/).filter(Boolean);
  const lines = [];
  let line = "";
  for (const w of words) {{
    const test = line ? line + " " + w : w;
    if (ctx.measureText(test).width > maxWidth && line) {{
      lines.push(line);
      line = w;
    }} else {{
      line = test;
    }}
  }}
  if (line) lines.push(line);
  return lines;
}}

function drawCharacter(cx, cy, scale, t, isSpeaking) {{
  const th = CFG.theme;
  ctx.save();
  const bob = Math.sin(t * 3.2) * 4 * scale;
  const headTilt = Math.sin(t * 2.1) * 0.04;
  ctx.translate(cx, cy + bob);

  if (th.mode === "stick") {{
    // Animated Stick Figure Host
    ctx.strokeStyle = th.text;
    ctx.lineWidth = 4.5 * scale;
    ctx.lineCap = "round";
    // Body
    ctx.beginPath();
    ctx.moveTo(0, -18 * scale);
    ctx.lineTo(0, 48 * scale);
    ctx.stroke();
    // Gesturing arms
    const armWave = Math.sin(t * 5.2) * 18 * scale;
    ctx.beginPath();
    ctx.moveTo(0, 0);
    ctx.lineTo(-34 * scale, 18 * scale + armWave * 0.5);
    ctx.moveTo(0, 0);
    ctx.lineTo(36 * scale, -6 * scale - armWave);
    ctx.stroke();
    // Head
    ctx.save();
    ctx.rotate(headTilt);
    ctx.fillStyle = "#FFFFFF";
    ctx.beginPath();
    ctx.arc(0, -44 * scale, 26 * scale, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    // Eyes (blink every 3.2s)
    const blink = (t % 3.2) > 3.05;
    ctx.fillStyle = th.text;
    if (blink) {{
      ctx.beginPath();
      ctx.moveTo(-12 * scale, -48 * scale); ctx.lineTo(-4 * scale, -48 * scale);
      ctx.moveTo(4 * scale, -48 * scale); ctx.lineTo(12 * scale, -48 * scale);
      ctx.stroke();
    }} else {{
      ctx.beginPath();
      ctx.arc(-9 * scale, -48 * scale, 3 * scale, 0, Math.PI * 2);
      ctx.arc(9 * scale, -48 * scale, 3 * scale, 0, Math.PI * 2);
      ctx.fill();
    }}
    // Lip-sync mouth
    const mouthOpen = isSpeaking ? (2 + Math.abs(Math.sin(t * 14.5) * Math.cos(t * 5.7)) * 8) * scale : 2 * scale;
    ctx.fillStyle = th.accent2;
    ctx.beginPath();
    ctx.ellipse(0, -33 * scale, 7 * scale, mouthOpen * 0.55, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }} else {{
    // Animated Broadcast / Chibi Presenter
    // Shoulders / Suit
    ctx.fillStyle = th.suit;
    roundRect(-48 * scale, 6 * scale, 96 * scale, 62 * scale, 22 * scale);
    ctx.fill();
    // Tie / Accent collar
    ctx.fillStyle = th.accent;
    ctx.beginPath();
    ctx.moveTo(-10 * scale, 8 * scale);
    ctx.lineTo(10 * scale, 8 * scale);
    ctx.lineTo(0, 48 * scale);
    ctx.closePath();
    ctx.fill();
    // Animated gesturing hand
    const handY = 26 * scale + Math.sin(t * 5.5) * 10 * scale;
    const handX = 44 * scale + Math.cos(t * 4.2) * 6 * scale;
    ctx.fillStyle = th.skin;
    ctx.beginPath();
    ctx.arc(handX, handY, 10 * scale, 0, Math.PI * 2);
    ctx.fill();
    ctx.beginPath();
    ctx.arc(-44 * scale, 34 * scale - Math.sin(t * 4.5) * 6 * scale, 10 * scale, 0, Math.PI * 2);
    ctx.fill();

    // Head
    ctx.save();
    ctx.rotate(headTilt);
    ctx.fillStyle = th.skin;
    ctx.beginPath();
    ctx.arc(0, -28 * scale, 30 * scale, 0, Math.PI * 2);
    ctx.fill();
    // Hair
    ctx.fillStyle = "#0F172A";
    ctx.beginPath();
    ctx.arc(0, -34 * scale, 30 * scale, Math.PI, Math.PI * 2);
    ctx.fill();
    // Eyes
    const blink = (t % 3.2) > 3.05;
    ctx.fillStyle = "#0F172A";
    if (blink) {{
      ctx.strokeStyle = "#0F172A";
      ctx.lineWidth = 2.5 * scale;
      ctx.beginPath();
      ctx.moveTo(-15 * scale, -30 * scale); ctx.lineTo(-7 * scale, -30 * scale);
      ctx.moveTo(7 * scale, -30 * scale); ctx.lineTo(15 * scale, -30 * scale);
      ctx.stroke();
    }} else {{
      ctx.beginPath();
      ctx.arc(-11 * scale, -30 * scale, 3.2 * scale, 0, Math.PI * 2);
      ctx.arc(11 * scale, -30 * scale, 3.2 * scale, 0, Math.PI * 2);
      ctx.fill();
    }}
    // Animated speaking mouth
    const mouthH = isSpeaking ? (2.5 + Math.abs(Math.sin(t * 15.0) * Math.cos(t * 6.2)) * 9.5) * scale : 2 * scale;
    ctx.fillStyle = "#991B1B";
    ctx.beginPath();
    ctx.ellipse(0, -14 * scale, 8 * scale, mouthH * 0.55, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }}
  ctx.restore();
}}

window.__renderAt = function(t) {{
  const W = CFG.width;
  const H = CFG.height;
  const th = CFG.theme;
  const dur = Math.max(1, CFG.duration);
  const clampedT = Math.max(0, Math.min(dur, t));

  // 1. Animated Gradient Background
  const grad = ctx.createLinearGradient(0, 0, 0, H);
  grad.addColorStop(0, th.bg1);
  grad.addColorStop(1, th.bg2);
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, W, H);

  // Subtle moving grid / particles
  ctx.strokeStyle = th.mode === "stick" ? "rgba(15,23,42,0.05)" : "rgba(255,255,255,0.05)";
  ctx.lineWidth = 1;
  const offset = (clampedT * 18) % 36;
  for (let x = -36; x < W + 36; x += 36) {{
    ctx.beginPath(); ctx.moveTo(x + offset, 0); ctx.lineTo(x + offset, H); ctx.stroke();
  }}
  for (let y = -36; y < H + 36; y += 36) {{
    ctx.beginPath(); ctx.moveTo(0, y + offset * 0.5); ctx.lineTo(W, y + offset * 0.5); ctx.stroke();
  }}

  // Find active beat scene
  const scenes = CFG.scenes || [];
  let active = scenes[0] || {{ index: 1, scene_from: 0, scene_to: dur, caption: CFG.topic, visual: "" }};
  for (const s of scenes) {{
    if (clampedT >= (s.scene_from || 0) && clampedT <= (s.scene_to || dur) + 0.05) {{
      active = s;
      break;
    }}
  }}
  const segDur = Math.max(0.5, (active.scene_to || dur) - (active.scene_from || 0));
  const localT = Math.max(0, clampedT - (active.scene_from || 0));
  const ease = Math.min(1, localT / 0.35);
  const slideY = (1 - Math.pow(1 - ease, 3)) * 18;

  // 2. Top Host & Progress Bar
  ctx.fillStyle = th.accent;
  roundRect(16, 18, Math.min(W - 32, 220), 30, 15);
  ctx.fill();
  ctx.fillStyle = "#FFFFFF";
  ctx.font = `bold ${{Math.max(11, Math.round(W / 32))}}px "Segoe UI", Arial`;
  ctx.fillText(`#${{CFG.styleId}} · ${{CFG.hostName.slice(0, 16)}}`, 28, 37);

  // Scene counter pill
  const badgeTxt = `CẢNH ${{active.index || 1}}/${{Math.max(1, scenes.length)}}`;
  ctx.fillStyle = "rgba(255,255,255,0.14)";
  roundRect(W - 104, 18, 88, 30, 15);
  ctx.fill();
  ctx.fillStyle = th.text;
  ctx.fillText(badgeTxt, W - 92, 37);

  // 3. Main Animated Visual Card
  const isPortrait = H >= W;
  const cardX = 18;
  const cardY = isPortrait ? Math.round(H * 0.11) + (18 - slideY) : Math.round(H * 0.14) + (18 - slideY);
  const cardW = isPortrait ? W - 36 : Math.round(W * 0.58);
  const cardH = isPortrait ? Math.round(H * 0.37) : Math.round(H * 0.56);

  ctx.save();
  ctx.globalAlpha = 0.2 + 0.8 * ease;
  ctx.fillStyle = th.card;
  roundRect(cardX, cardY, cardW, cardH, 16);
  ctx.fill();
  ctx.strokeStyle = th.accent;
  ctx.lineWidth = 2;
  ctx.stroke();

  // Animated Data / Chart Bars inside card
  const barCount = 5;
  const barAreaW = cardW - 40;
  const barW = Math.floor(barAreaW / (barCount * 1.6));
  const baseLine = cardY + cardH - 22;
  for (let i = 0; i < barCount; i++) {{
    const phase = clampedT * 2.2 + i * 0.9 + (active.index || 1);
    const bh = (22 + Math.abs(Math.sin(phase)) * (cardH * 0.26)) * ease;
    const bx = cardX + 24 + i * (barW * 1.55);
    ctx.fillStyle = i === barCount - 1 ? th.accent2 : th.accent;
    roundRect(bx, baseLine - bh, barW, bh, 5);
    ctx.fill();
  }}

  // Card Headline (Scene Caption)
  const titleFont = `bold ${{Math.max(15, Math.round(W / 20))}}px "Segoe UI", Arial`;
  const titleLines = wrapText(active.caption || CFG.topic, cardW - 36, titleFont).slice(0, 3);
  ctx.fillStyle = th.text;
  ctx.font = titleFont;
  let ty = cardY + 34;
  for (const ln of titleLines) {{
    ctx.fillText(ln, cardX + 18, ty);
    ty += Math.max(22, Math.round(W / 16));
  }}
  ctx.restore();

  // 4. Animated Speaking Character (lip-sync + gestures)
  const charX = isPortrait ? Math.round(W * 0.5) : Math.round(W * 0.80);
  const charY = isPortrait ? Math.round(H * 0.64) : Math.round(H * 0.48);
  const charScale = Math.max(0.85, Math.min(1.6, W / 340));
  drawCharacter(charX, charY, charScale, clampedT, true);

  // 5. Audio Waveform Pulse next to character
  ctx.fillStyle = th.accent;
  for (let i = 0; i < 9; i++) {{
    const wh = (6 + Math.abs(Math.sin(clampedT * 12 + i * 0.7)) * 20) * (W / 360);
    const wx = charX - 54 * charScale + i * 13 * charScale;
    const wy = charY + 76 * charScale - wh / 2;
    roundRect(wx, wy, 6 * charScale, wh, 3);
    ctx.fill();
  }}

  // 6. Bottom Subtitle / Beat Text + Progress Bar
  const subFont = `600 ${{Math.max(13, Math.round(W / 24))}}px "Segoe UI", Arial`;
  const subLines = wrapText(active.text || active.caption || CFG.topic, W - 48, subFont).slice(0, 3);
  const subH = Math.max(54, subLines.length * 22 + 22);
  const subY = H - subH - 20;
  ctx.fillStyle = "rgba(11, 30, 54, 0.86)";
  roundRect(14, subY, W - 28, subH, 12);
  ctx.fill();
  ctx.fillStyle = "#FFFFFF";
  ctx.font = subFont;
  let sy = subY + 24;
  for (const ln of subLines) {{
    ctx.fillText(ln, 26, sy);
    sy += 21;
  }}

  // Bottom progress bar
  ctx.fillStyle = "rgba(255,255,255,0.2)";
  ctx.fillRect(14, H - 10, W - 28, 4);
  ctx.fillStyle = th.accent2;
  ctx.fillRect(14, H - 10, Math.round((W - 28) * (clampedT / dur)), 4);
}};

window.__renderAt(0);
</script>
</body>
</html>"""


async def render_scene_html_to_mp4(
    *,
    scene_html: str,
    width: int,
    height: int,
    duration_s: float,
    output_mp4: Path,
    fps: int = 20,
) -> bool:
    """Render <scene_html> frame-by-frame via Headless Chrome CDP -> FFmpeg pipe. Returns True on success."""
    chrome_exe = find_chrome_executable()
    if not chrome_exe:
        return False

    try:
        import nodriver as uc  # type: ignore[import-not-found]
    except ImportError:
        return False

    ffmpeg = get_ffmpeg_exe()
    async def _capture_loop() -> bool:
        total_frames = max(20, int(round(duration_s * fps)))
        cmd_ff = [
            ffmpeg, "-y",
            "-f", "image2pipe",
            "-vcodec", "png",
            "-framerate", str(fps),
            "-i", "-",
            "-r", "24",
            "-c:v", "libx264",
            "-pix_fmt", "yuv420p",
            "-t", f"{duration_s:.2f}",
            str(output_mp4),
        ]
        ff_proc = subprocess.Popen(
            cmd_ff,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        browser = None
        try:
            browser = await uc.start(
                headless=True,
                no_sandbox=True,
                browser_executable_path=chrome_exe,
                browser_args=[
                    f"--window-size={width},{height}",
                    "--disable-gpu",
                    "--hide-scrollbars",
                ],
            )
            page = await browser.get(html_path.resolve().as_uri())
            await page.set_window_size(left=0, top=0, width=width, height=height)
            await asyncio.sleep(0.3)

            for i in range(total_frames):
                t = i / float(fps)
                await page.evaluate(f"window.__renderAt({t:.4f})")
                b64_png = await page.send(uc.cdp.page.capture_screenshot(format_="png"))
                png_bytes = base64.b64decode(b64_png)
                if ff_proc.stdin:
                    ff_proc.stdin.write(png_bytes)
            if ff_proc.stdin:
                ff_proc.stdin.close()
            ff_proc.wait(timeout=60)
            return ff_proc.returncode == 0 and output_mp4.exists()
        except Exception:
            try:
                ff_proc.kill()
            except Exception:
                pass
            return False
        finally:
            if browser is not None:
                try:
                    browser.stop()
                except Exception:
                    pass

    def _run_on_proactor_thread() -> bool:
        loop = asyncio.ProactorEventLoop() if os.name == "nt" else asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            return loop.run_until_complete(_capture_loop())
        finally:
            loop.close()

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        html_path = tmp_dir / "scene.html"
        html_path.write_text(scene_html, encoding="utf-8")
        return await asyncio.to_thread(_run_on_proactor_thread)
