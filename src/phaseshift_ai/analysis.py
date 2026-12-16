from __future__ import annotations

import asyncio
import os
from pathlib import Path

import librosa
import numpy as np


class AnalysisError(ValueError):
    pass


def _allowed_audio_path(value: str) -> Path:
    root_value = os.environ.get("PHASESHIFT_LIBRARY_ROOT", "").strip()
    if not root_value:
        raise AnalysisError("The desktop application has not configured its audio-library directory.")
    root = Path(root_value).expanduser().resolve()
    candidate = Path(value).expanduser().resolve()
    try:
        candidate.relative_to(root)
    except ValueError as exc:
        raise AnalysisError("Audio analysis is restricted to files inside the PHASESHIFT library.") from exc
    if not candidate.is_file():
        raise AnalysisError("The requested library audio file does not exist.")
    if candidate.suffix.lower() not in {".wav", ".mp3", ".aif", ".aiff", ".m4a", ".aac", ".flac", ".ogg", ".opus"}:
        raise AnalysisError("Unsupported audio format.")
    return candidate


def _analyse(path: Path) -> dict:
    try:
        y, sr = librosa.load(path, sr=22050, mono=True)
    except Exception as exc:
        raise AnalysisError(f"Could not decode audio: {exc}") from exc
    if y.size < sr * 8:
        raise AnalysisError("The audio file is too short to analyse reliably (minimum 8 seconds).")
    duration = float(librosa.get_duration(y=y, sr=sr))
    tempo, beat_frames = librosa.beat.beat_track(y=y, sr=sr, units="frames", trim=False)
    tempo_value = float(np.asarray(tempo).reshape(-1)[0])
    beat_times = librosa.frames_to_time(beat_frames, sr=sr)
    onset_env = librosa.onset.onset_strength(y=y, sr=sr)
    tempo_candidates = librosa.feature.tempo(onset_envelope=onset_env, sr=sr, aggregate=None)
    chroma = librosa.feature.chroma_cqt(y=y, sr=sr)
    chroma_mean = np.mean(chroma, axis=1)
    names = ["C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B"]
    key_index = int(np.argmax(chroma_mean))
    ordered = np.sort(chroma_mean)
    key_confidence = float((ordered[-1] - ordered[-2]) / max(ordered[-1], 1e-9))
    rms = librosa.feature.rms(y=y)[0]
    rms_mean = float(np.mean(rms))
    rms_std = float(np.std(rms))
    # Coarse energy curve: useful for browsing, not a claim of semantic section recognition.
    hop = 512
    frame_times = librosa.frames_to_time(np.arange(len(rms)), sr=sr, hop_length=hop)
    bucket_seconds = 8.0
    energy_curve = []
    for start in np.arange(0, duration, bucket_seconds):
        mask = (frame_times >= start) & (frame_times < start + bucket_seconds)
        if np.any(mask):
            energy_curve.append({"time_seconds": round(float(start), 2), "energy": round(float(np.mean(rms[mask])), 5)})
    return {
        "duration_seconds": round(duration, 3),
        "bpm": round(tempo_value, 2) if np.isfinite(tempo_value) else None,
        "bpm_candidates": [round(float(x), 2) for x in np.asarray(tempo_candidates).reshape(-1)[:5] if np.isfinite(x)],
        "beat_times_seconds": [round(float(x), 4) for x in beat_times[:20000]],
        "first_beat_seconds": round(float(beat_times[0]), 4) if len(beat_times) else None,
        "key": names[key_index],
        "key_confidence": round(key_confidence, 4),
        "energy": round(float(np.clip(1 + 9 * (rms_mean + rms_std), 1, 10)), 2),
        "energy_curve": energy_curve,
        "analysis_notes": [
            "BPM and beat positions are signal-analysis estimates; review the beatgrid before live use.",
            "Key is a chroma-based estimate and may be uncertain for sparse or percussive tracks.",
            "Energy curve is a coarse loudness proxy, not semantic intro/build/drop detection."
        ],
        "analysis_version": "0.2.0-cpu"
    }


async def analyse_track(payload: dict) -> dict:
    raw_path = payload.get("audio_path")
    if not isinstance(raw_path, str) or not raw_path:
        raise AnalysisError("audio_path is required and must identify a file in the PHASESHIFT library.")
    path = _allowed_audio_path(raw_path)
    return await asyncio.to_thread(_analyse, path)
