"""The signal tones at the start and end of a recording: two built-in ones and up to three of the user's own.

Built in are *soft* (a small glass bell, rising at the start and falling at the end) and *classic* (the plain
tones Hams always had, now as a quiet sine instead of the PC-speaker beep that hurt in headphones). The user may add
up to `MAX_CUSTOM` sounds of their own from any common audio file: it is decoded with PyAV (which faster-whisper
brings along), leading silence is dropped, anything past `MAX_SECONDS` is cut with a short fade, and the result is
kept as a small WAV file below the data folder (`app_paths.sounds_dir`).

A setting names a sound by its key: ``"soft"``, ``"classic"`` or ``"custom:<name>"``. A key whose file has gone
missing plays the default instead, so a deleted file never silences Hams.

Playing never blocks the caller: on Windows `winsound.PlaySound` with ``SND_ASYNC`` (it only plays files that way),
elsewhere sounddevice on a thread of its own.
"""

from __future__ import annotations

import contextlib
import logging
import os
import re
import sys
import tempfile
import threading
import wave
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from hams import app_paths

logger = logging.getLogger("hams")

START = "start"
STOP = "stop"
EVENTS = (START, STOP)

SOFT = "soft"
CLASSIC = "classic"
BUILT_IN = (SOFT, CLASSIC)
DEFAULT = SOFT
CUSTOM_PREFIX = "custom:"

#: How many sounds of their own a user may keep.
MAX_CUSTOM = 3
#: Longest sound in seconds; a longer file is cut to this.
MAX_SECONDS = 3.0
#: What is decoded at most; enough to find the sound after a long silent lead-in.
MAX_DECODE_SECONDS = 30.0
RATE = 44_100

#: A sample this far below the loudest one counts as silence at the start.
SILENCE_RATIO = 0.02
#: Kept before the first sound, so a soft attack is not chopped.
LEAD_SECONDS = 0.01
FADE_IN_SECONDS = 0.005
#: Fade at the end of a cut sound, so it does not end in a click.
FADE_OUT_SECONDS = 0.08
#: Loudest sample of an imported sound: about as loud as the built-in ones, never painful.
CUSTOM_PEAK = 0.3

#: The glass bell: two strokes, rising for start, falling for stop (E5 -> B5 and back).
CHIME_NOTES = {START: (659.25, 987.77), STOP: (987.77, 659.25)}
CHIME_GAP = 0.07  # s between the two strokes
CHIME_RING = 0.45  # s each stroke rings
CHIME_VOLUME = 0.16

#: The classic tones: frequency and length, as `winsound.Beep` played them.
CLASSIC_TONES = {START: (880.0, 0.08), STOP: (220.0, 0.12)}
CLASSIC_VOLUME = 0.18

#: Characters that may not stand in a file name on Windows (and the path separators elsewhere).
_UNSAFE = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


class SoundError(Exception):
    """A sound could not be added. `reason` is one of ``limit``, ``unreadable``, ``silent``, ``write``."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True)
class Added:
    """A newly added sound: its setting key, the name shown, and whether it was cut to `MAX_SECONDS`."""

    key: str
    name: str
    shortened: bool


# ---------------------------------------------------------------- synthesis


def bell(freq: float, rate: int = RATE, seconds: float = CHIME_RING) -> np.ndarray:
    """One stroke like a small bell: fundamental, quiet overtones, fast decay."""
    t = np.arange(int(rate * seconds)) / rate
    tone = np.sin(2 * np.pi * freq * t) * np.exp(-t / 0.13)
    tone += 0.25 * np.sin(2 * np.pi * 2 * freq * t) * np.exp(-t / 0.06)
    tone += 0.06 * np.sin(2 * np.pi * 3.01 * freq * t) * np.exp(-t / 0.03)
    attack = int(rate * 0.004)  # 4 ms fade, or it clicks
    tone[:attack] *= np.linspace(0.0, 1.0, attack)
    tone[-attack:] *= np.linspace(1.0, 0.0, attack)
    return tone


def chime(event: str, rate: int = RATE) -> np.ndarray:
    """The soft sound of `event` as float32: two bell strokes."""
    notes = CHIME_NOTES[event]
    gap = int(rate * CHIME_GAP)
    first = bell(notes[0], rate)
    out = np.zeros(len(first) + gap * (len(notes) - 1))
    for index, note in enumerate(notes):
        out[index * gap : index * gap + len(first)] += bell(note, rate)
    return (CHIME_VOLUME * out / max(1e-9, float(np.abs(out).max()))).astype(np.float32)


def classic(event: str, rate: int = RATE) -> np.ndarray:
    """The classic tone of `event` as a sine with soft edges, as float32."""
    freq, seconds = CLASSIC_TONES[event]
    t = np.arange(int(rate * seconds)) / rate
    tone = np.sin(2 * np.pi * freq * t)
    edge = int(rate * 0.006)
    tone[:edge] *= np.linspace(0.0, 1.0, edge)
    tone[-edge:] *= np.linspace(1.0, 0.0, edge)
    return (CLASSIC_VOLUME * tone).astype(np.float32)


def built_in(key: str, event: str) -> np.ndarray:
    return classic(event) if key == CLASSIC else chime(event)


# ---------------------------------------------------------------- keys and files


def sounds_dir() -> Path:
    """The user's own sounds; the rendered built-in ones lie in `builtin` below it."""
    return app_paths.local_data_dir() / "sounds"


