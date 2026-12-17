"""Browser driver operating headless Chromium via nodriver / CDP."""

from __future__ import annotations

import asyncio
import json
import sys
import threading
from typing import Any, Callable

import httpx

from muse2api.drivers.base import BaseDriver
from muse2api.drivers.browser.dom import detect_chrome_executable, normalize_cookies_for_cdp


class BrowserDriver(BaseDriver):
    """Manages a shared Chromium process with isolated contexts per account."""

    name = "browser"

    def __init__(self, headless: bool = True) -> None:
        self.headless = headless
        self._browser: Any = None
        self._chrome_path: str | None = detect_chrome_executable()
        self._contexts: dict[str, Any] = {}
        self._proactor_loop: asyncio.AbstractEventLoop | None = None
        self._proactor_thread: threading.Thread | None = None

    def _get_proactor_loop(self) -> asyncio.AbstractEventLoop:
        if self._proactor_loop is not None and not self._proactor_loop.is_closed():
            return self._proactor_loop
        ready = threading.Event()
        loop_holder: list[asyncio.AbstractEventLoop] = []

        def runner() -> None:
            loop = asyncio.ProactorEventLoop() if sys.platform == "win32" else asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop_holder.append(loop)
            ready.set()
            loop.run_forever()

        t = threading.Thread(target=runner, daemon=True, name="tk-studio-proactor")
        t.start()
        ready.wait(timeout=5.0)
        self._proactor_thread = t
        self._proactor_loop = loop_holder[0]
        return self._proactor_loop

    async def _run_on_proactor(self, coro: Any) -> Any:
        current_loop = asyncio.get_running_loop()
        if sys.platform != "win32" or isinstance(current_loop, asyncio.ProactorEventLoop):
            return await coro
        target_loop = self._get_proactor_loop()
        fut = asyncio.run_coroutine_threadsafe(coro, target_loop)
        return await asyncio.wrap_future(fut)

    async def startup(self) -> None:
        self._chrome_path = detect_chrome_executable()

    async def shutdown(self) -> None:
        if self._browser is not None:
            try:
                self._browser.stop()
            except Exception:
                pass
            self._browser = None
        if self._proactor_loop is not None and not self._proactor_loop.is_closed():
            self._proactor_loop.call_soon_threadsafe(self._proactor_loop.stop)
        self._contexts.clear()

    async def health(self) -> dict[str, Any]:
        return {
            "driver": self.name,
            "ready": self._chrome_path is not None,
            "chrome_found": self._chrome_path is not None,
            "chrome_path": self._chrome_path,
            "browser_running": self._browser is not None,
            "active_contexts": len(self._contexts),
        }

    async def _ensure_browser(self, proxy_url: str | None = None) -> Any:
        if self._browser is not None:
            return self._browser
        if not self._chrome_path:
            raise RuntimeError("Không tìm thấy trình duyệt Chrome/Edge trên máy để chạy BrowserDriver.")
        import tempfile
        from pathlib import Path
        import nodriver as uc

        user_data_dir = str(Path(tempfile.gettempdir()) / "tk_studio_chrome_profile")
        args = ["--disable-gpu", "--no-first-run", "--no-default-browser-check", "--mute-audio"]
        if self.headless:
            args.append("--headless=new")
        if proxy_url:
            args.append(f"--proxy-server={proxy_url}")
        self._browser = await uc.start(
            headless=self.headless,
            browser_executable_path=self._chrome_path,
            user_data_dir=user_data_dir,
            no_sandbox=True,
            browser_args=args,
        )
        return self._browser

    async def _open_muse_thread(self, cookies: list[dict[str, Any]], proxy_url: str | None = None) -> Any:
        import nodriver.cdp as cdp

        norm_cookies = normalize_cookies_for_cdp(cookies)
        if not norm_cookies:
            raise RuntimeError("Tài khoản Muse.ai chưa có Cookie hợp lệ. Vui lòng kết nối lại Cookie.")
        browser = await self._ensure_browser(proxy_url=proxy_url)
        page = await browser.get("about:blank")
        for c in norm_cookies:
            try:
                await page.send(
                    cdp.network.set_cookie(
                        name=c["name"],
                        value=c["value"],
                        url="https://muse.ai/",
                        domain=c["domain"],
                        path=c["path"],
                        secure=True,
                    )
                )
            except Exception:
                pass
        await page.get("https://muse.ai/thread/new")
        await asyncio.sleep(3.5)

        current_url = str(getattr(page, "url", "") or "")
        if "login" in current_url or "signin" in current_url:
            raise RuntimeError("Cookie Muse.ai đã hết hạn (bị chuyển hướng về trang đăng nhập). Vui lòng nạp lại Cookie.")
        return page

    async def _attach_reference_images(self, page: Any, refs_b64: list[str]) -> list[str]:
        """Write base64 reference images to temp PNGs and attach via <input type='file'>."""
        if not refs_b64:
            return []
        import base64
        import tempfile
        from pathlib import Path

        temp_paths: list[str] = []
        for idx, b64 in enumerate(refs_b64[:4]):
            raw = b64.split(",", 1)[-1]
            p = Path(tempfile.gettempdir()) / f"tk_studio_ref_{idx}.png"
            p.write_bytes(base64.b64decode(raw))
            temp_paths.append(str(p))

        file_input = None
        for _ in range(3):
            try:
                file_input = await page.select("input[type='file']", timeout=2)
                if file_input:
                    break
            except Exception:
                await asyncio.sleep(0.5)
        if file_input:
            await file_input.send_file(*temp_paths)
            await asyncio.sleep(3.5)
        return temp_paths

    async def _submit_prompt_and_wait_media(
        self,
        *,
        prompt: str,
        media_kind: str,
        cookies: list[dict[str, Any]],
        proxy_url: str | None = None,
        refs_b64: list[str] | None = None,
        timeout_s: float = 90.0,
        progress_cb: Callable[[int, str], Any] | None = None,
    ) -> bytes:
        if progress_cb:
            await progress_cb(20, "Đang mở phiên Muse.ai...")
        page = await self._open_muse_thread(cookies, proxy_url=proxy_url)

        if refs_b64:
            if progress_cb:
                await progress_cb(28, f"Đang đính kèm {len(refs_b64[:4])} ảnh tham chiếu...")
            await self._attach_reference_images(page, refs_b64)

        # Snapshot existing image/video URLs AFTER attaching refs (JSON.stringify avoids nodriver list-pair quirks)
        existing_js = """
        JSON.stringify((() => {
            const urls = new Set();
            document.querySelectorAll('img, video, source').forEach(el => {
                const s = el.currentSrc || el.src || '';
                if (s) urls.add(s);
            });
            return Array.from(urls);
        })())
        """
        raw_before = await page.evaluate(existing_js)
        before_urls = set(json.loads(raw_before) if isinstance(raw_before, str) else [])

        if progress_cb:
            await progress_cb(35, "Đang nhập prompt lên Muse.ai...")

        # Locate composer input (poll up to 10s for React hydration)
        input_el = None
        for _ in range(5):
            for selector in ["textarea", "[contenteditable='true']", "[role='textbox']", "input[type='text']"]:
                try:
                    input_el = await page.select(selector, timeout=1)
                    if input_el:
                        break
                except Exception:
                    continue
            if input_el:
                break
            await asyncio.sleep(1.5)

        if not input_el:
            title = await page.evaluate("document.title") or ""
            url = str(getattr(page, "url", "") or "")
            raise RuntimeError(
                f"Không tìm thấy ô nhập prompt trên muse.ai (URL: {url}, Title: {title}). "
                "Vui lòng kiểm tra Cookie Muse.ai, bật Proxy/VPN, hoặc nhập Gemini API Key trong mục Settings."
            )

        await input_el.click()
        await input_el.send_keys(prompt)
        await asyncio.sleep(0.3)

        # Submit via Enter keydown + button fallback
        await page.evaluate("""
        (() => {
            const el = document.activeElement;
            if (el) {
                el.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true }));
            }
            const btn = document.querySelector('button[type="submit"], button[aria-label*="Send" i], button[aria-label*="Submit" i]');
            if (btn && !btn.disabled) btn.click();
        })()
        """)

        # Snapshot any attachment URLs rendered inside the user's sent message bubble so we never return them as output
        if refs_b64:
            await asyncio.sleep(2.0)
            raw_after_send = await page.evaluate(existing_js)
            if isinstance(raw_after_send, str):
                before_urls.update(json.loads(raw_after_send))

        if progress_cb:
            await progress_cb(45, "Đang chờ Muse.ai render...")

        poll_js = """
        JSON.stringify((() => {
            const imgs = Array.from(document.querySelectorAll('img'))
                .filter(i => (i.naturalWidth || 0) >= 128 && /^(https?:|blob:|data:image\/)/.test(i.currentSrc || i.src || ''))
                .map(i => i.currentSrc || i.src);
            const vids = Array.from(document.querySelectorAll('video'))
                .filter(v => {
                    const s = v.currentSrc || v.src || (v.querySelector('source') && v.querySelector('source').src) || '';
                    if (!/^(https?:|blob:)/.test(s)) return false;
                    if (/(mascot|avatar|loading|spinner|orb|idle|welcome|loop|laptop|typing)/i.test(s)) return false;
                    // Reject all Muse mascot/UI animations: require native video controls OR explicit .mp4/.webm/.mov URL
                    const hasVideoExt = /\.(?:mp4|webm|mov|m4v)(?:[?#]|$)/i.test(s);
                    if (!v.controls && !hasVideoExt) return false;
                    return (v.videoWidth || 0) >= 200 || hasVideoExt;
                })
                .map(v => v.currentSrc || v.src || (v.querySelector('source') && v.querySelector('source').src) || '');
            return { imgs, vids };
        })())
        """
        elapsed = 0.0
        target_url: str | None = None
        clicked_thumbs: set[str] = set()
        while elapsed < timeout_s:
            await asyncio.sleep(2.5)
            elapsed += 2.5
            if progress_cb:
                pct = min(90, 45 + int((elapsed / timeout_s) * 45))
                await progress_cb(pct, f"Đang xử lý trên Muse.ai ({int(elapsed)}s)...")
            raw_found = await page.evaluate(poll_js)
            found = json.loads(raw_found) if isinstance(raw_found, str) else {}
            if not isinstance(found, dict):
                found = {}

            if media_kind == "video":
                # 1. Check direct <video> elements
                for u in reversed(found.get("vids", [])):
                    if u not in before_urls:
                        target_url = u
                        break
                if target_url:
                    break
                # 2. Muse renders video attachments as a clickable thumbnail with a duration badge
                new_imgs = [u for u in found.get("imgs", []) if u not in before_urls and u not in clicked_thumbs]
                if new_imgs:
                    thumb_url = new_imgs[-1]
                    clicked_thumbs.add(thumb_url)
                    revealed_url = await page.evaluate(
                        f"""
                        (async () => {{
                            const imgs = Array.from(document.querySelectorAll('img'));
                            const target = imgs.find(i => (i.currentSrc || i.src) === {json.dumps(thumb_url)});
                            if (target) {{
                                target.click();
                                await new Promise(r => setTimeout(r, 1800));
                            }}
                            const vids = Array.from(document.querySelectorAll('video'));
                            for (let i = vids.length - 1; i >= 0; i--) {{
                                const v = vids[i];
                                const s = v.currentSrc || v.src || (v.querySelector('source') && v.querySelector('source').src) || '';
                                if (/^(https?:|blob:)/.test(s) && !/(mascot|avatar|loading|spinner|orb|idle|welcome|laptop|typing)/i.test(s)) {{
                                    if (v.controls || /\.(?:mp4|webm|mov|m4v)(?:[?#]|$)/i.test(s) || v.closest('[role="dialog"], [class*="modal" i], [class*="lightbox" i]')) {{
                                        return s;
                                    }}
                                }}
                            }}
                            // Close image-only lightbox so polling can continue
                            const closeBtn = document.querySelector('button[aria-label*="close" i], button svg path[d*="M18 6"]')?.closest('button');
                            if (closeBtn) closeBtn.click();
                            return '';
                        }})()
                        """,
                        await_promise=True,
                    )
                    if isinstance(revealed_url, str) and revealed_url and revealed_url not in before_urls:
                        target_url = revealed_url
                        break
            else:
                for u in reversed(found.get("imgs", [])):
                    if u not in before_urls:
                        target_url = u
                        break
                if target_url:
                    break

        if not target_url:
            try:
                await page.save_screenshot("data/last_muse_debug.png")
            except Exception:
                pass
            body_snippet = (await page.evaluate("document.body ? document.body.innerText.slice(0, 220) : ''") or "").replace("\n", " ").strip()
            cur_url = str(getattr(page, "url", "") or "")
            raise RuntimeError(
                f"Muse.ai không trả về {media_kind} sau {int(timeout_s)}s (URL: {cur_url}). "
                f"Nội dung trang: {body_snippet or 'trống'}"
            )

        if progress_cb:
            await progress_cb(95, "Đang tải kết quả về máy...")

        # Pause any playing video in headless Chrome and release the lightbox
        try:
            await page.evaluate("document.querySelectorAll('video, audio').forEach(m => { m.pause(); m.muted = true; })")
        except Exception:
            pass

        if target_url.startswith("data:image/"):
            import base64
            return base64.b64decode(target_url.split(",", 1)[1])

        if target_url.startswith("blob:"):
            import base64
            b64_data = await page.evaluate(
                f"""
                (async () => {{
                    const res = await fetch({json.dumps(target_url)});
                    const buf = await res.arrayBuffer();
                    const bytes = new Uint8Array(buf);
                    let bin = '';
                    const chunk = 0x8000;
                    for (let i = 0; i < bytes.length; i += chunk) {{
                        bin += String.fromCharCode.apply(null, bytes.subarray(i, i + chunk));
                    }}
                    return btoa(bin);
                }})()
                """,
                await_promise=True,
            )
            if isinstance(b64_data, str) and b64_data:
                return base64.b64decode(b64_data)
            raise RuntimeError(f"Không thể đọc dữ liệu blob từ Muse.ai: {target_url}")

        if not target_url.startswith(("http://", "https://")):
            raise RuntimeError(f"URL media không hợp lệ từ Muse.ai: {target_url}")

        cookie_header = "; ".join(f"{c['name']}={c['value']}" for c in normalize_cookies_for_cdp(cookies))
        async with httpx.AsyncClient(proxy=proxy_url, timeout=45.0, follow_redirects=True) as client:
            resp = await client.get(target_url, headers={"Cookie": cookie_header})
            resp.raise_for_status()
            return resp.content

    async def generate_image(
        self,
        *,
        prompt: str,
        aspect_ratio: str,
        style: str,
        cookies: list[dict[str, Any]],
        proxy_url: str | None = None,
        refs_b64: list[str] | None = None,
        progress_cb: Callable[[int, str], Any] | None = None,
    ) -> bytes:
        caller_loop = asyncio.get_running_loop()

        async def safe_cb(pct: int, msg: str) -> None:
            if progress_cb:
                fut = asyncio.run_coroutine_threadsafe(progress_cb(pct, msg), caller_loop)
                await asyncio.wrap_future(fut)

        full_prompt = f"Generate an image ({aspect_ratio}, style: {style}): {prompt}"
        return await self._run_on_proactor(
            self._submit_prompt_and_wait_media(
                prompt=full_prompt,
                media_kind="image",
                cookies=cookies,
                proxy_url=proxy_url,
                refs_b64=refs_b64,
                timeout_s=90.0,
                progress_cb=safe_cb if progress_cb else None,
            )
        )

    async def generate_video(
        self,
        *,
        prompt: str,
        aspect_ratio: str,
        duration_s: float = 8.0,
        cookies: list[dict[str, Any]],
        proxy_url: str | None = None,
        refs_b64: list[str] | None = None,
        progress_cb: Callable[[int, str], Any] | None = None,
    ) -> bytes:
        caller_loop = asyncio.get_running_loop()

        async def safe_cb(pct: int, msg: str) -> None:
            if progress_cb:
                fut = asyncio.run_coroutine_threadsafe(progress_cb(pct, msg), caller_loop)
                await asyncio.wrap_future(fut)

        sec = max(1, int(round(duration_s)))
        full_prompt = (
            f"Generate a strictly {sec}-second video ({aspect_ratio}, exact duration: {sec} seconds long — "
            f"ensure the final MP4 video is strictly {sec} seconds): {prompt}"
        )
        return await self._run_on_proactor(
            self._submit_prompt_and_wait_media(
                prompt=full_prompt,
                media_kind="video",
                cookies=cookies,
                proxy_url=proxy_url,
                refs_b64=refs_b64,
                timeout_s=120.0,
                progress_cb=safe_cb if progress_cb else None,
            )
        )

    async def chat_complete(
        self,
        *,
        model: str,
        messages: list[dict[str, str]],
        account_id: str | None = None,
        cookies: list[dict[str, Any]] | None = None,
        proxy_url: str | None = None,
    ) -> dict[str, Any]:
        page = await self._run_on_proactor(self._open_muse_thread(cookies or [], proxy_url=proxy_url))
        ctx_key = account_id or "default"
        self._contexts[ctx_key] = {"cookie_count": len(cookies or []), "connected": True}
        last_user = next((m["content"] for m in reversed(messages) if m.get("role") == "user"), "")
        _ = page
        return {
            "content": f"[browser:{model}] Connected on muse.ai context '{ctx_key}'. Prompt: {last_user}",
            "finish_reason": "stop",
            "usage": {"prompt_tokens": len(last_user.split()), "completion_tokens": 12, "total_tokens": len(last_user.split()) + 12},
        }
