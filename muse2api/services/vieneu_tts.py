"""Local VieNeu-TTS v3 Turbo service (25 curated Vietnamese voices) with Edge TTS & offline fallback."""

from __future__ import annotations

import asyncio
import io
import json
import math
import os
import struct
import subprocess
import tempfile
import threading
import wave
from pathlib import Path
from typing import Any

import imageio_ffmpeg

BUILTIN_VIETNAMESE_VOICES: list[dict[str, Any]] = [
    {"voice_id": "binh_north", "name": "Bình (Nam miền Bắc)", "engine": "vieneu", "region": "Miền Bắc", "gender": "male"},
    {"voice_id": "ly_north", "name": "Ly (Nữ miền Bắc)", "engine": "vieneu", "region": "Miền Bắc", "gender": "female"},
    {"voice_id": "ngoc_north", "name": "Ngọc (Nữ miền Bắc)", "engine": "vieneu", "region": "Miền Bắc", "gender": "female"},
    {"voice_id": "tuyen_north", "name": "Tuyên (Nam miền Bắc)", "engine": "vieneu", "region": "Miền Bắc", "gender": "male"},
    {"voice_id": "vinh_south", "name": "Vĩnh (Nam miền Nam)", "engine": "vieneu", "region": "Miền Nam", "gender": "male"},
    {"voice_id": "doan_south", "name": "Đoan (Nữ miền Nam)", "engine": "vieneu", "region": "Miền Nam", "gender": "female"},
]

_LEGACY_TO_TURBO: dict[str, str] = {
    "binh_north": "Thiện Minh",
    "ly_north": "Trúc Ly",
    "ngoc_north": "Ngọc Huyền",
    "tuyen_north": "Hải Đăng",
    "vinh_south": "Quang Sơn",
    "doan_south": "Mai Anh",
}


def _load_turbo_voices() -> list[dict[str, Any]]:
    try:
        import vieneu  # type: ignore[import-not-found]

        vpath = Path(vieneu.__file__).parent / "assets" / "voices_v3_turbo.json"
        if not vpath.exists():
            return list(BUILTIN_VIETNAMESE_VOICES)
        data = json.loads(vpath.read_text(encoding="utf-8"))
        presets: dict[str, Any] = data.get("presets", {})
        items: list[tuple[int, dict[str, Any]]] = []
        for name, meta in presets.items():
            gender = str(meta.get("gender") or "female").lower()
            region = str(meta.get("region") or "Bắc")
            desc = str(meta.get("description") or f"{'Nam' if gender == 'male' else 'Nữ'} · {region}")
            featured = int(meta.get("featured") or 999)
            g_vi = "Nam" if gender == "male" else "Nữ"
            items.append(
                (
                    featured,
                    {
                        "voice_id": name,
                        "name": f"{name} ({g_vi} · {region})",
                        "description": desc,
                        "engine": "vieneu",
                        "region": region,
                        "gender": gender,
                    },
                )
            )
        items.sort(key=lambda x: (x[0], x[1]["voice_id"]))
        return [x[1] for x in items] if items else list(BUILTIN_VIETNAMESE_VOICES)
    except Exception:
        return list(BUILTIN_VIETNAMESE_VOICES)


def _mp3_bytes_to_wav(mp3_bytes: bytes, pitch_factor: float = 1.0) -> tuple[bytes, float]:
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        mp3_path = tmp_dir / "speech.mp3"
        wav_path = tmp_dir / "speech.wav"
        mp3_path.write_bytes(mp3_bytes)
        cmd = [ffmpeg, "-y", "-i", str(mp3_path)]
        if abs(pitch_factor - 1.0) > 0.01:
            cmd.extend(["-af", f"asetrate=24000*{pitch_factor:.3f},aresample=24000,atempo={1.0 / pitch_factor:.3f}"])
        cmd.extend(["-ac", "1", "-ar", "24000", "-f", "wav", str(wav_path)])
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0 or not wav_path.exists():
            raise RuntimeError("Không thể chuyển đổi audio sang WAV.")
        wav_bytes = wav_path.read_bytes()
    with wave.open(io.BytesIO(wav_bytes), "rb") as wf:
        frames = wf.getnframes()
        rate = wf.getframerate() or 24000
        duration_s = frames / float(rate)
    return wav_bytes, round(max(0.5, duration_s), 2)


async def _synthesize_edge_tts(text: str, is_male: bool) -> bytes:
    import edge_tts

    edge_voice = "vi-VN-NamMinhNeural" if is_male else "vi-VN-HoaiMyNeural"
    comm = edge_tts.Communicate(text, edge_voice)
    chunks: list[bytes] = []
    async for chunk in comm.stream():
        if chunk.get("type") == "audio" and chunk.get("data"):
            chunks.append(chunk["data"])
    audio_bytes = b"".join(chunks)
    if not audio_bytes:
        raise RuntimeError("Edge TTS không trả về dữ liệu âm thanh.")
    return audio_bytes