def custom_key(name: str) -> str:
    return CUSTOM_PREFIX + name


def custom_name(key: str) -> str | None:
    """The name inside a ``custom:`` key, or None for any other key."""
    if isinstance(key, str) and key.startswith(CUSTOM_PREFIX):
        return key[len(CUSTOM_PREFIX) :]
    return None


def custom_sounds() -> list[str]:
    """The names of the user's own sounds, sorted."""
    folder = sounds_dir()
    try:
        return sorted((p.stem for p in folder.glob("*.wav") if p.is_file()), key=str.casefold)
    except OSError:
        return []


def custom_path(name: str) -> Path:
    return sounds_dir() / f"{name}.wav"


def normalise(key) -> str:
    """A known key, else the default: an old or mistyped setting never silences Hams."""
    if key in BUILT_IN:
        return key
    name = custom_name(key)
    if name and name == safe_name(name):
        return key
    return DEFAULT


def resolve(key: str) -> str:
    """The key that actually plays: a custom sound whose file is gone plays the default."""
    key = normalise(key)
    name = custom_name(key)
    if name is not None and not custom_path(name).is_file():
        return DEFAULT
    return key


def safe_name(name: str) -> str:
    """A file name from a shown name: no characters Windows refuses, no dots or spaces at the ends, short."""
    cleaned = _UNSAFE.sub("", name).strip().strip(".").strip()
    return cleaned[:40].strip()


def _free_name(wanted: str) -> str:
    taken = {name.casefold() for name in custom_sounds()}
    if wanted.casefold() not in taken:
        return wanted
    number = 2
    while f"{wanted} {number}".casefold() in taken:
        number += 1
    return f"{wanted} {number}"


# ---------------------------------------------------------------- import


def decode(path: Path, rate: int = RATE, limit_seconds: float = MAX_DECODE_SECONDS) -> np.ndarray:
    """Any audio file PyAV reads, as mono float32 at `rate`, at most `limit_seconds` long."""
    import av  # heavy; only needed when a sound is added

    limit = int(rate * limit_seconds)
    chunks: list[np.ndarray] = []
    total = 0
    with av.open(str(path)) as container:
        if not container.streams.audio:
            raise SoundError("unreadable")
        stream = container.streams.audio[0]
        resampler = av.AudioResampler(format="flt", layout="mono", rate=rate)

        def take(frames) -> None:
            nonlocal total
            for out in frames:
                samples = out.to_ndarray().reshape(-1).astype(np.float32)
                chunks.append(samples)
                total += len(samples)

        for frame in container.decode(stream):
            take(resampler.resample(frame))
            if total >= limit:
                break
        else:
            take(resampler.resample(None))
    if not chunks:
        return np.zeros(0, dtype=np.float32)
    return np.concatenate(chunks)[:limit]


def shape(samples: np.ndarray, rate: int = RATE) -> tuple[np.ndarray, bool]:
    """Leading silence away, cut to `MAX_SECONDS`, soft edges, a moderate level. Returns the sound and whether it
    was cut. Raises SoundError("silent") when nothing is audible."""
    samples = np.nan_to_num(np.asarray(samples, dtype=np.float32))
    peak = float(np.abs(samples).max()) if samples.size else 0.0
    if peak < 1e-4:
        raise SoundError("silent")
    loud = np.flatnonzero(np.abs(samples) >= peak * SILENCE_RATIO)
    start = max(0, int(loud[0]) - int(rate * LEAD_SECONDS))
    end = int(loud[-1]) + 1
    samples = samples[start:end]
    limit = int(rate * MAX_SECONDS)
    shortened = len(samples) > limit
    samples = samples[:limit].copy()
    fade_in = min(len(samples), int(rate * FADE_IN_SECONDS))
    samples[:fade_in] *= np.linspace(0.0, 1.0, fade_in, dtype=np.float32)
    fade_out = min(len(samples), int(rate * (FADE_OUT_SECONDS if shortened else FADE_IN_SECONDS)))
    samples[len(samples) - fade_out :] *= np.linspace(1.0, 0.0, fade_out, dtype=np.float32)
    samples *= CUSTOM_PEAK / max(1e-9, float(np.abs(samples).max()))
    return samples.astype(np.float32), shortened


