"""Tiny numpy synthesiser: generates all music and sound effects in code.

No audio files are needed. Every function returns int16 stereo arrays of shape
(samples, 2) at SR Hz, ready for pygame.sndarray.make_sound().
"""
from __future__ import annotations

import numpy as np

SR = 44100
_TWO_PI = 2.0 * np.pi


# ------------------------------------------------------------------ primitives
def midi_to_freq(m: float) -> float:
    return 440.0 * 2.0 ** ((m - 69) / 12.0)


def _wave(ph: np.ndarray, kind: str) -> np.ndarray:
    """Waveform from a phase array measured in cycles."""
    if kind == "sine":
        return np.sin(_TWO_PI * ph)
    if kind == "saw":
        return 2.0 * (ph % 1.0) - 1.0
    if kind == "square":
        return np.where((ph % 1.0) < 0.5, 1.0, -1.0).astype(np.float32)
    if kind == "tri":
        return 2.0 * np.abs(2.0 * (ph % 1.0) - 1.0) - 1.0
    if kind == "soft":  # band-limited-ish saw: first harmonics only
        out = np.zeros_like(ph)
        for k in range(1, 6):
            out += np.sin(_TWO_PI * k * ph) / k
        return out * 0.6
    raise ValueError(kind)


def osc(freq: float, n: int, kind: str = "sine") -> np.ndarray:
    t = np.arange(n, dtype=np.float32) / SR
    return _wave(freq * t, kind).astype(np.float32)


def sweep(f0: float, f1: float, dur: float, kind: str = "square") -> np.ndarray:
    """Exponential pitch sweep from f0 to f1 Hz."""
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    freq = f0 * (f1 / f0) ** (t / dur)
    ph = np.cumsum(freq) / SR
    return _wave(ph, kind).astype(np.float32)


def env(n: int, a: float = 0.005, d: float = 0.05, s: float = 0.7, r: float = 0.05) -> np.ndarray:
    a_n = min(int(a * SR), n)
    d_n = int(d * SR)
    r_n = min(int(r * SR), n)
    e = np.full(n, s, dtype=np.float32)
    if a_n > 0:
        e[:a_n] = np.linspace(0, 1, a_n, endpoint=False, dtype=np.float32)
    d_end = min(a_n + d_n, n)
    if d_end > a_n:
        e[a_n:d_end] = np.linspace(1, s, d_end - a_n, endpoint=False, dtype=np.float32)
    if r_n > 0:
        e[n - r_n:] *= np.linspace(1, 0, r_n, dtype=np.float32)
    return e


def note(freq: float, dur: float, kind: str = "sine", vol: float = 0.3,
         a: float = 0.005, d: float = 0.05, s: float = 0.7, r: float = 0.05) -> np.ndarray:
    n = max(1, int(dur * SR))
    return osc(freq, n, kind) * env(n, a, d, s, r) * vol


def decay(n: int, rate: float) -> np.ndarray:
    t = np.arange(n, dtype=np.float32) / SR
    return np.exp(-t * rate).astype(np.float32)


def noise(n: int, rng: np.random.Generator) -> np.ndarray:
    return rng.uniform(-1, 1, n).astype(np.float32)


def lowpass(x: np.ndarray, size: int) -> np.ndarray:
    """Cheap moving-average low-pass."""
    if size <= 1:
        return x
    k = np.ones(size, dtype=np.float32) / size
    return np.convolve(x, k, mode="same").astype(np.float32)


def to_stereo(mono: np.ndarray, pan: float = 0.0) -> np.ndarray:
    gl = np.cos((pan + 1) * np.pi / 4)
    gr = np.sin((pan + 1) * np.pi / 4)
    return np.stack([mono * gl, mono * gr], axis=1).astype(np.float32)


def to_int16(stereo: np.ndarray, peak: float = 0.9) -> np.ndarray:
    m = float(np.max(np.abs(stereo))) if stereo.size else 0.0
    if m > 0:
        stereo = stereo * (peak / m) if m > peak else stereo
    return np.ascontiguousarray((np.clip(stereo, -1, 1) * 32767).astype(np.int16))


def _mix(buf: np.ndarray, sig: np.ndarray, start: int, pan: float = 0.0, wrap: bool = True) -> None:
    """Add a mono signal into a stereo buffer at `start` (wrapping at the end for seamless loops)."""
    n_total = buf.shape[0]
    st = to_stereo(sig, pan)
    pos = start % n_total
    first = min(len(sig), n_total - pos)
    buf[pos:pos + first] += st[:first]
    if wrap and first < len(sig):
        rest = min(len(sig) - first, n_total)
        buf[:rest] += st[first:first + rest]


# ------------------------------------------------------------------ drums
def kick() -> np.ndarray:
    n = int(0.28 * SR)
    t = np.arange(n, dtype=np.float32) / SR
    freq = 45 + 120 * np.exp(-t * 28)
    ph = np.cumsum(freq) / SR
    return (np.sin(_TWO_PI * ph) * np.exp(-t * 11)).astype(np.float32)


