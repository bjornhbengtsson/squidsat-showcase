"""SquidSat film soundtrack: rebuilds out/sfx.wav, music.wav, mix_sfx.wav, mix_full.wav from scratch.

    python3 -I build.py          everything (sfx, music, masters, checks)
    python3 -I build.py sfx      sound effects + mix_sfx.wav only
    python3 -I build.py check    measure the files in out/

Needs numpy + scipy, and the CC0 recordings in kit/package (npm: sfx-brain-kit 1.0.1, SFX Kit by Wyzowl).
Everything else is synthesised here. The instruments (pad, horn, tuned air, pluck, room) come from the
owner's earlier film (work/fable_v14.py); the theme and all cues are new. See NOTES.md.
"""
import glob
import json
import os
import sys
import wave

import numpy as np
from scipy import ndimage, signal
from scipy.io import wavfile

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.join(HERE, "kit", "package")
OUT = os.path.join(HERE, "out")
TMP = os.path.join(HERE, "tmp")
SR = 48000
DUR = 140.0
N = int(round(DUR * SR))
F32 = np.float32

# ---- picture times (seconds) -------------------------------------------------
T0, BEAT = 0.1, 0.625                 # 96 BPM; a board lasts 8 beats = 5.0 s, bar lines at 0.1 + 2.5 k
BAR = 4 * BEAT
S16 = BEAT / 4
BOARDS = [2.2, 7.6, 12.6, 17.6, 22.6]
CUR_ON = [5.0, 10.4, 15.4, 20.4, 25.4]
CUR_OFF = [7.3, 12.3, 17.3, 22.3, 27.3]
CUT, DARK0, DARK1 = 45.0, 45.05, 46.5
ROOM_IN, RELEASE, SINK0, SINK1 = 46.6, 51.3, 57.1, 60.4
STAR0, STAR1, GLIDE, EARTH = 60.6, 62.6, 62.3, 66.0
ANT, PANEL0, PANEL_SEAT = 68.4, 69.6, 71.9
TX, TX_ARR, RX, RX_ARR = 77.4, 79.3, 80.4, 82.3
GLASS, CMD0, CMD1, LIGHTS = 83.0, 83.3, 85.0, (85.2, 85.6, 86.0)
LUM0, RAIL0, RAIL1, BEAM, BEAM_BACK, LUM1 = 87.5, 87.8, 90.1, 90.4, 91.2, 94.5
ION, PEEC1, NDANT1, NEXT1, HIT = 96.1, 101.0, 107.0, 113.0, 110.0
SOLID, LAST_TX, ORBIT, DEEP, HOLD, FADE0, END = 116.0, 116.2, 117.8, 132.0, 132.0, 136.4, 139.9


def bar(k, beat=0.0):
    return T0 + BAR * k + BEAT * beat


def mtof(m):
    return 440.0 * 2 ** ((np.asarray(m, float) - 69) / 12)


# ---- small tools ---------------------------------------------------------------
def buf():
    return np.zeros((N, 2), F32)


def pan2(x, p=0.0):
    a = (np.clip(p, -1, 1) + 1) * np.pi / 4
    return np.stack([x * np.cos(a), x * np.sin(a)], 1)


def panmove(x, p0, p1):
    a = (np.clip(np.linspace(p0, p1, len(x)), -1, 1) + 1) * np.pi / 4
    return np.stack([x * np.cos(a), x * np.sin(a)], 1)


def add(b, x, t, g=1.0, p=0.0):
    if x.ndim == 1:
        x = pan2(x, p)
    elif p:
        x = x * np.array([min(1.0, 1 - p), min(1.0, 1 + p)])
    i = int(round(t * SR))
    if i < 0:
        x, i = x[-i:], 0
    n = min(len(x), N - i)
    if n > 0:
        b[i:i + n] += (g * x[:n]).astype(F32)


def fades(x, a=0.003, r=0.02):
    x = x.copy()
    na, nr = min(len(x) // 2, int(a * SR)), min(len(x) // 2, int(r * SR))
    if na > 1:
        w = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, na))
        x[:na] = (x[:na].T * w).T
    if nr > 1:
        w = 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, nr))
        x[-nr:] = (x[-nr:].T * w).T
    return x


def filt(x, kind, f, order=2):
    return signal.sosfilt(signal.butter(order, f, kind, fs=SR, output="sos"), x, axis=0)


def ramp(points):
    t = np.arange(N) / SR
    return np.interp(t, [p[0] for p in points], [p[1] for p in points]).astype(F32)


def env_ar(n, a, r):
    e = np.ones(n)
    na, nr = max(1, min(n // 2, int(a * SR))), max(1, min(n // 2, int(r * SR)))
    e[:na] = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, na))
    e[n - nr:] = 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, nr))
    return e


def make_room(scale=1.0, seed=7, early=True):
    """room of the earlier film: each band decays at its own speed, plus a few early reflections"""
    r = np.random.default_rng(seed)
    n = int(2.4 * scale * SR)
    tt = np.arange(n) / SR
    ir = np.zeros((n, 2))
    for lo, hi, t60 in ((120, 400, 2.1), (400, 1500, 1.7), (1500, 4500, 1.1), (4500, 11000, .6)):
        ir += filt(filt(r.standard_normal((n, 2)), "high", lo), "low", hi) * np.exp(-6.9 * tt / (t60 * scale))[:, None] * (1 if lo < 1500 else .7)
    ir *= np.clip(tt / (.012 * scale), 0, 1)[:, None]
    if early:
        for d, g in ((.011, 9), (.019, 7), (.029, 6), (.041, 4)):
            for c in (0, 1):
                ir[int((d + c * .0017) * SR), c] += g * r.choice([-1, 1])
    ir /= np.sqrt((ir ** 2).sum(0))
    return np.concatenate([np.zeros((int(.018 * SR), 2)), ir])


def reverb(x, ir):
    return np.stack([signal.fftconvolve(x[:, c].astype(np.float64), ir[:, c])[:len(x)] for c in (0, 1)], 1).astype(F32)


# ---- synth voices (pad, horn, air, pluck, saw are the earlier film's) ---------------
def saw(f, n, ph):
    dt = f / SR
    p = (ph + dt * np.arange(n)) % 1.0
    y = 2 * p - 1
    m = p < dt
    q = p[m] / dt
    y[m] -= q + q - q * q - 1
    m = p > 1 - dt
    q = (p[m] - 1) / dt
    y[m] -= q * q + q + q + 1
    return y


def pluck(m, dur, fc_hi, fc_lo=120.0, tdec=0.12, adec=0.25, nh=28):
    f = float(mtof(m))
    n = int(dur * SR)
    t = np.arange(n) / SR
    fc = fc_lo + (fc_hi - fc_lo) * np.exp(-t / tdec)
    y = np.zeros(n)
    for k in range(1, nh + 1):
        if k * f > 12000:
            break
        y += np.sin(2 * np.pi * k * f * t) / k / np.sqrt(1 + (k * f / fc) ** 4)
    return y * np.exp(-t / adec) * env_ar(n, 0.004, min(0.05, dur / 3))


def pad(rng, chord, dur, fc=900.0, a=0.6, r=1.0):
    n = int(dur * SR)
    out = np.zeros((n, 2))
    for m in chord:
        for det, p in ((-9, -0.8), (-3, -0.3), (4, 0.3), (8, 0.8)):
            f = float(mtof(m)) * 2 ** (det / 1200)
            out += pan2(saw(f, n, rng.random()), p + rng.uniform(-0.15, 0.15)) / (len(chord) * 2.0)
    tt = np.arange(n) / SR
    w = 0.5 + 0.5 * np.sin(2 * np.pi * rng.uniform(0.05, 0.10) * tt + rng.uniform(0, 6.28))
    out = filt(out, "low", fc * 0.7) * (1 - w)[:, None] + filt(out, "low", fc * 1.7) * (0.8 * w)[:, None]
    return out * env_ar(n, a, r)[:, None]


def air(rng, notes, dur, a=1.2, r=1.5, q=45):
    """tuned air: noise through narrow resonators, a breath with a pitch"""
    n = int(dur * SR)
    out = np.zeros((n, 2))
    for c in (0, 1):
        w = rng.standard_normal(n)
        for m in notes:
            out[:, c] += signal.lfilter(*signal.iirpeak(float(mtof(m)), q, fs=SR), w)
    t = np.arange(n) / SR
    out *= (0.8 + 0.2 * np.sin(2 * np.pi * 0.23 * t))[:, None]
    return out / (np.abs(out).max() + 1e-12) * env_ar(n, a, r)[:, None]


def horn(rng, m, dur, fc=900.0, a=0.15, r=0.8):
    n = int(dur * SR)
    f0 = float(mtof(m))
    out = np.zeros((n, 2))
    for det, p in ((-8, -0.5), (0, 0.0), (7, 0.5)):
        out += pan2(saw(f0 * 2 ** (det / 1200), n, rng.random()), p) / 3
    tt = np.arange(n) / SR
    w = np.clip(tt / max(a, 1e-3), 0, 1) ** 1.5
    w = w * (0.75 + 0.25 * np.exp(-np.clip(tt - a, 0, None) / 0.6))
    out = filt(out, "low", 220) * (1 - w)[:, None] + filt(out, "low", fc) * w[:, None]
    return out * env_ar(n, a, r)[:, None]


VOW = {"oo": ((320, 70, 1.0), (760, 90, .30), (2500, 150, .03)),
       "oh": ((480, 80, 1.0), (880, 100, .45), (2600, 200, .09)),
       "ah": ((700, 100, 1.0), (1150, 120, .60), (2700, 240, .20))}


def _formant(f, vow):
    return sum(g / (1 + ((f - fc) / bw) ** 2) for fc, bw, g in VOW[vow]) + 0.010