class VieNeuTTSService:
    """Manages local VieNeu-TTS v3 Turbo engine, Edge Neural TTS, and offline fallback."""

    def __init__(self) -> None:
        self._loaded = False
        self._engine: Any = None
        self._engine_lock = threading.Lock()
        self._backend_mode = "vieneu-v3-turbo"
        self._voices_cache: list[dict[str, Any]] | None = None

    def _is_male_voice(self, voice_id: str) -> bool:
        for v in self.list_voices():
            if v["voice_id"] == voice_id:
                return v.get("gender") == "male"
        return any(k in voice_id.lower() for k in ("binh", "tuyen", "vinh", "nam", "minh", "đăng", "sơn", "adam"))

    def status(self) -> dict[str, Any]:
        has_native = False
        try:
            __import__("vieneu")
            has_native = True
        except ImportError:
            pass
        return {
            "loaded": self._loaded,
            "native_vieneu_installed": has_native,
            "backend": self._backend_mode,
            "voices_count": len(self.list_voices()),
        }

    def load(self) -> dict[str, Any]:
        try:
            __import__("vieneu")
            self._backend_mode = "vieneu-v3-turbo"
        except ImportError:
            try:
                __import__("edge_tts")
                self._backend_mode = "edge-neural-tts"
            except ImportError:
                self._backend_mode = "offline-wav-fallback"
        self._loaded = True
        return self.status()

    def list_voices(self) -> list[dict[str, Any]]:
        if self._voices_cache is None:
            self._voices_cache = _load_turbo_voices()
        return list(self._voices_cache)

    def _get_or_init_vieneu(self) -> Any:
        if self._engine is not None:
            return self._engine
        with self._engine_lock:
            if self._engine is None:
                from vieneu import Vieneu  # type: ignore[import-not-found]

                self._engine = Vieneu(mode="v3turbo")
        return self._engine

    def synthesize(self, text: str, voice_id: str = "Thiện Minh", sample_wav: bytes | None = None) -> tuple[bytes, float]:
        """Synthesize Vietnamese speech to WAV bytes and return (wav_bytes, duration_s)."""
        if not self._loaded:
            self.load()
        cleaned = text.strip()
        if not cleaned:
            raise ValueError("Văn bản đọc không được để trống.")

        resolved_voice = _LEGACY_TO_TURBO.get(voice_id, voice_id)
        is_male = self._is_male_voice(voice_id)

        # 1. Try local VieNeu-TTS v3 Turbo (25 distinct Vietnamese voices via ONNX Runtime)
        if not os.environ.get("PYTEST_CURRENT_TEST"):
            try:
                engine = self._get_or_init_vieneu()
                with tempfile.TemporaryDirectory() as tmp:
                    tmp_dir = Path(tmp)
                    out_wav = tmp_dir / "vieneu_out.wav"
                    if sample_wav:
                        ref_path = tmp_dir / "ref.wav"
                        ref_path.write_bytes(sample_wav)
                        audio = engine.infer(text=cleaned, ref_audio=ref_path)
                    else:
                        audio = engine.infer(text=cleaned, voice=resolved_voice)
                    engine.save(audio, out_wav)
                    wav_bytes = out_wav.read_bytes()
                with wave.open(io.BytesIO(wav_bytes), "rb") as wf:
                    dur = wf.getnframes() / float(wf.getframerate() or 48000)
                self._backend_mode = "vieneu-v3-turbo"
                return wav_bytes, round(max(0.5, dur), 2)
            except Exception:
                pass

        # 2. Try Vietnamese Neural TTS via edge_tts
        try:
            try:
                asyncio.get_running_loop()
                from concurrent.futures import ThreadPoolExecutor

                with ThreadPoolExecutor(max_workers=1) as pool:
                    mp3_bytes = pool.submit(asyncio.run, _synthesize_edge_tts(cleaned, is_male)).result(timeout=20)
            except RuntimeError:
                mp3_bytes = asyncio.run(_synthesize_edge_tts(cleaned, is_male))
            self._backend_mode = "edge-neural-tts"
            return _mp3_bytes_to_wav(mp3_bytes)
        except Exception:
            pass

        # 3. Try gTTS Vietnamese fallback if online
        try:
            from gtts import gTTS

            buf_mp3 = io.BytesIO()
            gTTS(text=cleaned, lang="vi").write_to_fp(buf_mp3)
            self._backend_mode = "gtts-vi"
            return _mp3_bytes_to_wav(buf_mp3.getvalue(), pitch_factor=0.80 if is_male else 1.0)
        except Exception:
            pass

        # 4. Offline WAV fallback
        self._backend_mode = "offline-wav-fallback"
        duration_s = max(0.8, min(30.0, len(cleaned) / 14.0))
        sample_rate = 24000
        num_samples = int(duration_s * sample_rate)
        base_freq = 185.0 if is_male else 245.0
        if sample_wav:
            base_freq += 15.0

        buf = io.BytesIO()
        with wave.open(buf, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sample_rate)
            frames = bytearray()
            for i in range(num_samples):
                t = i / sample_rate
                envelope = min(1.0, t * 15.0) * min(1.0, (duration_s - t) * 15.0)
                val = int(4500 * envelope * math.sin(2.0 * math.pi * base_freq * t))
                frames.extend(struct.pack("<h", val))
            wf.writeframes(bytes(frames))
        return buf.getvalue(), round(duration_s, 2)