def snare(rng: np.random.Generator) -> np.ndarray:
    n = int(0.2 * SR)
    t = np.arange(n, dtype=np.float32) / SR
    body = np.sin(_TWO_PI * 190 * t) * np.exp(-t * 28)
    return (noise(n, rng) * np.exp(-t * 20) * 0.8 + body * 0.5).astype(np.float32)


def hat(rng: np.random.Generator, open_: bool = False) -> np.ndarray:
    n = int((0.16 if open_ else 0.05) * SR)
    x = noise(n, rng)
    x = np.diff(x, prepend=0).astype(np.float32)  # crude high-pass
    return x * decay(n, 12 if open_ else 60)


# ------------------------------------------------------------------ music
def _chord(root: int, quality: str) -> list[int]:
    return [root + i for i in ([0, 3, 7] if quality == "min" else [0, 4, 7])]


_PENTA = [0, 3, 5, 7, 10]


def compose(bpm: float, prog: list[tuple[int, str]], bars: int, *, pad: bool = True,
            bass: str = "eighths", arp: str | None = "16th", drums: str = "four",
            lead: bool = True, seed: int = 1, bass_wave: str = "square") -> np.ndarray:
    """Render a loopable synthwave-style track."""
    rng = np.random.default_rng(seed)
    spb = 60.0 / bpm
    bar = 4 * spb
    n_total = int(round(bar * bars * SR))
    buf = np.zeros((n_total, 2), dtype=np.float32)
    k_kick, k_snare = kick(), snare(rng)
    h_closed, h_open = hat(rng), hat(rng, True)

    # one lead phrase per chord, reused so the melody is memorable
    phrases: dict[tuple[int, str], list[int | None]] = {}

    for b in range(bars):
        root, quality = prog[b % len(prog)]
        chord = _chord(root, quality)
        t0 = int(round(b * bar * SR))

        if pad:
            for m in chord:
                f = midi_to_freq(m + 12)
                sig = note(f, bar * 1.08, "tri", 0.09, a=0.35, d=0.3, s=0.8, r=0.7)
                sig += note(f * 1.004, bar * 1.08, "sine", 0.07, a=0.35, d=0.3, s=0.8, r=0.7)
                _mix(buf, sig, t0, pan=float(rng.uniform(-0.5, 0.5)))

        if bass != "none":
            steps = 8 if bass == "eighths" else 2
            step_len = bar / steps
            for i in range(steps):
                m = root - 12 + (12 if (bass == "eighths" and i % 4 == 3) else 0)
                sig = note(midi_to_freq(m), step_len * 0.92, bass_wave, 0.17,
                           a=0.004, d=0.08, s=0.55, r=0.04)
                sig = lowpass(sig, 6)
                _mix(buf, sig, t0 + int(i * step_len * SR))

        if arp:
            steps = 16 if arp == "16th" else 8
            step_len = bar / steps
            for i in range(steps):
                m = chord[[0, 1, 2, 1][i % 4]] + (24 if i % 8 < 4 else 12)
                sig = note(midi_to_freq(m), step_len * 0.9, "soft", 0.055,
                           a=0.003, d=0.05, s=0.4, r=0.03)
                _mix(buf, sig, t0 + int(i * step_len * SR), pan=-0.4 if i % 2 else 0.4)

        if lead:
            key = (root, quality)
            if key not in phrases:
                ph: list[int | None] = []
                for i in range(8):
                    if rng.random() < 0.32 and i not in (0, 4):
                        ph.append(None)
                    else:
                        ph.append(int(rng.choice(_PENTA)) + (12 if rng.random() < 0.3 else 0))
                phrases[key] = ph
            step_len = bar / 8
            for i, off in enumerate(phrases[key]):
                if off is None:
                    continue
                f = midi_to_freq(root + 24 + off)
                sig = note(f, step_len * 1.4, "tri", 0.12, a=0.01, d=0.1, s=0.5, r=0.15)
                start = t0 + int(i * step_len * SR)
                _mix(buf, sig, start, pan=0.1)
                _mix(buf, sig * 0.38, start + int(0.75 * spb * SR), pan=-0.3)  # echo

        if drums != "none":
            for beat in range(4):
                tb = t0 + int(beat * spb * SR)
                if drums in ("four", "hard") or (drums == "soft" and beat in (0, 2)):
                    _mix(buf, k_kick * (0.5 if drums == "soft" else 0.75), tb)
                if drums in ("four", "hard") and beat in (1, 3):
                    _mix(buf, k_snare * (0.32 if drums == "four" else 0.45), tb)
                if drums != "soft":
                    _mix(buf, h_open * 0.1, tb + int(0.5 * spb * SR))
                    if drums == "hard":
                        _mix(buf, h_closed * 0.1, tb)
                        _mix(buf, h_closed * 0.08, tb + int(0.25 * spb * SR))
                        _mix(buf, h_closed * 0.08, tb + int(0.75 * spb * SR))
                elif beat in (1, 3):
                    _mix(buf, h_closed * 0.07, tb + int(0.5 * spb * SR))

    return to_int16(np.tanh(buf * 1.3) * 0.95, peak=0.85)