def voice(rng, m, dur, a=0.3, r=0.7, v0="oo", v1=None, vib=0.16, breath=0.22, det=0.0):
    """one wordless singer: harmonics shaped by vowel formants plus breath. v0 -> v1 opens the mouth over the note"""
    n = int(dur * SR)
    t = np.arange(n) / SR
    f0 = float(mtof(m)) * 2 ** (det / 1200)
    drift = signal.lfilter([1 - 0.9997], [1, -0.9997], rng.standard_normal(n)) * 14.0       # a few cents of wander
    dep = np.clip((t - 0.45) / 0.9, 0, 1) * vib
    f = f0 * 2 ** ((dep * np.sin(2 * np.pi * rng.uniform(4.7, 5.3) * t + rng.uniform(0, 6.28)) + 0.07 * drift) / 12)
    ph = 2 * np.pi * np.cumsum(f) / SR
    w = np.linspace(0, 1, n) ** 0.8 if v1 else None
    y = np.zeros(n)
    for k in range(1, 40):
        if k * f0 > 5200:
            break
        s = np.sin(k * ph + rng.uniform(0, 6.28)) / k ** 1.25
        g0 = _formant(k * f0, v0)
        y += s * (g0 if not v1 else g0 * (1 - w) + _formant(k * f0, v1) * w)
    y /= np.abs(y).max() + 1e-12
    nz = rng.standard_normal(n)
    br = sum(signal.lfilter(*signal.iirpeak(fc, 3.0, fs=SR), nz) * g for fc, _, g in VOW[v1 or v0][:2])
    br = filt(br, "high", 300) + 0.5 * filt(nz, "band", [2200, 6500], 1)      # the air in the breath
    y = y + breath * br / (np.abs(br).max() + 1e-12)
    return y * env_ar(n, a, r)


def choir(rng, m, dur, k=3, spread=0.6, **kw):
    """k singers on one note, spread left to right"""
    n = int(dur * SR)
    out = np.zeros((n, 2))
    for i in range(k):
        p = spread * (2 * i / max(1, k - 1) - 1) if k > 1 else 0.0
        out += pan2(voice(rng, m, dur, det=rng.uniform(-9, 9), **kw), p)
    return out / np.sqrt(k)


def glass(rng, m, dur, a=0.6, r=1.2):
    """bowed glass: nearly a sine, a slow swell, a little bow noise"""
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = float(mtof(m))
    ph = 2 * np.pi * f * t + 0.6 * np.sin(2 * np.pi * rng.uniform(0.3, 0.6) * t)
    y = np.sin(ph) + 0.10 * np.sin(2 * ph + 1.0) + 0.035 * np.sin(3 * ph + 2.0)
    flut = 1 + 0.10 * signal.lfilter([1 - 0.9995], [1, -0.9995], rng.standard_normal(n)) * 25
    bow = signal.lfilter(*signal.iirpeak(f, 20, fs=SR), rng.standard_normal(n))
    y = y * flut + 0.10 * bow / (np.abs(bow).max() + 1e-12)
    return y * env_ar(n, a, r)


def wood(rng, m, dur=0.5, hard=0.5, dec=1.0):
    """soft mallet on a wooden bar: 1 : 3.9 : 9.2 partials, the upper ones gone in a moment"""
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = float(mtof(m))
    tau = 0.16 * dec * (220.0 / f) ** 0.4
    y = np.sin(2 * np.pi * f * t) * np.exp(-t / tau)
    y += 0.22 * hard * np.sin(2 * np.pi * 3.9 * f * t + 1) * np.exp(-t / (tau * 0.16))
    y += 0.06 * hard * np.sin(2 * np.pi * 9.2 * f * t + 2) * np.exp(-t / (tau * 0.05)) * (9.2 * f < 9000)
    c = filt(rng.standard_normal(n) * np.exp(-t / 0.0025), "low", 2500 + 2500 * hard)
    return (y + 0.25 * hard * c) * env_ar(n, 0.0015, 0.03)


def clap(rng, dur=0.22, fc=1100.0):
    """a few soft hands, not together"""
    n = int(dur * SR)
    t = np.arange(n) / SR
    y = np.zeros(n)
    for d in (0.0, 0.009 + rng.uniform(0, .003), 0.019 + rng.uniform(0, .004), 0.031):
        e = np.where(t >= d, np.exp(-(t - d) / (0.007 if d < 0.03 else 0.045)), 0.0)
        y += rng.standard_normal(n) * e
    y = filt(filt(y, "high", fc * 0.6), "low", fc * 1.9)
    return y / np.abs(y).max() * env_ar(n, 0.0008, 0.05)


def thump(f0=58.0, f1=44.0, dur=0.5, dec=0.16, drive=1.0):
    """felt, not heard: a soft skin or a structure taking a load"""
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f1 + (f0 - f1) * np.exp(-t / 0.05)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / dec)
    return np.tanh(drive * y) / np.tanh(drive) * env_ar(n, 0.004, 0.08)


def grain(rng, fc, tau=0.0015, tone=0.6):
    n = int(8 * tau * SR) + 48
    t = np.arange(n) / SR
    y = (tone * np.sin(2 * np.pi * fc * t + rng.uniform(0, 6.28)) + (1 - tone) * rng.standard_normal(n)) * np.exp(-t / tau)
    y[:12] *= np.linspace(0, 1, 12)
    y[-24:] *= np.linspace(1, 0, 24)
    return y


def metal(rng, f0, dur=1.2, dec=0.35):
    """big soft metal: a plate struck with a rubber mallet, low and short"""
    n = int(dur * SR)
    t = np.arange(n) / SR
    y = np.zeros(n)
    for ratio, g in ((1, 1.0), (1.59, .6), (2.14, .45), (2.92, .25), (3.71, .15), (5.2, .06)):
        y += g * np.sin(2 * np.pi * f0 * ratio * (1 + rng.uniform(-.004, .004)) * t + rng.uniform(0, 6.28)) * np.exp(-t / (dec / ratio ** 0.8))
    return filt(y, "low", 2200) * env_ar(n, 0.006, 0.1)


def packet(rng, f_lo, f_hi, nbits=13, bit=0.028, lead=0.07):
    """a radio packet as a sound: a carrier, then bits between two tones, rounded off"""
    bits = np.concatenate([np.zeros(int(lead * SR)), np.repeat(rng.integers(0, 2, nbits), int(bit * SR))])
    k = np.exp(-1 / (0.004 * SR))
    f = f_lo + (f_hi - f_lo) * signal.lfilter([1 - k], [1, -k], bits)
    ph = 2 * np.pi * np.cumsum(f) / SR
    y = np.sin(ph) + 0.15 * np.sin(2 * ph)
    return y * env_ar(len(y), 0.03, 0.06)


# ---- CC0 recordings ---------------------------------------------------------------
MAN = json.load(open(os.path.join(KIT, "manifest.json")))["sounds"]
_cache, USED = {}, set()


def kit(name):
    if name not in _cache:
        r, x = wavfile.read(glob.glob(os.path.join(KIT, "audio", "*", name + ".wav"))[0])
        x = x.astype(np.float64) / 32768.0
        if x.ndim > 1:
            x = x.mean(1)
        x = signal.resample_poly(x, SR, r) if r != SR else x
        _cache[name] = x - x.mean()
        USED.add(name)
    return _cache[name]


def _attack(x):
    e = np.sqrt(ndimage.uniform_filter1d(x ** 2, 96))
    return np.argmax(e >= 0.5 * e.max()) / SR


# ---- loudness, peaks, files ---------------------------------------------------------
def kweight(x):
    k = signal.lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, 0.73248077421585], x, axis=0)
    return signal.lfilter([1.0, -2.0, 1.0], [1, -1.99004745483398, 0.99007225036621], k, axis=0)


def lufs(x, gated=True):
    """BS.1770-4 integrated loudness (400 ms blocks, 75% overlap, -70 absolute and -10 relative gates)"""
    k = kweight(x.astype(np.float64))
    p = np.cumsum(np.concatenate([[0.0], (k ** 2).sum(1)]))
    w, h = int(0.4 * SR), int(0.1 * SR)
    i = np.arange(0, len(k) - w + 1, h)
    z = (p[i + w] - p[i]) / w
    if not gated or len(z) == 0:
        return -0.691 + 10 * np.log10(max((k ** 2).sum(1).mean(), 1e-12))
    l = -0.691 + 10 * np.log10(np.maximum(z, 1e-12))
    z = z[l > -70]
    if len(z) == 0:
        return -99.0
    rel = -0.691 + 10 * np.log10(z.mean()) - 10
    z2 = z[(-0.691 + 10 * np.log10(z)) > rel]
    return -0.691 + 10 * np.log10(z2.mean())


def true_peak(x):
    return max(np.abs(signal.resample_poly(x[:, c].astype(np.float64), 4, 1)).max() for c in (0, 1))


def limiter_gain(mix, ceil_db=-1.6):
    ceil = 10 ** (ceil_db / 20)
    need = np.minimum(1.0, ceil / np.maximum(np.abs(mix).max(1), 1e-9))
    return ndimage.uniform_filter1d(ndimage.minimum_filter1d(need, 721), 721)


def wav24(path, x):
    y = np.clip(np.round(x.astype(np.float64) * 8388607.0), -8388608, 8388607).astype("<i4")
    b = y.reshape(-1).view(np.uint8).reshape(-1, 4)[:, :3].tobytes()
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(3); w.setframerate(SR); w.writeframes(b)


def rd24(path):
    with wave.open(path, "rb") as w:
        assert w.getframerate() == SR and w.getnchannels() == 2 and w.getsampwidth() == 3
        raw = np.frombuffer(w.readframes(w.getnframes()), np.uint8).reshape(-1, 3)
    y = (raw[:, 0].astype(np.int32) | (raw[:, 1].astype(np.int32) << 8) | (raw[:, 2].astype(np.int8).astype(np.int32) << 16))
    return y.reshape(-1, 2) / 8388608.0


def finish(x):
    """what every stem gets: no DC or subsonics, the hard cut, the dark, the last fade"""
    x = filt(x.astype(np.float64), "high", 22)
    g = ramp([(0, 0), (0.03, 1), (CUT - 0.006, 1), (CUT + 0.004, 0), (DARK1, 0), (DARK1 + 0.002, 1),
              (FADE0, 1), (FADE0 + 1.2, .7), (FADE0 + 2.4, .32), (END - 0.3, 0.03), (END, 0), (DUR, 0)]).astype(np.float64)
    return x * g[:, None]


def master(x, target, others=()):
    """gain to the target loudness, then a look-ahead limiter. Returns (mix, [others with the same gain])"""
    g = 10 ** ((target - lufs(x)) / 20)
    for _ in range(3):
        lg = limiter_gain(x * g)
        y = x * (g * lg)[:, None]
        err = target - lufs(y)
        if abs(err) < 0.05:
            break
        g *= 10 ** (err / 20)
    tp = true_peak(y)
    print("  master: gain %+.1f dB, limiter max %.1f dB at %.2f s, active %.2f%% of the time; %.2f LUFS, true peak %.2f dBTP"
          % (20 * np.log10(g), -20 * np.log10(lg.min()), np.argmin(lg) / SR, 100 * (lg < 0.999).mean(), lufs(y), 20 * np.log10(tp)))
    return y, [o * (g * lg)[:, None] for o in others]