def write_wav(path: Path, samples: np.ndarray, rate: int = RATE) -> None:
    """16-bit mono WAV, written through a temporary file so a half-written sound never exists."""
    path.parent.mkdir(parents=True, exist_ok=True)
    data = (np.clip(samples, -1.0, 1.0) * 32767).astype("<i2").tobytes()
    handle, temp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    try:
        with os.fdopen(handle, "wb") as raw, wave.open(raw, "wb") as out:
            out.setnchannels(1)
            out.setsampwidth(2)
            out.setframerate(rate)
            out.writeframes(data)
        os.replace(temp, path)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(temp)
        raise


def read_wav(path: Path) -> tuple[np.ndarray, int]:
    """A WAV written by `write_wav` as float32 and its rate."""
    with wave.open(str(path), "rb") as source:
        rate = source.getframerate()
        data = np.frombuffer(source.readframes(source.getnframes()), dtype="<i2")
    return (data.astype(np.float32) / 32767).astype(np.float32), rate


def add(source: Path) -> Added:
    """Adds `source` as a sound of the user's own. Raises SoundError when it cannot be added."""
    if len(custom_sounds()) >= MAX_CUSTOM:
        raise SoundError("limit")
    try:
        samples = decode(source)
    except SoundError:
        raise
    except Exception as exc:  # noqa: BLE001 - PyAV raises many kinds for a file it cannot read
        logger.info("Sound not readable: %s", type(exc).__name__)
        raise SoundError("unreadable") from exc
    shaped, shortened = shape(samples)
    name = _free_name(safe_name(Path(source).stem) or "sound")
    try:
        write_wav(custom_path(name), shaped)
    except OSError as exc:
        logger.warning("Sound not saved: %s", type(exc).__name__)
        raise SoundError("write") from exc
    logger.info("Sound added (%.1f s%s)", len(shaped) / RATE, ", shortened" if shortened else "")
    return Added(custom_key(name), name, shortened)


def remove(name: str) -> bool:
    """Deletes a sound of the user's own; False if it could not be deleted."""
    path = custom_path(name)
    try:
        path.unlink(missing_ok=True)
    except OSError as exc:
        logger.warning("Sound not deleted: %s", type(exc).__name__)
        return False
    return True


# ---------------------------------------------------------------- playing


def file_for(key: str, event: str) -> Path:
    """The WAV file that plays for `key` at `event`; built-in sounds are rendered once into `builtin`."""
    key = resolve(key)
    name = custom_name(key)
    if name is not None:
        return custom_path(name)
    path = sounds_dir() / "builtin" / f"{key}-{event}-v1.wav"
    if not path.is_file():
        write_wav(path, built_in(key, event))
    return path


def play(key: str, event: str, *, wait: bool = False) -> None:
    """Plays the sound `key` for `event`; returns at once unless `wait`. Errors are only logged."""
    try:
        path = file_for(key, event)
    except OSError:
        logger.debug("Sound file not available", exc_info=True)
        if sys.platform == "win32":
            return
        path = None
    if sys.platform == "win32":
        _play_windows(path, wait)
        return
    samples = built_in(resolve(key), event) if path is None else read_wav(path)[0]
    if wait:
        _play_device(samples)
    else:
        threading.Thread(target=_play_device, args=(samples,), daemon=True, name="sound").start()


def _play_windows(path: Path, wait: bool) -> None:
    import winsound

    flags = winsound.SND_FILENAME | winsound.SND_NODEFAULT
    if not wait:
        flags |= winsound.SND_ASYNC
    try:
        winsound.PlaySound(str(path), flags)
    except RuntimeError:
        logger.debug("Sound could not be played", exc_info=True)


def _play_device(samples: np.ndarray) -> None:
    try:
        import sounddevice as sd

        sd.play(samples, RATE, blocking=True)
    except Exception:  # noqa: BLE001 - a missing sound must never disturb a dictation
        logger.debug("Sound could not be played", exc_info=True)