TRACKS = {
    # name: kwargs for compose()
    "menu": dict(bpm=88, bars=8, drums="soft", bass="half", arp="8th", lead=True, seed=11,
                 prog=[(57, "min"), (53, "maj"), (60, "maj"), (55, "maj")], bass_wave="tri"),
    "game": dict(bpm=126, bars=8, drums="four", bass="eighths", arp="16th", lead=True, seed=5,
                 prog=[(57, "min"), (57, "min"), (53, "maj"), (55, "maj")]),
    "boss": dict(bpm=150, bars=8, drums="hard", bass="eighths", arp="16th", lead=True, seed=9,
                 prog=[(52, "min"), (52, "min"), (50, "maj"), (53, "maj")], bass_wave="saw"),
}


def make_track(name: str) -> np.ndarray:
    return compose(**TRACKS[name])


# ------------------------------------------------------------------ sound effects
def _fx(mono: np.ndarray, vol: float = 1.0, pan: float = 0.0) -> np.ndarray:
    return to_int16(to_stereo(mono * vol, pan), peak=0.95)


def make_sfx() -> dict[str, np.ndarray]:
    rng = np.random.default_rng(3)
    fx: dict[str, np.ndarray] = {}

    n = int(0.09 * SR)
    fx["shoot"] = _fx(sweep(900, 320, 0.09, "square") * decay(n, 28) * 0.22)

    n = int(0.07 * SR)
    fx["helper"] = _fx(sweep(1500, 900, 0.07, "sine") * decay(n, 30) * 0.18)

    n = int(0.04 * SR)
    fx["hit"] = _fx(noise(n, rng) * decay(n, 70) * 0.3 + sweep(700, 400, 0.04, "square") * 0.1)

    n = int(0.38 * SR)
    boom = lowpass(noise(n, rng), 14) * decay(n, 8) * 1.4 + sweep(140, 38, 0.38, "sine") * decay(n, 6)
    fx["explode"] = _fx(boom, 0.55)

    n = int(1.1 * SR)
    big = lowpass(noise(n, rng), 22) * decay(n, 3.2) * 1.6 + sweep(110, 28, 1.1, "sine") * decay(n, 2.2)
    fx["big_explode"] = _fx(big, 0.7)

    coin = np.concatenate([note(988, 0.06, "square", 0.22, r=0.01),
                           note(1319, 0.14, "square", 0.22, a=0.002, d=0.1, s=0.3, r=0.06)])
    fx["coin"] = _fx(coin)

    arp = np.concatenate([note(f, 0.07, "tri", 0.3, r=0.02) for f in (523, 659, 784, 1047)])
    fx["powerup"] = _fx(arp)

    n = int(0.32 * SR)
    fx["player_hit"] = _fx(sweep(320, 55, 0.32, "saw") * decay(n, 7) * 0.6
                           + noise(n, rng) * decay(n, 18) * 0.35)

    n = int(0.26 * SR)
    whoosh = lowpass(noise(n, rng), 30) * np.sin(np.linspace(0, np.pi, n, dtype=np.float32))
    fx["dash"] = _fx(whoosh * 2.2)

    fx["click"] = _fx(note(1200, 0.035, "sine", 0.3, r=0.015))
    fx["hover"] = _fx(note(820, 0.025, "sine", 0.14, r=0.01))
    fx["back"] = _fx(note(520, 0.06, "sine", 0.3, r=0.03))
    fx["buy"] = _fx(np.concatenate([note(660, 0.05, "tri", 0.3), note(880, 0.05, "tri", 0.3),
                                    note(1320, 0.14, "tri", 0.3, r=0.08)]))
    fx["error"] = _fx(np.concatenate([note(220, 0.09, "square", 0.22), note(165, 0.14, "square", 0.22)]))

    alarm = np.concatenate([note(f, 0.17, "square", 0.22, a=0.01, r=0.04) for f in (466, 349) * 4])
    fx["warning"] = _fx(alarm)

    fan = np.concatenate([note(f, d, "tri", 0.3, r=0.05) for f, d in
                          ((523, 0.1), (659, 0.1), (784, 0.1), (1047, 0.32))])
    fx["level_clear"] = _fx(fan)

    down = np.concatenate([note(f, 0.26, "saw", 0.2, a=0.01, d=0.1, s=0.5, r=0.1)
                           for f in (392, 330, 262, 196)])
    fx["game_over"] = _fx(lowpass(down, 4))

    n = int(0.6 * SR)
    nova = sweep(180, 1500, 0.6, "saw") * 0.25 * decay(n, 3) + lowpass(noise(n, rng), 8) * decay(n, 5) * 0.8
    fx["nova"] = _fx(nova)

    n = int(0.1 * SR)
    fx["block"] = _fx(sweep(1500, 2400, 0.1, "sine") * decay(n, 24) * 0.3)

    return fx