# =====================================================================================
#  SOUND EFFECTS
# =====================================================================================
def build_sfx():
    rng = np.random.default_rng(11)
    D, R, B = buf(), buf(), buf()               # dry, send to the small room, send to the big space
    t_all = np.arange(N) / SR

    def put(x, t, db, p=0.0, rev=0.0, big=0.0, norm=True):
        g = 10 ** (db / 20) / ((np.abs(x).max() + 1e-12) if norm else 1.0)
        if x.ndim == 1:
            x = pan2(x, p)
        add(D, x, t, g)
        if rev:
            add(R, x, t, g * rev)
        if big:
            add(B, x, t, g * big)

    def K(name, at, db, rate=1.0, p=0.0, lo=None, hi=None, rev=0.2, big=0.0, fi=0.002, fo=0.03, cut=None, p1=None):
        """a recording: its sync point (manifest, or its attack if it has none) lands on `at`; db = peak level"""
        x = kit(name)
        s = MAN[name]["s"] if MAN[name]["s"] > 0.06 else _attack(x)
        if rate != 1:
            x = np.interp(np.arange(0, len(x) - 1, rate), np.arange(len(x)), x)
            s /= rate
        if cut:
            x = x[:int(cut * SR)]
        x = np.concatenate([x, np.zeros(2400)])
        if hi:
            x = filt(x, "low", hi)
        if lo:
            x = filt(x, "high", lo)
        x = fades(x, fi, fo)
        x = pan2(x, p) if p1 is None else panmove(x, p, p1)
        put(x, at - s, db, rev=rev, big=big)

    # ---------------------------------------------------------------- 1. assembly, 0 - 45 s
    # logo: a light crosses in macro. Air that moves left to right, a soft floor under it
    n = int(2.1 * SR)
    x = rng.standard_normal(n)
    sw = sum(filt(x, "band", [f * .8, f * 1.25]) * np.exp(-0.5 * ((np.geomspace(500, 2600, n) - f) / (0.4 * f)) ** 2) for f in np.geomspace(500, 2600, 6))
    put(panmove(sw * np.sin(np.linspace(0, np.pi, n)) ** 2, -0.8, 0.8), 0.05, -35, rev=.5)
    K("boom-hit-soft", 0.12, -26, .8, hi=500, rev=.3)

    # boards arrive: a breath in, a soft floor as they settle
    for i, tb in enumerate(BOARDS):
        K("reverse-whoosh-short-soft", tb, -33 if i else -36, .8, hi=3500, rev=.3, p=-.2)
        K("impact-deep-soft", tb, -22 if i else -26, .9, hi=900, rev=.3)
        K("foley-card-touch", tb, -34, .8, hi=6000, rev=.4)

    # parts: the big ones seat one by one, the small ones are a fine rain. Never all at full weight
    ev = json.load(open(os.path.join(HERE, "work", "assembly_events.json")))
    parts = sorted([e for e in ev if e["kind"] == "part"], key=lambda e: e["t"])
    tt_ = np.array([e["t"] for e in parts])
    dens = np.array([((tt_ > t - .05) & (tt_ < t + .05)).sum() for t in tt_])     # parts landing within 50 ms either side
    SMALL = ["click-latch-soft", "click-clip-soft", "foley-plastic-touch", "foley-card-touch", "click-tap-soft", "click-rocker-soft"]
    last_big, n_big, n_rain = -1.0, 0, 0
    for e, dn in zip(parts, dens):
        t, s, p = e["t"], e["size_mm"], float(np.clip(e["x"] / 6.0, -.8, .8))
        if s >= 8 and t - last_big > 0.035:              # an individual seat, at most one every 35 ms
            last_big, n_big = t, n_big + 1
            w = float(np.clip((s - 8) / 14, 0, 1))        # 0 = 8 mm, 1 = 22 mm and up
            if s >= 16:
                K("mechanical-latch-heavy" if s >= 30 else "mechanical-latch-light", t, -27 + 3 * w, rng.uniform(.75, .9), p, hi=7000, rev=.3)
                K("impact-medium-soft" if s >= 30 else "impact-light-soft", t, -27 + 3 * w, rng.uniform(.7, .9), p, hi=2500, rev=.3)
            else:
                K(SMALL[rng.integers(len(SMALL))], t, -31 + 4 * w + rng.uniform(-2, 1), rng.uniform(.8, 1.15) - .15 * w, p, lo=300, hi=9000, rev=.25)
                if rng.random() < .4:
                    K("impact-light-soft", t, -34 + 3 * w, rng.uniform(.8, 1.0), p, hi=2000, rev=.25)
        else:                                            # rain: one tiny tick, quieter when many fall together
            n_rain += 1
            fc = float(np.clip(5200 * (1.6 / max(s, .5)) ** 0.45, 1800, 7000)) * rng.uniform(.85, 1.15)
            db = -37 + 3 * np.clip((s - 1) / 6, 0, 1) - 10 * np.log10(max(dn, 4) / 4.0) * 0.8 + rng.uniform(-3, 1)
            put(grain(rng, fc, rng.uniform(.0008, .0016), .55), t, db, p, rev=.3)
    print("  parts: %d individual seats, %d rain ticks" % (n_big, n_rain))

    # current: a switch, a low hum in the key of the music, soft pulses travelling along the traces
    for i, (a, b) in enumerate(zip(CUR_ON, CUR_OFF)):
        f0 = float(mtof((39, 44, 36, 46, 44)[i]))
        n = int((b - a + 0.3) * SR)
        t = np.arange(n) / SR
        h = np.sin(2 * np.pi * f0 * t) + .5 * np.sin(2 * np.pi * 2 * f0 * t + 1) + .28 * np.sin(2 * np.pi * 3 * f0 * t + 2) + .08 * np.sin(2 * np.pi * 5 * f0 * t)
        h *= 1 + .08 * np.sin(2 * np.pi * 2 * f0 * t)
        gl = filt(rng.standard_normal(n), "band", [1800, 3600]) * 0.03
        e = np.clip(t / .25, 0, 1) ** 2 * np.clip((b - a + .12 - t) / .18, 0, 1)
        put(pan2((h + gl) * e, 0.0), a, -34, rev=.15, norm=False)
        K("mechanical-switch-light", a, -27, .9, hi=8000, rev=.4)
        K("click-toggle-on-soft", a, -30, .8, hi=6000, rev=.3)
        K("click-toggle-off-soft", b, -34, .8, hi=5000, rev=.3)
        k = 0
        for tp in np.arange(bar(0), b - .25, BEAT / 2):          # on the music's eighth notes
            if tp < a + .15:
                continue
            m = int(.42 * SR)
            u = np.arange(m) / SR
            pl = (np.sin(2 * np.pi * 4 * f0 * u) + .5 * filt(rng.standard_normal(m), "band", [1500, 3200])) * np.exp(-0.5 * ((u - .16) / .07) ** 2)
            d = -1 if k % 2 else 1
            put(panmove(pl, -.7 * d, .7 * d), tp - .16, -38 + (2 if k % 2 == 0 else 0), rev=.35)
            k += 1

    # 27.6 the camera pulls back, the backplane swings in and the boards slide onto it
    K("whoosh-slow-soft", 28.0, -30, .45, hi=2200, rev=.3, p=-.3, p1=.3)
    K("mechanical-slider-heavy", 30.1, -30, .30, hi=2800, rev=.3, fi=.4)
    K("mechanical-lock-light", 30.1, -25, .8, hi=6000, rev=.35)
    K("impact-medium-soft", 30.1, -24, .75, hi=1500, rev=.3)
    for q in range(5):
        ts, p = 30.45 + .16 * q, -.5 + .25 * q
        K("foley-plastic-slide", ts, -35, .5, p, lo=300, hi=5000, rev=.3, fi=.1, fo=.1)
        K("click-snap-soft", ts + 1.35, -27, .85, p, hi=7000, rev=.35)
        K("impact-light-soft", ts + 1.35, -28, .8, p, hi=1800, rev=.3)
    # 32.2 - 35 rails and plates close: big soft metal
    for tm, f0, db, nm in ((33.4, 147, -21, "impact-deep-firm"), (34.0, 131, -22, "impact-deep-soft"), (35.0, 98, -19, "impact-deep-soft")):
        K("reverse-whoosh-medium-soft", tm, -34, .7, hi=2500, rev=.3)
        K(nm, tm, db, .85, hi=1400, rev=.35)
        put(metal(rng, f0), tm - .004, db - 6, rev=.5)
        K("mechanical-lock-heavy", tm, db - 5, .75, hi=4500, rev=.4)
    for q in range(4):                                            # the four rails, one after another
        K("mechanical-latch-heavy", 34.0 + .07 * q, -27, .7 + .04 * q, (-.6, .6, -.3, .3)[q], hi=5000, rev=.4)
    for q in range(9):                                            # plates: a short run of clicks into the close
        K("click-clip-soft", 34.55 + .05 * q + rng.uniform(-.01, .01), -34 + q * .5, rng.uniform(.75, 1.0), rng.uniform(-.7, .7), hi=7000, rev=.35)
    # 36.2 - 38.5 wires grow: fine fibres being drawn, rising
    n = int(2.3 * SR)
    t = np.arange(n) / SR
    x = rng.standard_normal(n)
    fz = np.geomspace(700, 2600, n)
    w = sum(filt(x, "band", [f * .8, f * 1.25]) * np.exp(-0.5 * ((fz - f) / (0.35 * f)) ** 2) for f in np.geomspace(700, 2600, 6))
    w *= (0.6 + 0.4 * np.sin(2 * np.pi * 23 * t)) * np.sin(np.linspace(0, np.pi, n)) ** 1.2
    put(panmove(w, -.5, .5), 36.2, -36, rev=.4)
    for tq in 36.25 + 2.2 * rng.random(26):
        put(grain(rng, rng.uniform(2500, 5000), .001, .5), tq, -40 + rng.uniform(-3, 2), rng.uniform(-.7, .7), rev=.3)
    # 38.3 payloads drop in, land 39.5
    K("whoosh-medium-soft", 39.38, -32, .55, hi=2500, rev=.3)
    for q in range(3):
        K("impact-medium-soft", 39.5 + .08 * q, -22 - q, .8 - .05 * q, (-.3, 0, .3)[q], hi=2200, rev=.35)
        K("mechanical-latch-light", 39.5 + .08 * q, -28, .8, (-.3, 0, .3)[q], hi=6000, rev=.35)
    # 39.4 - 42 solar panels close each face
    K("foley-card-slide", 40.0, -36, .5, lo=200, hi=4000, rev=.3, fi=.1, fo=.1)
    K("mechanical-ratchet-light", 40.6, -33, .8, hi=4500, rev=.35)
    for tm, db in ((40.9, -23), (41.7, -21)):
        for q in range(4):
            p = (-.6, .6, -.25, .25)[q]
            K("mechanical-latch-heavy", tm + .05 * q, db - 4, .72 + .03 * q, p, hi=5500, rev=.4)
            K("impact-heavy-soft", tm + .05 * q, db - 2 - q, .8, p, hi=2200, rev=.35)
        put(metal(rng, 110 if tm > 41 else 123, 1.0, .28), tm - .004, db - 7, rev=.5)
    K("impact-deep-soft", 41.7, -21, .85, hi=1000, rev=.35)
    # 42.8 power on: a relay, then everything hums and swells into the cut
    K("mechanical-switch-heavy", 42.8, -20, .85, hi=7000, rev=.4)
    put(thump(64, 46, .6, .2), 42.8, -17)
    n = int((CUT - 42.8) * SR)
    t = np.arange(n) / SR
    x = t / t[-1]
    h = np.zeros(n)
    for m, g in ((34, 1.0), (41, .7), (46, .6), (53, .35), (58, .25)):          # B flat and F: the chord the music is holding
        f0 = float(mtof(m))
        h += g * (np.sin(2 * np.pi * f0 * t) + .4 * np.sin(4 * np.pi * f0 * t + 1) + .2 * np.sin(6 * np.pi * f0 * t + 2))
    h *= 1 + .10 * np.sin(2 * np.pi * (4 + 10 * x) * t)                         # the pulses run faster and faster
    put(pan2(h * (0.25 + 0.75 * x ** 1.6), 0), 42.8, -22, rev=.2)
    nz = rng.standard_normal((n, 2))
    rise = sum(filt(nz, "band", [f * .75, f * 1.3]) * np.exp(-0.5 * ((np.geomspace(300, 2600, n) - f) / (0.35 * f)) ** 2)[:, None] for f in np.geomspace(300, 2600, 7))
    put(rise * (x ** 2.2)[:, None], 42.8, -27, rev=.3)
    for q, tq in enumerate(np.cumsum(np.geomspace(.36, .07, 16)) + 42.8):
        if tq < CUT - .05:
            put(grain(rng, 2600 + 120 * q, .0015, .5), tq, -36 + q * .7, (-.6, .6)[q % 2], rev=.4)

    # ---------------------------------------------------------------- 2. the station window, 46.5 - 60.4
    a, b = DARK1, SINK1 + 0.1
    n = int((b - a) * SR)
    t = np.arange(n) / SR
    mid = rng.standard_normal(n)
    side = rng.standard_normal(n)
    def tone_(z):
        return filt(z, "low", 160, 2) * 1.0 + filt(z, "band", [180, 800], 1) * 0.16 + filt(z, "band", [1800, 5000], 1) * 0.012
    room = np.stack([tone_(mid + .7 * side), tone_(mid - .7 * side)], 1)
    fan = (np.sin(2 * np.pi * 117.3 * t) + .4 * np.sin(2 * np.pi * 234.9 * t + 1) + .2 * np.sin(2 * np.pi * 352 * t)) * (1 + .15 * np.sin(2 * np.pi * .21 * t))
    room = room / np.sqrt((room ** 2).mean()) + 0.22 * fan[:, None]
    env = np.interp(t + a, [a, ROOM_IN + .4, RELEASE, SINK0, SINK0 + 1.6, SINK1 - .2, b], [0, 1, 1, 1, .45, .03, 0])
    dark = filt(room, "low", 140)
    w = np.clip((t + a - SINK0) / (SINK1 - SINK0), 0, 1)[:, None]               # the frame crosses: the room closes down
    put((room * (1 - w) + dark * w) * env[:, None], a, -55, norm=False)

    # 51.3 the deployer lets go: a spring and a slide, felt through the structure
    K("mechanical-latch-heavy", RELEASE, -30, .6, hi=900, rev=.2)
    put(thump(70, 42, .7, .22), RELEASE, -27, big=.15)
    n = int(.5 * SR)
    t = np.arange(n) / SR
    spring = np.sin(2 * np.pi * np.cumsum(96 + 30 * np.exp(-t / .08)) / SR + 1.2 * np.exp(-t / .1) * np.sin(2 * np.pi * 31 * t)) * np.exp(-t / .11)
    put(filt(spring, "low", 500), RELEASE + .01, -31, big=.15)
    n = int(2.6 * SR)
    t = np.arange(n) / SR
    sl = filt(rng.standard_normal(n), "band", [90, 420]) * np.exp(-t / .8) * np.clip(t / .05, 0, 1) * (1 + .3 * np.sin(2 * np.pi * 17 * t) * np.exp(-t / .5))
    put(panmove(sl, 0, .35), RELEASE + .02, -37, big=.2)

    # ---------------------------------------------------------------- 3. stars, 60.6 - 62.6: warm puffs of tuned air
    PENT = [58, 63, 65, 67, 70, 72, 75]
    # the brightest stars in the picture: when each one pops on, and where it is across the screen
    SKY = [(60.83, -.32), (60.98, .64), (61.24, -.28), (61.41, -.83), (61.51, -.39), (61.61, -.11), (61.71, -.14), (61.85, .03),
           (61.98, .69), (62.08, .68), (62.23, .81), (62.33, -.65), (62.45, .30)]
    st = np.array([a for a, _ in SKY])
    for i, ts in enumerate(st):
        m = PENT[rng.integers(len(PENT))]
        n = int(.6 * SR)
        t = np.arange(n) / SR
        f = float(mtof(m))
        e = np.clip(t / .012, 0, 1) * np.exp(-t / rng.uniform(.10, .16))
        puff = signal.lfilter(*signal.iirpeak(f, 18, fs=SR), rng.standard_normal(n))
        puff = puff / np.abs(puff).max() + 0.35 * np.sin(2 * np.pi * f * t)
        put(fades(puff * e, .001, .05), ts, -37 + rng.uniform(-3, 1.5) + 1.5 * i / 12, SKY[i][1], big=.9)
    STARS = [round(float(v), 3) for v in st]

    # ---------------------------------------------------------------- 4. the glide, antennas, panels (62.3 - 75)
    n = int(13.5 * SR)
    t = np.arange(n) / SR
    pres = filt(rng.standard_normal((n, 2)), "low", 70, 2) * np.interp(t, [0, 3.7, 6, 13.5], [0, 1, .8, 0])[:, None]
    put(pres, GLIDE, -36)
    for q in range(4):                                            # tape-spring antennas: release, then a damped wobble
        ta, p = ANT + .1 * q, (-.55, .55, -.2, .2)[q]
        f0 = float(mtof((46, 50, 53, 58)[q]))                    # B flat, D, F, B flat: they sit inside the chord
        wob = (9.5, 10.6, 11.4, 12.3)[q]
        n = int(1.7 * SR)
        t = np.arange(n) / SR
        dev = np.exp(-t / .42) * np.sin(2 * np.pi * wob * t)
        y = np.sin(2 * np.pi * np.cumsum(f0 * (1 + .05 * dev)) / SR) + .3 * np.sin(4 * np.pi * np.cumsum(f0 * (1 + .05 * dev)) / SR)
        y *= (0.25 + 0.75 * np.abs(dev)) * np.exp(-t / .5) * np.clip(t / .004, 0, 1)
        put(fades(filt(y, "low", 900), .001, .1), ta, -28 - .8 * q, p, big=.25)
        K("click-snap-soft", ta, -31, .7, p, hi=2500, rev=0, big=.2)
        put(thump(90, 60, .25, .06), ta, -30, p)
    n = int((PANEL_SEAT - PANEL0) * SR)                           # panels swing: slow hinge friction, four soft seats
    t = np.arange(n) / SR
    hg = filt(rng.standard_normal(n), "band", [120, 520]) * np.sin(np.linspace(0, np.pi, n)) ** 1.5 * (1 + .25 * np.sin(2 * np.pi * 6.5 * t))
    put(panmove(hg, -.3, .3), PANEL0, -40)
    for q in range(4):
        tp, p = PANEL_SEAT - .045 + .03 * q, (-.6, .6, -.25, .25)[q]
        K("mechanical-latch-light", tp, -31, .7, p, hi=1800, rev=0, big=.2)
        K("impact-medium-soft", tp, -26, .7, p, hi=800, rev=0, big=.15)
    put(thump(62, 44, .5, .18), PANEL_SEAT, -22, big=.1)

    # ---------------------------------------------------------------- 5. radio (77.4 - 82.3)
    def chirp(t0, db, f_lo, f_hi, p0, p1, lo_pass, big=.5, seed=1):
        y = packet(np.random.default_rng(seed), f_lo, f_hi)
        y = filt(filt(y, "low", lo_pass), "high", 250)
        put(panmove(y, p0, p1), t0, db, big=big)
    chirp(TX, -31, 622.25, 932.33, .0, .15, 2400, seed=3)                       # leaves the antenna: E flat / B flat
    for q, (tq, dq) in enumerate(((TX + .62, -40), (TX + 1.25, -47))):          # ...and thins out on its way down
        chirp(tq, dq, 622.25 * .5 ** ((q + 1) / 12), 932.33 * .5 ** ((q + 1) / 12), .15 + .15 * q, .3 + .15 * q, 1100 - 300 * q, big=.9, seed=3)
    put(thump(110, 80, .3, .08), TX_ARR, -40, .4, big=.8)                       # a breath of an arrival
    chirp(RX, -45, 466.16, 698.46, .45, .35, 700, big=.9, seed=5)               # the answer starts far below
    chirp(RX + .95, -40, 466.16, 698.46, .3, .2, 1100, big=.8, seed=5)
    chirp(RX_ARR - .03, -32, 698.46, 932.33, .1, .0, 2400, seed=5)              # and arrives: F / B flat
    put(grain(rng, 1800, .003, .7), RX_ARR, -36, big=.5)

    # ---------------------------------------------------------------- 6. glass, command pulse, payloads light
    put(air(rng, [70, 74, 79], 1.6, .5, .9, q=30), GLASS, -38, big=.6)
    K("foley-glass-slide", GLASS + .05, -38, .6, lo=400, hi=4500, rev=0, big=.5, fi=.1, fo=.2)
    npulse = 12
    for q in range(npulse):
        tq = CMD0 + (CMD1 - CMD0 - .1) * q / (npulse - 1)
        f = 880 * (311.1 / 880) ** (q / (npulse - 1))
        n = int(.14 * SR)
        t = np.arange(n) / SR
        y = np.sin(2 * np.pi * f * t) * np.clip(t / .008, 0, 1) * np.exp(-t / .035)
        put(fades(y, .001, .02), tq, -37 + q * .25, .25 * np.sin(q * 1.3), big=.4)
        put(grain(rng, 2400, .001, .5), tq, -44, big=.3)
    for q, tl in enumerate(LIGHTS):
        m = (51, 55, 58)[q]                                       # E flat, G, B flat: three payloads, one chord
        y = pluck(m, 1.6, 700, 160, .25, .7)
        put(y * np.clip(np.arange(len(y)) / (.012 * SR), 0, 1), tl, -28, (-.4, 0, .4)[q], big=.5)
        K("click-toggle-on-soft", tl, -34, .7, (-.4, 0, .4)[q], hi=3000, rev=0, big=.3)
        put(thump(80, 62, .3, .09), tl, -30, (-.4, 0, .4)[q])

    # ---------------------------------------------------------------- 7. Luminosity (87.5 - 94.5)
    n = int((RAIL1 - RAIL0) * SR)
    t = np.arange(n) / SR
    x = t / t[-1]
    prog = x * x * (3 - 2 * x)
    rail = filt(rng.standard_normal(n), "band", [260, 1300]) * (0.6 + 0.4 * np.sin(2 * np.pi * np.cumsum(8 + 26 * np.sin(np.pi * x)) / SR)) * np.sin(np.pi * x) ** .7
    put(panmove(rail, -.25, .25), RAIL0, -38, big=.25)
    for q, (f0, p) in enumerate(((233.1, -.4), (277.2, .4))):     # two springs take up the load: a faint rising ring
        sp = np.sin(2 * np.pi * np.cumsum(f0 * (1 + .22 * prog)) / SR) * (1 + .3 * np.sin(2 * np.pi * (13 + 2 * q) * t)) * np.sin(np.pi * x) ** 1.2
        put(sp, RAIL0, -43, p, big=.4)
    K("mechanical-lock-light", RAIL1, -27, .75, hi=4500, rev=0, big=.3)
    K("impact-medium-soft", RAIL1, -25, .75, hi=1200, rev=0, big=.2)
    put(thump(66, 48, .4, .12), RAIL1, -25)
    def beam(t0, notes, p0, p1, db, dur=.72):
        n = int(dur * SR)
        t = np.arange(n) / SR
        y = sum((np.sin(2 * np.pi * float(mtof(m)) * t) + .35 * np.sin(4 * np.pi * float(mtof(m)) * t + 1) + .12 * np.sin(6 * np.pi * float(mtof(m)) * t)) * g for m, g in notes)
        y = y * (1 + .06 * np.sin(2 * np.pi * 50 * t)) + .05 * filt(rng.standard_normal(n), "band", [900, 2500])
        put(panmove(y * env_ar(n, .05, .35), p0, p1), t0, db, big=.4)
    beam(BEAM, ((44, 1.0), (51, .7)), 0, .65, -27)                              # out: A flat + E flat
    beam(BEAM_BACK, ((51, 1.0), (58, .7)), .65, 0, -27)                         # back: the same shape a fifth higher
    beam(BEAM_BACK + .75, ((44, 1.0), (51, .6), (58, .4)), 0, 0, -41, LUM1 - BEAM_BACK - .9)   # the link holds, quietly

    # ---------------------------------------------------------------- 8. PEEC (94.5 - 101)
    n = int((PEEC1 - LUM1) * SR)
    put(air(rng, [72, 79, 84], PEEC1 - LUM1, 1.2, 1.2, q=60), LUM1, -47, big=.5)
    for q, tq in enumerate(np.arange(LUM1 + .5, PEEC1 - .4, 1 / 6.0)):          # the lattice: an even, tiny grid
        if tq < ION - .02 or tq > ION + .6:
            put(grain(rng, 3100 if q % 2 else 2600, .0009, .7), tq, -50 + 4 * np.sin(np.pi * (tq - LUM1) / (PEEC1 - LUM1)), (-.5, .5, -.2, .2)[q % 4], big=.4)
    crack = filt(rng.standard_normal(int(.03 * SR)) * np.exp(-np.arange(int(.03 * SR)) / SR / .0018), "low", 6500)
    put(crack, ION, -23, big=.25)                                               # heavy ion: sharp, small, deep
    K("impact-light-hard", ION, -25, 1.1, hi=5000, rev=0, big=.3)
    K("impact-deep-hard", ION, -24, .8, hi=300, rev=0, big=.1)
    put(thump(64, 40, .9, .30, 1.4), ION, -21)
    tq, k = ION + .08, 0
    while tq < PEEC1 - .3:                                                      # the leak: a trickle that thins but does not settle
        x = (tq - ION) / (PEEC1 - ION)
        put(grain(rng, rng.uniform(900, 3200) * (1 - .4 * x), rng.uniform(.001, .003), .4), tq, -34 - 9 * x + rng.uniform(-4, 2), rng.uniform(-.5, .5), big=.4)
        tq += rng.exponential(1 / (38 * (1 - x) ** 1.6 + 4))
        k += 1
    n = int((PEEC1 - ION) * SR)
    t = np.arange(n) / SR
    un = (np.sin(2 * np.pi * 61.7 * t) + np.sin(2 * np.pi * 65.4 * t) + .3 * np.sin(2 * np.pi * 123.4 * t) + .3 * np.sin(2 * np.pi * 130.8 * t)) * np.interp(t, [0, .3, 2.5, n / SR], [0, 1, .5, 0])
    put(un, ION, -33)

    # ---------------------------------------------------------------- 9. NDANT (101 - 107): the field swings between two poles
    n = int((NDANT1 - PEEC1) * SR)
    t = np.arange(n) / SR
    w = 0.5 - 0.5 * np.cos(2 * np.pi * 0.55 * t)
    e = env_ar(n, .7, .8)
    nz = rng.standard_normal(n)
    out = np.zeros((n, 2))
    for m, g, p in ((55, 1 - w, -.6), (58, w, .6)):               # G on the left, B flat on the right
        f = float(mtof(m))
        y = np.sin(2 * np.pi * f * t) + .22 * np.sin(4 * np.pi * f * t + 1) + .07 * np.sin(6 * np.pi * f * t)
        br = signal.lfilter(*signal.iirpeak(2 * f, 12, fs=SR), nz)
        out += pan2((y + .5 * br / np.abs(br).max()) * (0.08 + 0.92 * g ** 1.5) * e, p)
    put(out, PEEC1, -31, big=.5)

    # ---------------------------------------------------------------- 10. Nextage (107 - 113): logic working in waves
    for wv, t0 in enumerate(np.arange(NDANT1, NEXT1 - .5, 1.8)):
        for s in range(13):
            tq = t0 + s * 0.1125
            g = np.sin(np.pi * (s + .5) / 13) ** 1.2
            if s % 3 == 0:
                put(grain(rng, 1900, .0022, .75), tq, -31 + 5 * g, -.5, big=.35)
                K("click-tap-soft", tq, -33 + 5 * g, .8, -.5, hi=5000, rev=0, big=.2)
            if s % 4 == 0:
                put(grain(rng, 2550, .0020, .75), tq, -31 + 5 * g, .5, big=.35)
            if s % 2 == 1:
                put(grain(rng, 3300, .0010, .5), tq, -39 + 4 * g, 0.0, big=.3)
    put(grain(rng, 4200, .0012, .3), HIT, -29, .2, big=.4)                      # a particle: one tick, nothing falters
    put(thump(120, 70, .2, .05), HIT, -30, .2)

    # ---------------------------------------------------------------- 11. data runs up, glass turns solid, last pulse
    tq = NEXT1 + .05
    while tq < 115.45:
        x = (tq - NEXT1) / 2.45
        put(grain(rng, 800 * 5 ** x * rng.uniform(.92, 1.08), .0016, .7), tq, -42 + 5 * x + rng.uniform(-2, 1), .3 * np.sin(9 * x), big=.4)
        tq += 0.10 * (1 - .65 * x) * rng.uniform(.8, 1.2)
    n = int(2.5 * SR)
    t = np.arange(n) / SR
    up = np.sin(2 * np.pi * np.cumsum(155.6 * 2 ** (t / 2.5)) / SR) * np.sin(np.linspace(0, np.pi, n)) ** 1.5
    put(up, NEXT1, -40, big=.4)
    K("reverse-whoosh-medium-soft", SOLID, -35, .7, hi=2200, rev=0, big=.3)
    K("impact-medium-soft", SOLID, -27, .7, hi=700, rev=0, big=.2)
    put(thump(60, 44, .5, .16), SOLID, -24)
    chirp(LAST_TX, -35, 622.25, 932.33, 0, .2, 2000, big=.8, seed=3)
    chirp(LAST_TX + .62, -45, 587.3, 880.0, .2, .4, 1000, big=.9, seed=3)

    # ---------------------------------------------------------------- 12. the station slides away (117.8 - 127)
    n = int(9.5 * SR)
    t = np.arange(n) / SR
    y = filt(rng.standard_normal(n), "low", 110, 2)
    y = y / np.abs(y).max() + .35 * np.sin(2 * np.pi * 51.9 * t) * (1 + .2 * np.sin(2 * np.pi * .3 * t))
    put(panmove(y * np.interp(t, [0, 2.4, 4.5, 9.5], [0, 1, .7, 0]), -.5, .5), ORBIT, -31)

    # ---------------------------------------------------------------- rooms
    wet_room = reverb(R, make_room()) * 0.8
    wet_big = filt(reverb(B, filt(make_room(1.8, 3, early=False), "low", 4500)), "high", 120) * 0.5
    sfx = D + wet_room + wet_big
    return sfx.astype(F32), STARS


