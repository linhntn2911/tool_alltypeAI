"""FFmpeg-based video probing, continuous narration merge, dubbing, and SRT generation."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import Any

import imageio_ffmpeg


def get_ffmpeg_exe() -> str:
    return imageio_ffmpeg.get_ffmpeg_exe()


def _fmt_srt_ts(seconds: float) -> str:
    ms_total = max(0, int(round(seconds * 1000)))
    hrs, rem = divmod(ms_total, 3600_000)
    mins, rem = divmod(rem, 60_000)
    secs, ms = divmod(rem, 1000)
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{ms:03d}"


def split_narration_to_captions(text: str, total_duration_s: float) -> str:
    """Split narration text into SRT subtitle blocks proportional to sentence length."""
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text.strip()) if s.strip()]
    if not sentences:
        return ""
    total_chars = sum(len(s) for s in sentences) or 1
    cursor = 0.0
    blocks: list[str] = []
    for idx, sentence in enumerate(sentences, start=1):
        share = (len(sentence) / total_chars) * max(0.5, total_duration_s)
        end = min(total_duration_s, cursor + share) if idx < len(sentences) else total_duration_s
        blocks.append(f"{idx}\n{_fmt_srt_ts(cursor)} --> {_fmt_srt_ts(end)}\n{sentence}\n")
        cursor = end
    return "\n".join(blocks)


def probe_duration_seconds(media_path: Path) -> float:
    """Probe media duration via ffmpeg stderr output."""
    ffmpeg = get_ffmpeg_exe()
    proc = subprocess.run(
        [ffmpeg, "-i", str(media_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    match = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", proc.stderr or "")
    if not match:
        return 0.0
    h, m, s = int(match.group(1)), int(match.group(2)), float(match.group(3))
    return h * 3600 + m * 60 + s


def merge_videos_with_continuous_narration(
    *,
    video_paths: list[Path],
    audio_path: Path | None,
    output_path: Path,
    narration_text: str = "",
) -> dict[str, Any]:
    """Concatenate video clips and optionally mux continuous narration audio + SRT."""
    if not video_paths:
        raise ValueError("Danh sách video đầu vào trống.")
    ffmpeg = get_ffmpeg_exe()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    concat_list = output_path.with_suffix(".concat.txt")
    concat_lines = [f"file '{p.resolve().as_posix()}'" for p in video_paths]
    concat_list.write_text("\n".join(concat_lines), encoding="utf-8")

    try:
        merged_video = output_path.with_suffix(".tmp_vid.mp4") if audio_path else output_path
        cmd_concat = [
            ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list),
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-an", str(merged_video),
        ]
        res = subprocess.run(cmd_concat, capture_output=True, text=True)
        if res.returncode != 0:
            raise RuntimeError(f"FFmpeg concat thất bại: {res.stderr[-300:]}")

        if audio_path and audio_path.exists():
            cmd_mux = [
                ffmpeg, "-y", "-i", str(merged_video), "-i", str(audio_path),
                "-c:v", "copy", "-c:a", "aac", "-shortest", str(output_path),
            ]
            res2 = subprocess.run(cmd_mux, capture_output=True, text=True)
            if merged_video.exists():
                merged_video.unlink()
            if res2.returncode != 0:
                raise RuntimeError(f"FFmpeg mux audio thất bại: {res2.stderr[-300:]}")

        dur = probe_duration_seconds(output_path)
        srt_path: Path | None = None
        if narration_text.strip():
            srt_content = split_narration_to_captions(narration_text, dur or 5.0)
            srt_path = output_path.with_suffix(".srt")
            srt_path.write_text(srt_content, encoding="utf-8")

        return {
            "output_path": str(output_path),
            "duration_s": dur,
            "srt_path": str(srt_path) if srt_path else None,
        }
    finally:
        if concat_list.exists():
            concat_list.unlink()


def dub_video_file(*, video_path: Path, audio_path: Path, output_path: Path) -> dict[str, Any]:
    """Replace or mux audio track onto an existing video file."""
    ffmpeg = get_ffmpeg_exe()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        ffmpeg, "-y", "-i", str(video_path), "-i", str(audio_path),
        "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-shortest", str(output_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg dubbing thất bại: {res.stderr[-300:]}")
    return {"output_path": str(output_path), "duration_s": probe_duration_seconds(output_path)}