# =====================================================================================
#  MUSIC
#  Theme ("SquidSat"), E flat major:  G4  B flat4 | E flat5 . . D5 | B flat4 . C5 .   (3 5 | 8 7 | 5 6)
#  It rises a sixth to the octave, leans on the seventh, falls back and ends open on the sixth.
#  Only at the very end does it get its seventh and eighth notes: B flat, then home to E flat.
# =====================================================================================
SFX_IN_MIX = 4.0            # +12 dB: the effects sit just under the music in the assembly and lead in the science scenes
G4, Bb4, C5, D5, Eb5 = 67, 70, 72, 74, 75


def build_music(stars):
    rng = np.random.default_rng(23)
    G = {k: buf() for k in ("perc", "pads", "lead", "low")}
    SEND = buf()

    def put(bus, x, t, db, p=0.0, rv=0.3, norm="peak"):
        if norm == "rms":
            g = 10 ** (db / 20) / (np.sqrt((x ** 2).mean() * (1 if x.ndim == 1 else 2)) + 1e-12)
        else:
            g = 10 ** (db / 20) / (np.abs(x).max() + 1e-12)
        if x.ndim == 1:
            x = pan2(x, p)
        add(G[bus], x, t, g)
        if rv:
            add(SEND, x, t, g * rv)

    def snap(m, pcs):
        return min((abs(c - m) + (.1 if c > m else 0), c) for c in range(m - 6, m + 7) if c % 12 in pcs)[1]

    def sing(notes, db, k=3, v0="oo", v1=None, glass_db=None, wood_db=None, low=False, rv=.55, breath=.22, rel=None):
        """a line: (time, midi, seconds). Notes overlap a little so the line is sung, not typed"""
        for i, (t, m, d) in enumerate(notes):
            r_ = rel if (rel and i == len(notes) - 1) else min(.5, d * .4)
            a_ = min(.22, d * .3)
            put("lead", choir(rng, m, d + .22, k=k, a=a_, r=r_, v0=v0, v1=v1, breath=breath), t - .03, db, rv=rv, norm="rms")
            if low:
                put("lead", choir(rng, m - 12, d + .22, k=max(2, k - 1), a=a_, r=r_, v0=v0, v1=v1, breath=breath * .7), t - .03, db - 3, rv=rv, norm="rms")
            if glass_db is not None:
                put("lead", glass(rng, m, d + .5, min(.3, d * .4), r_ + .3), t - .02, glass_db, rng.uniform(-.3, .3), rv=.7, norm="rms")
            if wood_db is not None:
                put("perc", wood(rng, m, 1.2, .35, 2.4), t, wood_db, rng.uniform(-.2, .2), rv=.45)

    # ------------------------------------------------------------------ assembly, 96 BPM
    BLOCKS = {1: ({3, 5, 7, 10, 0}, [51, 58, 65, 70], 39), 3: ({8, 10, 0, 3, 5}, [51, 56, 63, 70, 72], 44),
              5: ({0, 3, 7, 10, 5}, [48, 55, 58, 63, 67], 36), 7: ({10, 3, 5, 0, 7}, [46, 53, 58, 63, 65], 46), 8: ({10, 2, 5, 0, 7}, [46, 53, 58, 62, 65], 46),
              9: ({8, 0, 3, 7, 10}, [44, 51, 55, 60, 67], 44), 10: ({10, 0, 3, 5, 8}, [46, 53, 60, 63, 65], 46),
              11: ({3, 7, 10, 5, 0}, [39, 51, 58, 63, 67, 70], 39), 12: ({8, 0, 3, 7, 10}, [44, 51, 58, 60, 67], 44),
              13: ({0, 3, 7, 10, 5}, [48, 55, 58, 63, 67], 36), 14: ({8, 0, 3, 7, 10}, [44, 51, 58, 60, 67], 44),
              15: ({5, 8, 0, 3, 7}, [41, 53, 56, 60, 63, 67], 41), 16: ({10, 3, 5, 0, 8}, [46, 53, 58, 63, 65], 46),
              17: ({10, 3, 5, 0, 7}, [34, 46, 53, 58, 60, 63, 65], 34)}
    A_ST, A_NT = [0, 3, 6, 8, 11, 14], [63, 58, 67, 63, 58, 65]          # 3+3+2 | 3+3+2: never four on the floor
    B_ST, B_NT = [2, 5, 7, 10, 13, 15], [70, 67, 72, 70, 67, 75]          # the answer falls in the gaps
    cur = None
    starts = sorted(BLOCKS)
    for k in range(1, 18):
        if k in BLOCKS:
            cur = BLOCKS[k]
            nxt = [s for s in starts if s > k]
            end = bar(nxt[0]) if nxt else CUT
            x = (k - 1) / 16.0
            last = not nxt
            put("pads", pad(rng, cur[1], end - bar(k) + (.5 if last else 1.6), 650 + 1100 * x ** 1.3, .9 if not last else 2.2, .012 if last else 1.5), bar(k) - .5,
                -33 + 9 * x + (4 if last else 0), rv=.4, norm="rms")
        pcs, chord, root = cur
        x = (k - 1) / 16.0
        for s in range(16):
            ts = bar(k, s / 4)
            if ts > CUT - .12:
                break
            h = rng.uniform(-.007, .007)
            acc = 1.5 if s in (0, 8) else 0.0
            if s in A_ST and not (k == 1 and s not in (0, 6, 11)):
                m = snap(A_NT[A_ST.index(s)], pcs)
                put("perc", wood(rng, m, .6, .35 + .35 * x, 1.0), ts + h, -25 + 7 * x + acc + rng.uniform(-2, .5), -.45, rv=.3)
                if k >= 15:
                    put("perc", wood(rng, m + 12, .4, .5, .7), ts + h, -31 + 5 * x, -.2, rv=.3)
            if k >= 3 and s in B_ST and not (k < 5 and s not in (2, 7, 10, 15)):
                m = snap(B_NT[B_ST.index(s)], pcs)
                put("perc", pluck(m, .5, 1100 + 700 * x, 250, .05, .13), ts + h, -29 + 7 * x + rng.uniform(-2, .5), .45, rv=.35)
            if k >= 5 and s in (0, 6, 10):
                put("low", pluck(root + (7 if s == 10 and k % 2 == 0 else 0), .7, 380 + 300 * x, 100, .12, .32), ts + h / 2, -22 + 5 * x - (0 if s == 0 else 3), rv=.08)
            if k >= 7 and s in (0, 7, 10):
                put("low", thump(66, 50, .4, .13), ts, -22 + 5 * x - (0 if s == 0 else 4), rv=.1)
            if k >= 11 and s in (4, 12):
                put("perc", clap(rng), ts + rng.uniform(0, .008), -28 + 6 * x, rng.uniform(-.25, .25), rv=.5)
            if k >= 13 and s == 15:
                put("perc", clap(rng, .15, 700), ts, -33 + 5 * x, .3, rv=.5)
            if k >= 13 and s % 2 == 0:
                sh = filt(rng.standard_normal(int(.07 * SR)), "band", [3500, 7500]) * np.exp(-np.arange(int(.07 * SR)) / SR / .018)
                put("perc", fades(sh, .004, .01), ts + h, -41 + 5 * x + (3 if s % 4 == 2 else 0), .3 * (-1) ** (s // 2), rv=.3)
            if k == 17 and s % 2 == 0:                               # the roll into the cut
                put("low", thump(70, 52, .3, .09), ts, -24 + 9 * (ts - bar(17)) / (CUT - bar(17)), rv=.1)
    put("pads", air(rng, [75, 82], CUT - .1, 2.0, .012), 0.1, -43, rv=.5, norm="rms")
    for b in ("pads",):
        G[b] *= ramp([(0, .7), (27.6, 1), (42.6, 1.1), (CUT, 1.5), (CUT + .1, 1), (DUR, 1)])[:, None]
    # logo: bowed glass, an open fifth
    put("lead", glass(rng, 63, 3.2, 1.2, 1.6), 0.15, -34, -.3, rv=.8, norm="rms")
    put("lead", glass(rng, 70, 3.0, 1.4, 1.6), 0.35, -36, .3, rv=.8, norm="rms")

    # the theme, a little more each time a board is done
    def th(t_down, n, beat=BEAT, last=2.0):
        full = [(t_down - 2 * beat, G4, beat), (t_down - beat, Bb4, beat), (t_down, Eb5, 3 * beat), (t_down + 3 * beat, D5, beat),
                (t_down + 4 * beat, Bb4, 2 * beat), (t_down + 6 * beat, C5, last * beat)]
        return full[:n]
    for t, m, d in th(bar(3), 3):
        put("perc", wood(rng, m, 1.4, .3, 2.6), t, -21, 0.0, rv=.5)                        # 3 notes, wood alone
    for t, m, d in th(bar(5), 4):
        put("perc", wood(rng, m, 1.4, .3, 2.6), t, -21, 0.0, rv=.5)                        # 4 notes, glass joins
        put("lead", glass(rng, m, d + .6, .2, .6), t, -33, .2, rv=.7, norm="rms")
    sing(th(bar(7), 4), -31, k=1, glass_db=-33, wood_db=-21)                               # one voice hums along
    sing(th(bar(9), 5), -29, k=2, glass_db=-32, wood_db=-21)                               # 5 notes
    sing(th(bar(11), 6), -25, k=3, glass_db=-30, wood_db=-20, low=True)                    # the camera pulls back: all 6
    sing([(bar(13), 79, 2 * BEAT), (bar(13, 2), 77, BEAT), (bar(13, 3), 75, BEAT), (bar(14), 72, 2 * BEAT), (bar(14, 2), 70, 2 * BEAT)],
         -25, k=3, v0="oo", v1="oh", glass_db=-30, low=True)                               # an answer, coming down
    sing([(bar(15, 2), 68, BEAT), (bar(15, 3), 72, BEAT), (bar(16), 77, 4 * BEAT)], -23, k=3, v0="oo", v1="oh", glass_db=-29, low=True)
    # power on: the first two notes again, by everyone. The third one is the cut
    d1 = CUT - bar(17, 3)
    put("lead", choir(rng, G4, BEAT + .2, k=4, a=.15, r=.2, v0="oh", v1="ah"), bar(17, 2), -19, rv=.5, norm="rms")
    put("lead", choir(rng, G4 - 12, BEAT + .2, k=3, a=.15, r=.2, v0="oh", v1="ah"), bar(17, 2), -21, rv=.5, norm="rms")
    put("lead", choir(rng, Bb4, d1, k=4, a=.15, r=.006, v0="oh", v1="ah"), bar(17, 3), -17, rv=.5, norm="rms")
    put("lead", choir(rng, Bb4 - 12, d1, k=3, a=.15, r=.006, v0="oh", v1="ah"), bar(17, 3), -19, rv=.5, norm="rms")
    ds = CUT - bar(17)
    for m, db in ((58, -27), (63, -28), (65, -28), (53, -27)):
        put("pads", choir(rng, m, ds, k=2, a=ds * .95, r=.006, v0="oo", v1="ah"), bar(17), db, rv=.5, norm="rms")
    for m, fc, db in ((46, 1300, -22), (41, 1000, -24), (34, 520, -21)):
        put("low", horn(rng, m, ds, fc, ds, .008), bar(17), db, rv=.3, norm="rms")

    # ------------------------------------------------------------------ the window: almost nothing
    put("lead", glass(rng, 58, RELEASE - 49.0 + 1.5, 1.6, 1.8), 49.0, -52, 0, rv=.8, norm="rms")       # one held B flat, barely there
    # 51.3 music breathes in under the pan, then sinks with the frame
    for m, p_ in ((56, -.5), (63, .4), (67, -.2), (70, .5)):
        put("pads", choir(rng, m, SINK1 - RELEASE - .5, k=2, a=4.2, r=3.6, v0="oo", breath=.35), RELEASE + .5 + rng.uniform(0, .5), -37, p_, rv=.6, norm="rms")
    put("pads", air(rng, [63, 70], SINK1 - RELEASE - .3, 3.5, 3.5), RELEASE + .3, -44, rv=.6, norm="rms")
    put("low", horn(rng, 44, SINK1 - RELEASE - 1.5, 420, 4.0, 3.5), RELEASE + 1.2, -38, rv=.3, norm="rms")

    # ------------------------------------------------------------------ 62.3 SquidSat glides out of the dark: the theme, wide. 48 BPM
    SB = 1.25
    t66 = EARTH
    put("low", horn(rng, 34, t66 - GLIDE + .3, 520, t66 - GLIDE, .5), GLIDE, -27, rv=.3, norm="rms")       # B flat below: the held breath
    put("pads", air(rng, [58, 65, 70], t66 - GLIDE + .5, 3.0, .8), GLIDE, -40, rv=.6, norm="rms")
    put("pads", pad(rng, [46, 53, 58, 65], t66 - GLIDE + .6, 800, 3.2, .9), GLIDE + .2, -34, rv=.5, norm="rms")
    sing([(t66 - 2 * SB, G4, SB), (t66 - SB, Bb4, SB)], -24, k=2, glass_db=-30, rv=.6)
    mel = [(t66, Eb5, 2 * SB), (t66 + 2 * SB, D5, SB), (t66 + 3 * SB, Bb4, 2 * SB), (t66 + 5 * SB, C5, 4.2)]
    sing(mel, -16.5, k=4, v0="oh", v1="ah", glass_db=-25, low=True, rv=.6, breath=.18, rel=3.2)
    CH = [(t66, 2 * SB, [51, 58, 63, 67, 70, 75], 39), (t66 + 2 * SB, SB, [50, 58, 62, 65, 70, 77], 38),
          (t66 + 3 * SB, 2 * SB, [48, 55, 58, 63, 67, 70], 36), (t66 + 5 * SB, 5.0, [44, 51, 58, 60, 67, 72, 75], 32)]
    for i, (t, d, ch, root) in enumerate(CH):
        last = i == 3
        put("pads", pad(rng, ch, d + (1.2 if not last else 0), 2100, .35 if i else .25, 1.1 if not last else 4.0), t - .12, -22.5, rv=.45, norm="rms")
        for m in ch[1:5]:
            put("pads", choir(rng, m, d + .5, k=2, a=.4, r=.8 if not last else 3.5, v0="oo", v1="oh"), t - .1, -31, rv=.5, norm="rms")
        put("low", horn(rng, root, d + .4, 700, .2, .5 if not last else 3.8), t - .03, -21, rv=.25, norm="rms")
        put("low", horn(rng, root + 12, d + .4, 800, .25, .5 if not last else 3.8), t - .03, -25, rv=.25, norm="rms")
        n = int((d + .3) * SR)
        put("low", np.sin(2 * np.pi * float(mtof(root if root > 34 else root + 12)) / 2 * 2 * np.arange(n) / SR) * env_ar(n, .15, .3 if not last else 3.5), t, -22, rv=0, norm="rms")
    put("low", thump(54, 37, 1.6, .55), t66, -15, rv=.25)                                      # one soft, very large drum
    put("low", thump(50, 35, 1.4, .5), t66 + 5 * SB, -19, rv=.25)
    put("pads", air(rng, [75, 82, 87], 10.5, 1.0, 4.0, q=30), t66 - .3, -33, rv=.7, norm="rms")       # light on the edge of the Earth

    # ------------------------------------------------------------------ 77 - 117.8 the science: listening
    put("pads", pad(rng, [51, 58, 65], 7.5, 700, 2.0, 2.5), 76.2, -37, rv=.5, norm="rms")
    put("pads", air(rng, [63, 70], 7.5, 2.0, 2.5), 76.5, -44, rv=.6, norm="rms")
    for q, (m, t) in enumerate(((67, GLASS), (70, GLASS + .6), (74, GLASS + 1.2))):          # it turns to glass: bowed glass, E flat major 7
        put("lead", glass(rng, m, LUM0 - t + 1.0, 1.3, 2.2), t, -37, (-.5, .5, 0)[q], rv=.8, norm="rms")
    put("pads", pad(rng, [51, 58, 62], 5.5, 650, 1.5, 2.0), GLASS - .3, -38, rv=.5, norm="rms")
    put("pads", pad(rng, [44, 51, 58, 62, 63], LUM1 - LUM0 + 1.2, 800, 1.8, 2.2), LUM0 - .3, -35, rv=.5, norm="rms")     # Luminosity: A flat, lydian, warm
    put("lead", choir(rng, 63, 2.8, k=2, a=.8, r=1.4, v0="oo"), BEAM_BACK + .7, -35, rv=.7, norm="rms")                  # the link holds: one voice
    put("low", horn(rng, 36, PEEC1 - LUM1 + .5, 380, 2.0, 2.5), LUM1, -36, rv=.3, norm="rms")                             # PEEC: a low C and one glass G
    put("lead", glass(rng, 67, ION - LUM1 + .3, 1.5, .8), LUM1 + .2, -40, -.2, rv=.8, norm="rms")
    put("lead", glass(rng, 66, 4.6, 1.0, 3.2), ION + .15, -37, .25, rv=.8, norm="rms")                                    # after the strike: F sharp, a tritone against the C
    put("pads", pad(rng, [44, 51, 55], NDANT1 - PEEC1 + 1.0, 700, 1.5, 2.0), PEEC1 - .2, -36, rv=.5, norm="rms")          # NDANT: A flat under the G / B flat swing
    # Nextage: two small wooden patterns that interlock, one cell per wave (1.8 s = 8 steps)
    ST = 0.225
    NA, NB = {0: 65, 3: 72, 6: 68}, {2: 70, 5: 75, 7: 72}
    put("pads", pad(rng, [41, 53, 56, 60, 67], 5.0, 750, 1.2, 1.6), NDANT1 - .3, -36, rv=.5, norm="rms")
    put("pads", pad(rng, [46, 53, 58, 63, 65], 6.0, 850, 1.5, 2.0), NDANT1 + 4.2, -35, rv=.5, norm="rms")
    for i in range(int(round((NEXT1 - NDANT1) / ST))):
        s, wv, ts = i % 8, i // 8, NDANT1 + i * ST
        g = min(1.0, (i + 4) / 20.0)
        if s in NA and (wv > 0 or s != 3):
            put("perc", wood(rng, NA[s], .5, .3, .9), ts, -31 + 4 * g, -.5, rv=.45)
        if s in NB and wv >= 1 and (wv > 1 or s != 5):
            put("perc", pluck(NB[s], .4, 1100, 250, .05, .12), ts, -33 + 4 * g, .5, rv=.45)
    for i, m in enumerate((58, 63, 65, 67, 70, 72, 75, 77, 79, 82)):                         # the data climbs back to the antenna
        put("perc", wood(rng, m, .6, .3, 1.2), NEXT1 + i * ST, -30 + i * .5, -.4 + .08 * i, rv=.5)
    put("pads", air(rng, [58, 65], ORBIT - 115.2 + 1.0, 1.2, 1.6), 115.2, -42, rv=.6, norm="rms")

    # ------------------------------------------------------------------ 117.8 the last orbit: the theme once more, and home
    tf = 121.5
    put("pads", pad(rng, [39, 51, 58, 65, 70], tf - ORBIT + .8, 800, 2.6, 1.0), ORBIT, -30, rv=.5, norm="rms")
    put("low", horn(rng, 39, tf - ORBIT + .4, 420, 2.5, .6), ORBIT, -30, rv=.3, norm="rms")
    sing([(tf - 2 * SB, G4, SB), (tf - SB, Bb4, SB)], -25, k=2, glass_db=-31, rv=.6)
    mel = [(tf, Eb5, 2 * SB), (tf + 2 * SB, D5, SB), (tf + 3 * SB, Bb4, 2 * SB), (tf + 5 * SB, C5, 2 * SB), (tf + 7 * SB, Bb4, DEEP - tf - 7 * SB),
           (DEEP, Eb5, 6.8)]
    sing(mel[:-1], -19, k=4, v0="oo", v1="oh", glass_db=-26, low=True, rv=.65, breath=.2)
    sing(mel[-1:], -22, k=4, v0="oo", v1="oh", glass_db=-26, low=True, rv=.65, breath=.2, rel=4.0)
    CH = [(tf, 2 * SB, [51, 58, 63, 67, 70, 75], 39), (tf + 2 * SB, SB, [50, 58, 62, 65, 70, 77], 38), (tf + 3 * SB, 2 * SB, [48, 55, 58, 63, 67, 70], 36),
          (tf + 5 * SB, 2 * SB, [44, 51, 58, 60, 67, 72], 32), (tf + 7 * SB, DEEP - tf - 7 * SB, [46, 56, 60, 63, 68], 34),
          (DEEP, 7.2, [39, 46, 51, 58, 63, 67, 70, 75], 39)]
    for i, (t, d, ch, root) in enumerate(CH):
        last = i == len(CH) - 1
        put("pads", pad(rng, ch, d + (1.2 if not last else 0), 1800 if not last else 1500, .4, 1.1 if not last else 4.5), t - .12, -24.5 - (4.5 if last else 0), rv=.5, norm="rms")
        for m in ch[1:5]:
            put("pads", choir(rng, m, d + .5, k=2, a=.45, r=.8 if not last else 4.2, v0="oo", v1=None if last else "oh"), t - .1, -32 - (3 if last else 0), rv=.55, norm="rms")
        put("low", horn(rng, root, d + .4, 620, .25, .5 if not last else 4.4), t - .03, -23 - (3 if last else 0), rv=.25, norm="rms")
        n = int((d + .3) * SR)
        put("low", np.sin(2 * np.pi * float(mtof(root if root > 34 else root + 12)) * np.arange(n) / SR) * env_ar(n, .15, .3 if not last else 4.2), t, -24, rv=0, norm="rms")
    put("low", thump(54, 37, 1.6, .55), tf, -19, rv=.25)
    put("low", thump(52, 36, 1.8, .6), DEEP, -18, rv=.25)
    put("pads", air(rng, [63, 70, 75], 7.6, 1.5, 4.5), DEEP - .5, -42, rv=.7, norm="rms")
    put("pads", air(rng, [75, 82, 87], DEEP - tf + .5, 1.5, 3.0, q=30), tf - .3, -36, rv=.7, norm="rms")

    # ------------------------------------------------------------------ mix
    if os.environ.get("SQ_DEBUG"):
        print("  music layers, dB RMS per section")
        for nm, b in G.items():
            print("   %-5s" % nm, " ".join("%6.1f" % (10 * np.log10((b[int(a * SR):int(c * SR)].astype(np.float64) ** 2).mean() * 2 + 1e-12)) for a, c, _ in SECTIONS))
    big = filt(make_room(1.9, 5, early=False), "low", 5000)
    wet = reverb(SEND, big) * 0.5
    dry = G["perc"] + G["pads"] + G["lead"] + G["low"]
    mus = (dry + wet).astype(np.float64)
    mus = mus + 0.90 * filt(mus, "high", 1800, 1)                 # a soft shelf: the instruments are dark by nature, this lets them breathe
    mus = np.tanh(mus * 1.2) / 1.2
    # nothing of the music in the dark between the window and the stars, and none before the release
    mus *= ramp([(0, 1), (CUT, 1), (CUT + .01, 0), (48.9, 0), (49.0, 1), (SINK0, 1), (SINK0 + 1.5, .5), (SINK1 - .15, 0), (GLIDE - .05, 0), (GLIDE, 1),
                 (DEEP - .4, 1), (DEEP + 1.2, .68), (DUR, .68)])[:, None]     # the last chord is given room, not weight
    return mus


# =====================================================================================
#  CHECKS
# =====================================================================================
SECTIONS = [(0, 27.6, "boards"), (27.6, 42.8, "structure"), (42.8, 45, "power-on swell"), (45.05, 46.5, "black"), (46.6, 51.3, "window"),
            (51.3, 57.1, "release, pan"), (57.1, 60.4, "sink"), (60.6, 62.6, "stars"), (62.6, 66, "glide in"), (66, 77, "Earth, deploy"),
            (77, 87.5, "radio, glass"), (87.5, 94.5, "Luminosity"), (94.5, 101, "PEEC"), (101, 107, "NDANT"), (107, 113, "Nextage"),
            (113, 117.8, "data up"), (117.8, 132, "final orbit"), (132, 136.4, "hold"), (136.4, 139.9, "fade"), (139.9, 140, "end")]


def onset(x, t, win=0.10, lo=None, hi=None, frac=0.5):
    m = x.mean(1).astype(np.float64)
    a, b = int((t - win) * SR), int((t + win) * SR)
    seg = m[max(0, a - 9600):b + 9600]
    if lo or hi:
        seg = filt(seg, "band" if lo and hi else ("high" if lo else "low"), [lo, hi] if lo and hi else (lo or hi), 2)
    e = np.sqrt(np.maximum(ndimage.uniform_filter1d(seg ** 2, 96), 0))[min(9600, a):][:b - a]
    return (a + int(np.argmax(e >= frac * e.max()))) / SR


def sec_lufs(x, a, b):
    s = x[int(a * SR):int(b * SR)]
    return lufs(s, gated=False) if np.abs(s).max() > 0 else -np.inf


def clicks(x):
    ds = np.abs(np.diff(x, axis=0)).max(1)
    near = np.maximum(ndimage.maximum_filter1d(np.roll(ds, 3), 96, origin=47), ndimage.maximum_filter1d(np.roll(ds, -3), 96, origin=-48))
    lone = np.where((ds > 0.02) & (ds > 8 * near))[0]
    return len(lone), [round(j / SR, 3) for j in lone[:8]], float(ds.max()), float(np.argmax(ds) / SR)


def check():
    files = {}
    for nm in ("sfx", "music", "mix_sfx", "mix_full"):
        p = os.path.join(OUT, nm + ".wav")
        if os.path.exists(p):
            files[nm] = rd24(p)
    print("\nFILES (48 kHz stereo 24 bit)")
    for nm, x in files.items():
        z = x[int(DARK0 * SR):int(DARK1 * SR)]
        nc, where, big, bigt = clicks(x)
        print("  %-9s %.3f s  LUFS-I %6.2f  peak %6.2f dBFS  true peak %6.2f dBTP  DC %+.1e  |black 45.05-46.5| max %g  last sample %g  lone steps %d %s (largest step %.3f at %.2f s)"
              % (nm, len(x) / SR, lufs(x), 20 * np.log10(np.abs(x).max() + 1e-12), 20 * np.log10(true_peak(x) + 1e-12), x.mean(), np.abs(z).max(), np.abs(x[-1]).max(), nc, where, big, bigt))
    if "mix_full" in files and "sfx" in files and "music" in files:
        print("  sfx.wav + music.wav - mix_full.wav: max abs difference %.2e" % np.abs(files["sfx"] + files["music"] - files["mix_full"]).max())
    print("\nLOUDNESS PER SECTION (LUFS, ungated; -inf = digital zero)")
    print("  %-16s %-13s" % ("", "") + "".join("%10s" % k for k in files))
    for a, b, lab in SECTIONS:
        print("  %-16s %5.1f-%5.1f  " % (lab, a, b) + "".join("%10.1f" % sec_lufs(x, a, b) for x in files.values()))
    if "sfx" in files:
        s = files["sfx"]
        print("\nONSETS in sfx.wav (cue -> measured, ms late)")
        ev = [("board %d lands" % (i + 1), t, None, 600) for i, t in enumerate(BOARDS)]
        ev += [("current %d on (switch)" % (i + 1), t, 2500, None) for i, t in enumerate(CUR_ON)]
        ev += [("backplane seats", 30.1, 1500, None), ("base", 33.4, None, 500), ("rails", 34.0, None, 500), ("plates", 35.0, None, 500),
               ("payloads land", 39.5, None, 800), ("panels", 40.9, 800, None), ("deployable panels", 41.7, 800, None), ("power on", 42.8, 2000, None),
               ("deployer release", RELEASE, None, 300), ("first star", 60.83, 250, None), ("antenna 1", ANT, None, 1500), ("antenna 4", ANT + .3, 1500, None),
               ("panels seat", PANEL_SEAT, None, 300), ("radio out", TX, 400, 1500), ("radio back arrives", RX_ARR, 600, 1500), ("command pulse", CMD0, 500, 1500),
               ("payload light 1", LIGHTS[0], None, 400), ("payload light 2", LIGHTS[1], None, 400), ("payload light 3", LIGHTS[2], None, 400),
               ("Luminosity seats", RAIL1, None, 300), ("beam out", BEAM, None, 400), ("beam back", BEAM_BACK, None, 600), ("ion strike", ION, 2000, None),
               ("particle hit", HIT, 3500, None), ("glass solid", SOLID, None, 300), ("last pulse", LAST_TX, 400, 1500)]
        worst = 0
        for name, tt, lo, hi in ev:
            m = onset(s, tt, 0.05 if name in ("backplane seats", "antenna 4", "command pulse", "first star", "panels") else 0.10, lo, hi)
            worst = max(worst, abs(m - tt))
            print("  %-24s %7.2f -> %8.3f  %+5.0f" % (name, tt, m, 1000 * (m - tt)))
        print("  worst %.0f ms (one frame at 30 fps is 33 ms; soft attacks read late by design)" % (1000 * worst))


def spectro(names=("mix_full", "sfx", "music")):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axs = plt.subplots(len(names), 1, figsize=(22, 4.2 * len(names)))
    for ax, nm in zip(np.atleast_1d(axs), names):
        p = os.path.join(OUT, nm + ".wav")
        if not os.path.exists(p):
            continue
        x = rd24(p).mean(1)
        f, t, S = signal.spectrogram(x, SR, nperseg=4096, noverlap=2048)
        k = f <= 12000
        ax.pcolormesh(t, f[k], 10 * np.log10(S[k] + 1e-16), vmin=-130, vmax=-40, cmap="magma", shading="auto")
        ax.set_yscale("symlog", linthresh=200)
        ax.set_ylim(20, 12000)
        ax.set_yticks([30, 60, 125, 250, 500, 1000, 2000, 4000, 8000]); ax.set_yticklabels(["30", "60", "125", "250", "500", "1k", "2k", "4k", "8k"])
        ax.set_xticks(np.arange(0, 141, 5)); ax.set_title(nm); ax.set_xlim(0, 140)
    plt.tight_layout(); plt.savefig(os.path.join(TMP, "spectrogram.png"), dpi=70); plt.close()


# =====================================================================================
def main():
    os.makedirs(OUT, exist_ok=True); os.makedirs(TMP, exist_ok=True)
    arg = sys.argv[1] if len(sys.argv) > 1 else "all"
    if arg == "check":
        check(); spectro(); return
    print("sound effects...")
    sfx, stars = build_sfx()
    sfx = finish(sfx)
    print("  stars at", stars)
    json.dump({"stars": stars, "kit_used": sorted(USED)}, open(os.path.join(TMP, "sfx_info.json"), "w"), indent=1)
    y, _ = master(sfx, -20.0)
    wav24(os.path.join(OUT, "mix_sfx.wav"), y)
    if arg == "sfx":
        wav24(os.path.join(OUT, "sfx.wav"), sfx)          # provisional: replaced by the stem at mix level when the music exists
        check(); spectro(("mix_sfx",)); return
    print("music...")
    mus = finish(build_music(stars))
    full, (s_stem, m_stem) = master(sfx * SFX_IN_MIX + mus, -16.0, (sfx * SFX_IN_MIX, mus))
    wav24(os.path.join(OUT, "mix_full.wav"), full)
    wav24(os.path.join(OUT, "sfx.wav"), s_stem)
    wav24(os.path.join(OUT, "music.wav"), m_stem)
    check(); spectro()


if __name__ == "__main__":
    main()
