"""Render the villa's night sounds from nothing: no recordings, no downloads, no AI service.

Every sound here is built from noise and sine waves by small physical models, written out below, so the files
are the studio's own work and need no credit. They replace the Freesound previews in tools/unreal/audio_manifest.json
that the PC could not download (Jacob's rule: nothing downloaded or bought).

    pip install numpy scipy soundfile pyloudnorm
    python tools/audio/render_nature.py [output dir]           (default art/audio/original)
    python tools/audio/render_nature.py --only SFX_Clock_Strike

Output: 48 kHz 16-bit FLAC. Sounds placed in the level (clock, sea, cricket in a pot, steps) are mono so Unreal can
place them in space; the 2D beds (crickets, dawn, room tone) are stereo. Loops are built on a circle (noise shaped in
the frequency domain, events wrapped round the end), so the last sample runs into the first with no seam and no fade.
Every file is loudness-normalised (section LEVELS), so the manifest's level_db alone sets how loud it plays.
The same seed gives the same file, sample for sample.

How each sound is made (the numbers are the models' knobs):
  clock      tick: an escapement click ringing a few wooden-case modes, tick and tock a little apart.
             chime and strike: struck rod gongs, each a sum of inharmonic partials with their own decays,
             through the case's resonance and the parlor's reverb. The quarter phrase is the studio's own four notes.
  crickets   Oecanthus pellucens (the Italian tree cricket, a soft trill near 2.6 kHz) and Gryllus field crickets
             (three-pulse chirps near 4.7 kHz), many individuals at distances, panned, the far ones dulled.
  cicada     one disturbed Cicada orni at night: tymbal clicks at about 220 Hz, rising, held, dropping away.
  sea        small waves on rocks: swell, crash, spray, wash, bubbles, and the backwash draining through pebbles.
  birds      collared doves, house sparrows, a blackbird far off and a gull over the water, the first light.
  steps      leather dress shoes: heel then sole. Tile rings, rug thuds, limestone grits, shell crunches and tinkles.
"""
import math, os, sys
import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt, sosfiltfilt, fftconvolve

SR = 48000
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = os.path.join(REPO, 'art', 'audio', 'original')


# ---------------------------------------------------------------- helpers

def t_axis(n):
    return np.arange(n) / SR


def bp(x, lo, hi, order=2):
    return sosfilt(butter(order, [lo, hi], 'band', fs=SR, output='sos'), x, axis=0)


def lp(x, hz, order=2):
    return sosfilt(butter(order, hz, 'low', fs=SR, output='sos'), x, axis=0)


def hp(x, hz, order=2):
    return sosfilt(butter(order, hz, 'high', fs=SR, output='sos'), x, axis=0)


def shaped_noise(rng, n, curve, channels=1):
    """Noise that loops perfectly: white noise shaped in the frequency domain by curve(freqs) (amplitude)."""
    out = []
    f = np.fft.rfftfreq(n, 1 / SR)
    g = curve(np.maximum(f, 1.0))
    g[0] = 0.0
    for _ in range(channels):
        spec = np.fft.rfft(rng.standard_normal(n)) * g
        out.append(np.fft.irfft(spec, n))
    y = np.stack(out, axis=1)
    return y / (np.abs(y).max() + 1e-12)


def circ_lp(x, hz, slope=2):
    """Circular low-pass (keeps a loop seamless): divide the spectrum by a smooth Butterworth-shaped curve."""
    n = len(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    g = 1 / np.sqrt(1 + (f / hz) ** (2 * slope))
    return np.fft.irfft(np.fft.rfft(x, axis=0) * (g[:, None] if x.ndim == 2 else g), n, axis=0)


def circ_band(x, lo, hi, slope=2):
    n = len(x)
    f = np.maximum(np.fft.rfftfreq(n, 1 / SR), 1.0)
    g = 1 / np.sqrt(1 + (f / hi) ** (2 * slope)) / np.sqrt(1 + (lo / f) ** (2 * slope))
    return np.fft.irfft(np.fft.rfft(x, axis=0) * (g[:, None] if x.ndim == 2 else g), n, axis=0)


def smooth_random(rng, n, cycles, depth=1.0):
    """A slow random curve that is periodic over n samples: a few low Fourier terms with random phases."""
    t = np.arange(n) / n
    y = np.zeros(n)
    for k in range(1, cycles + 1):
        y += rng.uniform(0.3, 1.0) / k * np.sin(2 * math.pi * k * t + rng.uniform(0, 2 * math.pi))
    y /= np.abs(y).max() + 1e-12
    return y * depth


def add_wrapped(buf, start, y):
    """Add event y into buf at start, wrapping round the end (buf is a loop)."""
    n = len(buf)
    if len(y) > n:
        y = y[:n]
    idx = (int(start) + np.arange(len(y))) % n
    buf[idx] += y


def add_at(buf, start, y):
    s = int(start)
    if s >= len(buf):
        return
    e = min(len(buf), s + len(y))
    buf[s:e] += y[:e - s]


def pan(y, p):
    """Equal-power pan of a mono signal, p from -1 (left) to 1 (right)."""
    a = (p + 1) * math.pi / 4
    return np.stack([y * math.cos(a), y * math.sin(a)], axis=1)


def reverb_ir(rng, seconds, rt60, lo=200.0, hi=6000.0, channels=1, predelay=0.0, early=()):
    """A small synthetic room: decaying filtered noise, decorrelated per channel, plus optional early reflections."""
    n = int(seconds * SR)
    t = t_axis(n)
    env = 10 ** (-3 * t / rt60)
    out = []
    for c in range(channels):
        x = rng.standard_normal(n) * env
        x = bp(x, lo, hi)
        # high frequencies die faster: blend in a darker copy over time
        dark = lp(x, hi / 4)
        w = np.clip(t / rt60, 0, 1)
        x = x * (1 - w) + dark * w
        pd = int(predelay * SR)
        x = np.concatenate([np.zeros(pd), x])[:n]
        for d, g in early:
            k = int(d * SR) + c * 37
            if k < n:
                x[k] += g
        out.append(x / (np.sqrt(np.sum(x ** 2)) + 1e-12))
    return np.stack(out, axis=1) if channels > 1 else out[0]


def convolve(x, ir, wet, circular=False):
    """Dry plus wet. circular=True keeps a loop seamless (the tail wraps onto the start). A mono IR is used on every
    channel; a stereo IR on a mono signal makes it stereo."""
    if x.ndim == 1 and ir.ndim == 2:
        x = np.stack([x] * ir.shape[1], axis=1)
    if x.ndim == 1:
        chans = [fftconvolve(x, ir)]
    else:
        chans = [fftconvolve(x[:, c], ir[:, c % ir.shape[1]] if ir.ndim == 2 else ir) for c in range(x.shape[1])]
    y = np.stack(chans, axis=1) if x.ndim == 2 else chans[0]
    n = len(x)
    if circular:
        folded = y[:n].copy()
        tail = y[n:]
        while len(tail):
            k = min(n, len(tail))
            folded[:k] += tail[:k]
            tail = tail[k:]
        return x + wet * folded
    out = wet * y
    out[:n] += x
    return out


def env_ad(n, attack, decay_tau, curve=1.0):
    t = t_axis(n)
    a = np.clip(t / max(attack, 1e-5), 0, 1) ** curve
    return a * np.exp(-np.maximum(t - attack, 0) / decay_tau)


def modal(freqs, amps, taus, n, rng=None, detune=0.0):
    """A struck body: decaying sines (one per mode)."""
    t = t_axis(n)
    y = np.zeros(n)
    for f, a, tau in zip(freqs, amps, taus):
        if rng is not None and detune:
            f *= 1 + rng.uniform(-detune, detune)
        if f >= SR / 2 - 500:
            continue
        ph = 0 if rng is None else rng.uniform(0, 2 * math.pi)
        y += a * np.exp(-t / tau) * np.sin(2 * math.pi * f * t + ph)
    return y


def fade_edges(y, a=0.002, r=0.02):
    na, nr = int(a * SR), int(r * SR)
    if na:
        y[:na] *= np.linspace(0, 1, na)[:, None] if y.ndim == 2 else np.linspace(0, 1, na)
    if nr:
        y[-nr:] *= np.linspace(1, 0, nr)[:, None] if y.ndim == 2 else np.linspace(1, 0, nr)
    return y


def trim_tail(y, floor_db=-70.0, keep=0.05):
    """Cut a one-shot where it has died below floor_db of its peak, with a short fade."""
    mono = np.abs(y).max(axis=1) if y.ndim == 2 else np.abs(y)
    thr = mono.max() * 10 ** (floor_db / 20)
    above = np.nonzero(mono > thr)[0]
    end = min(len(y), (above[-1] if len(above) else len(y)) + int(keep * SR))
    return fade_edges(y[:end].copy(), a=0, r=min(0.05, end / SR / 4))


# ---------------------------------------------------------------- clock

PARLOR_EARLY = ((0.011, 0.5), (0.017, 0.35), (0.026, 0.3), (0.037, 0.2))


def case_resonance(x, rng):
    """The longcase's wooden trunk: a handful of resonant bumps, added to the dry strike."""
    body = np.zeros_like(x)
    for f, q, g in ((180, 6, 0.5), (310, 8, 0.4), (520, 10, 0.25), (870, 12, 0.12)):
        bw = f / q
        body += g * bp(x, f - bw / 2, f + bw / 2)
    return x + body


def clock_tick(rng, seconds=8):
    """A seconds pendulum: one beat a second, tick and tock alternating. Loops (8 beats)."""
    n = seconds * SR
    buf = np.zeros(n)
    for k in range(seconds):
        tock = k % 2
        m = int(0.25 * SR)
        click = np.zeros(m)
        # escape wheel tooth on pallet: a hard click, then the drop a few milliseconds later
        for j, (d, g) in enumerate(((0.0, 1.0), (0.0045 + 0.001 * tock, 0.45), (0.011, 0.12))):
            s = int(d * SR)
            imp = rng.standard_normal(int(0.0012 * SR)) * np.hanning(int(0.0012 * SR)) * g
            click[s:s + len(imp)] += imp
        metal = modal([2350 + 260 * tock, 3900, 5600 - 300 * tock, 7200], [1.0, 0.6, 0.4, 0.2],
                      [0.006, 0.004, 0.003, 0.002], m, rng, detune=0.01)
        wood = modal([410 - 30 * tock, 690, 1150], [0.7, 0.5, 0.3], [0.018, 0.012, 0.008], m, rng)
        y = fftconvolve(click, metal * 0.6 + wood * 0.9)[:m]
        y = case_resonance(y, rng)
        y *= (0.85 if tock else 1.0) * rng.uniform(0.95, 1.05)
        start = int((k + (0.012 if tock else 0.0) + rng.uniform(-0.002, 0.002)) * SR)
        add_wrapped(buf, start, y)
    ir = reverb_ir(np.random.default_rng(91), 1.2, 0.8, 150, 7000, early=PARLOR_EARLY)
    return convolve(buf, ir, 0.18, circular=True)


# Rod gong partials. A struck rod has stiff-bar modes (1, 2.76, 5.40, 8.93); a clock gong is also coiled and its
# hammer excites close pairs of modes, which beat slowly: that shimmer is what makes it sound like a clock and not
# a synth. Ratios and decays below were set against published modal data for clock gongs, then by eye on spectra.
GONG = [  # ratio, amplitude, decay seconds (at the strike's fundamental of about 200 Hz)
    (1.000, 1.00, 3.2), (1.004, 0.55, 2.9), (2.756, 0.55, 1.7), (2.771, 0.30, 1.5),
    (5.404, 0.28, 0.80), (5.43, 0.12, 0.7), (8.933, 0.12, 0.40), (13.34, 0.06, 0.22), (18.6, 0.03, 0.12)]


def gong(f0, rng, seconds, hammer=1.0, damp=1.0):
    n = int(seconds * SR)
    y = modal([f0 * r for r, _, _ in GONG],
              [a * (hammer ** (i / 3)) for i, (_, a, _) in enumerate(GONG)],
              [d * damp * (200.0 / f0) ** 0.35 for _, _, d in GONG], n, rng, detune=0.0015)
    # leather-faced hammer: a short thud and a soft click at the strike
    thud = rng.standard_normal(int(0.006 * SR)) * np.hanning(int(0.006 * SR))
    thud = bp(np.concatenate([thud, np.zeros(400)]), 300, 3000) * 0.25 * hammer
    y[:len(thud)] += thud
    att = int(0.0015 * SR)
    y[:att] *= np.linspace(0, 1, att)
    rel = int(0.6 * SR)                                       # let it die out, never stop it with a click
    y[-rel:] *= np.cos(np.linspace(0, math.pi / 2, rel)) ** 2
    return y


def parlor(x, rng, wet=0.22):
    ir = reverb_ir(np.random.default_rng(92), 2.0, 1.1, 150, 6000, early=PARLOR_EARLY)
    return convolve(case_resonance(x, rng), ir, wet)


# The quarter phrase: the studio's own four notes in D (not Westminster and not any existing chime).
QUARTER = [('A4', 0.00, 1.0), ('F#4', 0.62, 0.85), ('G4', 1.24, 0.9), ('D4', 1.86, 1.05)]


def hz(name):
    names = {'C': 0, 'C#': 1, 'D': 2, 'D#': 3, 'E': 4, 'F': 5, 'F#': 6, 'G': 7, 'G#': 8, 'A': 9, 'A#': 10, 'B': 11}
    m = 12 * (int(name[-1]) + 1) + names[name[:-1]]
    return 440.0 * 2 ** ((m - 69) / 12)


def clock_chime(rng):
    n = int(6.5 * SR)
    y = np.zeros(n)
    for note, at, vel in QUARTER:
        add_at(y, at * SR, gong(hz(note), rng, 5.0, hammer=0.8 * vel, damp=0.75) * vel)
    return trim_tail(parlor(y, rng), -60)


def clock_strike(rng):
    y = gong(hz('D3'), rng, 7.0, hammer=1.25, damp=1.15)
    y += 0.35 * gong(hz('D3') * 1.5007, rng, 7.0, hammer=0.6, damp=0.9)   # the gong's coil gives a faint fifth
    return trim_tail(parlor(y, rng, 0.25), -60)


# ---------------------------------------------------------------- insects

def tree_cricket_trill(rng, dur, carrier, rate, level):
    """Oecanthus pellucens: a soft, liquid trill, pulses at `rate` per second on one carrier."""
    n = int(dur * SR)
    t = t_axis(n)
    f = carrier * (1 + 0.004 * np.sin(2 * math.pi * rng.uniform(0.2, 0.6) * t))
    phase = 2 * math.pi * np.cumsum(f) / SR + rng.uniform(0, 6.28)
    pulse_phase = (rate * t + rng.uniform(0, 1)) % 1.0
    duty = rng.uniform(0.55, 0.7)
    gate = np.where(pulse_phase < duty, np.maximum(np.sin(math.pi * np.minimum(pulse_phase / duty, 1)), 0) ** 1.5, 0.0)
    y = gate * (np.sin(phase) + 0.08 * np.sin(2 * phase))
    shape = np.minimum(1, t / rng.uniform(0.15, 0.4)) * np.minimum(1, (dur - t) / 0.08)
    shape *= 1 + 0.12 * np.sin(2 * math.pi * rng.uniform(0.3, 0.9) * t)
    return y * shape * level


def field_cricket_chirp(rng, carrier, level, pulses=None):
    """Gryllus: three or four pulses of about 20 ms, 35 ms apart, each falling a little in pitch."""
    pulses = pulses or int(rng.choice([3, 3, 4, 4, 5]))
    n = int(0.25 * SR)
    y = np.zeros(n)
    for p in range(pulses):
        m = int(rng.uniform(0.016, 0.022) * SR)
        t = t_axis(m)
        f = carrier * (1.015 - 0.03 * t / t[-1])
        ph = 2 * math.pi * np.cumsum(f) / SR
        e = np.sin(math.pi * t / t[-1]) ** 2 * (1 - 0.15 * p / pulses)
        add_at(y, (p * rng.uniform(0.033, 0.038)) * SR, e * (np.sin(ph) + 0.15 * np.sin(2 * ph) + 0.05 * np.sin(3 * ph)))
    return y * level


def distance(y, metres):
    """Air absorbs the highs; nearer is louder."""
    cut = float(np.clip(16000 / (1 + metres / 6), 2500, 16000))
    return lp(y, cut) / max(1.0, metres / 2)


def crickets_bed(rng, seconds=32):
    n = seconds * SR
    buf = np.zeros((n, 2))
    # tree crickets: the summer-night trill, 7 of them in the garden and down the cliff
    for i in range(7):
        carrier = rng.uniform(2350, 3000)
        rate = rng.uniform(38, 55)
        metres = rng.uniform(6, 40)
        p = rng.uniform(-0.9, 0.9)
        y = np.zeros(n)
        tpos = rng.uniform(0, 3)
        while tpos < seconds:
            dur = rng.uniform(1.5, 7.0)
            add_wrapped(y, tpos * SR, tree_cricket_trill(rng, dur, carrier, rate, 1.0))
            tpos += dur + rng.uniform(0.25, 2.2)
        buf += pan(distance(y, metres), p)
    # field crickets: the "cri-cri", each one steady, five of them
    for i in range(5):
        carrier = rng.uniform(4300, 5100)
        metres = rng.uniform(8, 35)
        p = rng.uniform(-1, 1)
        interval = rng.uniform(0.33, 0.55)
        y = np.zeros(n)
        tpos = rng.uniform(0, 1)
        while tpos < seconds:
            if rng.random() < 0.04:                                         # a pause, as real ones take
                tpos += rng.uniform(1.0, 3.0)
                continue
            add_wrapped(y, tpos * SR, field_cricket_chirp(rng, carrier, rng.uniform(0.8, 1.0)))
            tpos += interval * rng.uniform(0.97, 1.03)
        buf += pan(distance(y, metres), p) * 0.8
    # the night itself: a whisper of air so the bed is never digital silence
    air = shaped_noise(rng, n, lambda f: 1 / np.sqrt(f) * (1 / (1 + (f / 3000) ** 2)), 2) * 0.004
    ir = reverb_ir(np.random.default_rng(93), 1.5, 1.2, 800, 9000, channels=2, predelay=0.02)
    return convolve(buf + air, ir, 0.35, circular=True)


def cricket_solo(rng, seconds=12):
    """One field cricket in a terracotta pot, close: steady chirps, one short rest. Loops."""
    n = seconds * SR
    y = np.zeros(n)
    carrier = 4650.0
    tpos = 0.0
    rest = rng.uniform(5, 7)
    while tpos < seconds - 0.3:
        if abs(tpos - rest) < 0.2:
            tpos += 1.4
            continue
        add_wrapped(y, tpos * SR, field_cricket_chirp(rng, carrier, rng.uniform(0.9, 1.0), pulses=4))
        tpos += 0.42 * rng.uniform(0.985, 1.015)
    # the pot: a hollow ring of the clay under the song
    pot = sum(g * bp(y, f * 0.97, f * 1.03) for f, g in ((1250, 0.3), (2600, 0.2)))
    ir = reverb_ir(np.random.default_rng(94), 0.6, 0.35, 500, 10000, early=((0.004, 0.4), (0.009, 0.25)))
    return convolve(y + pot, ir, 0.15, circular=True)


def cicada_rasp(rng):
    """One cicada woken by the lamp: a tymbal buzz that swells, holds, and sags away. One-shot."""
    dur = 4.2
    n = int(dur * SR)
    t = t_axis(n)
    rise, hold = 0.6, 2.2
    level = np.clip(t / rise, 0, 1) ** 2 * np.where(t < rise + hold, 1.0, np.exp(-(t - rise - hold) / 0.35))
    rate = 225 * (0.85 + 0.15 * np.clip(t / rise, 0, 1)) * np.where(t > rise + hold, 1 - 0.35 * np.clip((t - rise - hold) / 1.0, 0, 1), 1)
    phase = np.cumsum(rate) / SR
    # each tymbal buckle is a click that rings the abdomen's air sac (about 5.5 kHz and 7 kHz)
    clicks = np.zeros(n)
    k = np.nonzero(np.diff(np.floor(phase)) > 0)[0]
    clicks[k] = rng.uniform(0.7, 1.0, len(k))
    body = modal([5400, 7100, 3600, 10400], [1.0, 0.6, 0.3, 0.15], [0.0012, 0.0009, 0.0015, 0.0005], int(0.01 * SR))
    y = fftconvolve(clicks, body)[:n]
    y += 0.25 * bp(rng.standard_normal(n), 4000, 9000) * (np.abs(y) > 0.05)  # rasp grit
    y *= level * (1 + 0.25 * np.sin(2 * math.pi * 11 * t))                      # the wing-flick wobble
    y = distance(y, 4)
    ir = reverb_ir(np.random.default_rng(95), 1.2, 0.9, 800, 9000, early=((0.008, 0.4), (0.019, 0.3)))
    return trim_tail(convolve(y, ir, 0.2), -55)


# ---------------------------------------------------------------- sea

def bubble(rng, f0, level):
    """A bubble's ringing as it forms: a sine whose pitch rises as it rises (Minnaert resonance)."""
    tau = rng.uniform(0.008, 0.03)
    m = int(5 * tau * SR)
    t = t_axis(m)
    f = f0 * (1 + rng.uniform(0.1, 0.6) * t / (5 * tau))
    return level * np.exp(-t / tau) * np.sin(2 * math.pi * np.cumsum(f) / SR)


def pebble_trickle(rng, n, density, metres):
    """Backwash through shingle: many tiny knocks of stone on stone. density is knocks a second (array of n)."""
    y = np.zeros(n)
    p = density / SR
    hits = np.nonzero(rng.random(n) < p)[0]
    for h in hits:
        f = rng.uniform(1800, 6000)
        m = int(0.004 * SR)
        g = rng.uniform(0.2, 1.0) ** 2
        add_wrapped(y, h, g * modal([f, f * 1.7], [1, 0.4], [0.0008, 0.0005], m))
    return lp(y, 9000 / (1 + metres / 20))


def sea_rocks(rng, seconds=48):
    """A calm August night below the cliff: waves breaking on rocks about every 7 s. Mono, loops."""
    n = seconds * SR
    t = t_axis(n)
    out = np.zeros(n)
    # the swell itself: a slow low roar, periodic over the loop
    swell_env = 0.65 + 0.35 * smooth_random(rng, n, 6)
    out += 0.6 * circ_lp(shaped_noise(rng, n, lambda f: 1 / f)[:, 0], 220) * swell_env
    # the far sea: a broad soft hiss from the whole bay
    out += 0.16 * circ_band(shaped_noise(rng, n, lambda f: 1 / np.sqrt(f))[:, 0], 300, 3000) * (0.8 + 0.2 * smooth_random(rng, n, 9))
    # waves, on a circle so the loop has no seam
    times = []
    tpos = rng.uniform(0, 2)
    while tpos < seconds - 3:
        times.append(tpos)
        tpos += rng.uniform(5.0, 8.0)
    for at in times:
        size = rng.uniform(0.55, 1.0)
        m = int(10.0 * SR)
        tt = t_axis(m)
        crash_t = rng.uniform(0.6, 1.2)                   # build-up as the wave climbs the rock
        build = np.clip(tt / crash_t, 0, 1) ** 3
        after = np.exp(-np.maximum(tt - crash_t, 0) / rng.uniform(0.25, 0.45))
        wash = np.exp(-np.maximum(tt - crash_t, 0) / rng.uniform(1.3, 2.0)) * (tt > crash_t * 0.8)
        drain = np.clip((tt - crash_t - 0.8) / 1.0, 0, 1) * np.exp(-np.maximum(tt - crash_t - 1.2, 0) / 1.6)
        noise = rng.standard_normal(m)
        crash = bp(noise, 180, 2500) * (build * 0.6 + after) * 1.0
        thump = lp(rng.standard_normal(m), 120) * np.exp(-np.maximum(tt - crash_t, 0) / 0.18) * (tt > crash_t - 0.03) * 6
        spray = bp(rng.standard_normal(m), 2500, 9000) * np.exp(-np.maximum(tt - crash_t - 0.05, 0) / 0.5) * (tt > crash_t) * 0.35
        washn = bp(rng.standard_normal(m), 400, 5000) * wash * 0.45
        # the wash's colour sinks as it spreads: blend in a low-passed copy over time
        washn = washn * np.exp(-tt / 3) + lp(washn, 1200) * (1 - np.exp(-tt / 3))
        pebbles = pebble_trickle(rng, m, 900 * drain * size, 15) * 0.9
        bubbles = np.zeros(m)
        bdens = 220 * (wash * 0.7 + drain * 0.5) * size
        for h in np.nonzero(rng.random(m) < bdens / SR)[0]:
            add_at(bubbles, h, bubble(rng, rng.uniform(500, 2400), rng.uniform(0.05, 0.2)))
        wave = (crash + thump + spray + washn) * size + pebbles + bubbles * 0.7
        add_wrapped(out, at * SR, wave)
    out = circ_lp(out, 7000)                                  # 30 m of air from the cliff top (circular: no seam)
    ir = reverb_ir(np.random.default_rng(96), 2.0, 1.4, 150, 5000, early=((0.03, 0.4), (0.07, 0.3), (0.12, 0.2)))
    return convolve(out, ir, 0.25, circular=True)


# ---------------------------------------------------------------- dawn birds

def whistle(rng, contour, dur, harm=(1.0, 0.12, 0.04), vib=(0, 0), level=1.0, attack=0.02, release=0.04):
    """A bird note: frequency follows contour(u) for u in 0..1, a few weak harmonics, smooth ends."""
    n = int(dur * SR)
    u = np.linspace(0, 1, n)
    f = contour(u)
    if vib[0]:
        f = f * (1 + vib[1] * np.sin(2 * math.pi * vib[0] * u * dur))
    ph = 2 * math.pi * np.cumsum(f) / SR
    y = sum(a * np.sin((k + 1) * ph) for k, a in enumerate(harm))
    a, r = max(1, int(attack * SR)), max(1, int(release * SR))
    e = np.ones(n)
    e[:a] = np.sin(np.linspace(0, math.pi / 2, a)) ** 2
    e[-r:] = np.cos(np.linspace(0, math.pi / 2, r)) ** 2
    return y * e * level


def dove_call(rng):
    """Collared dove: 'coo-COOO-coo', the sound of every Italian morning. Hollow, low, nasal."""
    base = rng.uniform(480, 540)
    parts = [(0.0, 0.28, 1.00, 0.7), (0.38, 0.62, 1.04, 1.0), (1.12, 0.36, 0.93, 0.75)]
    y = np.zeros(int(1.7 * SR))
    for at, dur, rel, lev in parts:
        contour = lambda u, b=base * rel: b * (0.97 + 0.05 * np.sin(math.pi * u) - 0.02 * u)
        note = whistle(rng, contour, dur, harm=(1.0, 0.25, 0.08, 0.03), level=lev, attack=0.06, release=0.1)
        add_at(y, at * SR, note)
    return bp(y, 300, 2500)


def sparrow_chirp(rng):
    """House sparrow 'chilp': a quick harmonic down-up sweep."""
    dur = rng.uniform(0.06, 0.12)
    f0 = rng.uniform(3200, 4300)
    kind = rng.integers(3)
    if kind == 0:
        contour = lambda u: f0 * (1.25 - 0.45 * u + 0.25 * u ** 3)
    elif kind == 1:
        contour = lambda u: f0 * (0.85 + 0.35 * np.sin(math.pi * u))
    else:
        contour = lambda u: f0 * (1.3 - 0.5 * u)
    return whistle(rng, contour, dur, harm=(1.0, 0.35, 0.12), level=rng.uniform(0.5, 1.0), attack=0.005, release=0.02)


def sparrow_bout(rng):
    y = np.zeros(int(2.5 * SR))
    tpos = 0.0
    for _ in range(rng.integers(3, 9)):
        add_at(y, tpos * SR, sparrow_chirp(rng))
        tpos += rng.uniform(0.15, 0.35)
    return y


def blackbird_phrase(rng):
    """A blackbird far off: a few mellow fluted notes with glides, then a short squeaky twitter."""
    y = np.zeros(int(3.5 * SR))
    tpos = 0.0
    for _ in range(rng.integers(3, 6)):
        a, b = rng.uniform(1400, 2600, 2)
        dur = rng.uniform(0.12, 0.35)
        c = rng.uniform(-0.15, 0.15)
        note = whistle(rng, lambda u, a=a, b=b, c=c: a + (b - a) * u + c * a * np.sin(math.pi * u), dur,
                       harm=(1.0, 0.06), vib=(rng.uniform(20, 35), 0.01), level=rng.uniform(0.6, 1.0), attack=0.025, release=0.05)
        add_at(y, tpos * SR, note)
        tpos += dur + rng.uniform(0.03, 0.12)
    for _ in range(rng.integers(4, 10)):                               # the twitter at the end
        f = rng.uniform(4500, 7500)
        note = whistle(rng, lambda u, f=f: f * (1 + 0.3 * np.sin(math.pi * 2 * u)), 0.035, harm=(1.0, 0.1), level=0.35, attack=0.004, release=0.01)
        add_at(y, tpos * SR, note)
        tpos += rng.uniform(0.04, 0.07)
    return y


def gull_call(rng):
    """A yellow-legged gull out over the water: a rough, nasal 'kyow' falling at the end."""
    dur = rng.uniform(0.45, 0.7)
    f0 = rng.uniform(950, 1150)
    contour = lambda u: f0 * (0.8 + 0.35 * np.sin(math.pi * np.minimum(u * 1.4, 1)) - 0.25 * np.clip(u - 0.6, 0, 1))
    y = whistle(rng, contour, dur, harm=(0.6, 1.0, 0.7, 0.45, 0.3, 0.18), vib=(65, 0.03), attack=0.03, release=0.12)
    n = len(y)
    rough = 1 + 0.35 * np.sign(np.sin(2 * math.pi * 70 * t_axis(n)))  # the throat's rasp
    return bp(y * rough, 600, 6000)


def dawn_birds(rng, seconds=48):
    """First light on the island: doves on the roof, sparrows in the lemon trees, a blackbird, one gull. Stereo loop."""
    n = seconds * SR
    buf = np.zeros((n, 2))

    def place(sound_fn, count, metres, pan_range, jitter=1.0):
        for k in range(count):
            at = (k + rng.uniform(0, jitter)) * seconds / count
            y = sound_fn(rng)
            buf_y = distance(y, rng.uniform(*metres))
            st = pan(buf_y, rng.uniform(*pan_range))
            idx = (int(at * SR) + np.arange(len(st))) % n
            buf[idx] += st

    place(dove_call, 7, (10, 18), (-0.7, -0.2), 0.6)                 # one dove on the roofline, left
    place(dove_call, 4, (30, 45), (0.3, 0.8), 0.8)                   # an answer from further off
    place(sparrow_bout, 9, (6, 14), (-0.2, 0.9))
    place(blackbird_phrase, 5, (35, 60), (-0.9, 0.9))
    place(gull_call, 2, (80, 140), (-0.4, 0.4))
    # the morning air, and the sea still under it all, far down
    air = shaped_noise(rng, n, lambda f: 1 / np.sqrt(f) * (1 / (1 + (f / 1500) ** 2)), 2) * 0.02
    ir = reverb_ir(np.random.default_rng(97), 2.0, 1.4, 300, 9000, channels=2, predelay=0.03)
    return convolve(buf * 1.4 + air, ir, 0.3, circular=True)


# ---------------------------------------------------------------- room tone, leaves, radio

def room_tone(rng, seconds=30):
    """The parlor at night: still air in a stone room, the sea's rumble through thick walls. Stereo loop."""
    n = seconds * SR
    y = shaped_noise(rng, n, lambda f: (1 / f) * (1 / (1 + (f / 900) ** 2)) * (1 + 1.5 / (1 + ((f - 110) / 50) ** 2)), 2)
    y *= (0.9 + 0.1 * smooth_random(rng, n, 5))[:, None]
    sea = circ_lp(shaped_noise(rng, n, lambda f: 1 / f)[:, 0], 150) * (0.7 + 0.3 * smooth_random(rng, n, 4))
    return y * 0.6 + np.stack([sea, sea], axis=1) * 0.8


def leaves_breeze(rng, seconds=30):
    """Wind in the lemon trees: leathery leaves, gusts. Mono loop."""
    n = seconds * SR
    gust = np.clip(0.45 + 0.55 * smooth_random(rng, n, 7), 0.05, 1.0) ** 2
    wash = circ_band(shaped_noise(rng, n, lambda f: 1 / np.sqrt(f))[:, 0], 500, 6000) * gust
    y = np.zeros(n)
    hits = np.nonzero(rng.random(n) < (gust * 1600) / SR)[0]
    for h in hits:
        f = rng.uniform(1500, 5500)
        g = rng.uniform(0.1, 1.0) ** 2 * 0.25
        add_wrapped(y, h, g * modal([f, f * 1.45], [1, 0.5], [0.0016, 0.001], int(0.008 * SR)))
    return wash * 0.6 + y


def radio_hum(rng, seconds=20):
    """A valve wireless left on between stations, volume down: 100 Hz ripple, a little 50, faint hiss. Mono loop."""
    n = seconds * SR
    t = t_axis(n)
    hum = 0.25 * np.sin(2 * math.pi * 50 * t) + 0.6 * np.sin(2 * math.pi * 100 * t + 0.3) \
        + 0.22 * np.sin(2 * math.pi * 150 * t + 1.1) + 0.12 * np.sin(2 * math.pi * 200 * t + 2.0) + 0.05 * np.sin(2 * math.pi * 300 * t)
    hiss = circ_band(shaped_noise(rng, n, lambda f: np.ones_like(f))[:, 0], 250, 4500) * 0.35
    hiss *= 0.85 + 0.15 * smooth_random(rng, n, 8)
    # the speaker cone's own box colour
    y = hum * 0.6 + hiss
    return circ_band(y, 70, 5000)


# ---------------------------------------------------------------- the police launch at dawn

def launch_arriving(rng):
    """A 1962 motor launch: a diesel thudding in from far out, throttling back, idling at the jetty. One-shot."""
    dur = 34.0
    n = int(dur * SR)
    t = t_axis(n)
    # rpm: cruising, then throttle back at 22 s, settle to idle
    rpm = np.where(t < 22, 1500, 1500 - 800 * np.clip((t - 22) / 4, 0, 1))
    rpm = rpm * (1 + 0.01 * np.sin(2 * math.pi * 0.3 * t))
    fire = rpm / 60 * 3                                        # six cylinders, four-stroke: three firings a turn
    ph = np.cumsum(fire) / SR
    pulses = np.zeros(n)
    k = np.nonzero(np.diff(np.floor(ph)) > 0)[0]
    pulses[k] = rng.uniform(0.75, 1.0, len(k)) * np.where(np.arange(len(k)) % 6 == 0, 1.15, 1.0)  # one cylinder uneven
    exhaust = fftconvolve(pulses, modal([65, 130, 210, 340], [1, 0.6, 0.35, 0.2], [0.03, 0.02, 0.012, 0.008], int(0.08 * SR)))[:n]
    burble = bp(rng.standard_normal(n), 120, 900) * (lp(np.abs(exhaust), 30) * 6)    # the wet exhaust at the waterline
    mech = bp(rng.standard_normal(n), 800, 3000) * 0.08 * (rpm / 1500)
    engine = exhaust * 1.0 + burble * 0.5 + mech
    # distance: from 1.2 km out to 40 m, then a little closer as it drifts in
    metres = np.where(t < 26, 1200 * (40 / 1200) ** (t / 26), 40 - 15 * np.clip((t - 26) / 8, 0, 1))
    gain = 1 / (metres / 40)
    # air takes the highs: crossfade a dark and a bright copy by distance
    dark = lp(engine, 300)
    w = np.clip(np.log(metres / 40) / np.log(30), 0, 1)
    y = (engine * (1 - w) + dark * w) * gain
    # the hull pushing water, louder as it slows into the cove
    bow = bp(rng.standard_normal(n), 200, 2500) * gain * 0.3 * (0.6 + 0.4 * np.clip((t - 18) / 6, 0, 1)) * (0.7 + 0.3 * np.sin(2 * math.pi * 0.4 * t))
    y = y + bow
    # in at the jetty: the engine is cut at 31 s (a short run-down), the water goes on lapping a moment
    stop = 31.0
    y = (y - bow) * np.clip(t / 3, 0, 1) * np.clip((stop - t) / 0.35, 0, 1) + bow * np.clip((dur - t) / 3, 0, 1)
    ir = reverb_ir(np.random.default_rng(98), 2.5, 1.8, 100, 4000, early=((0.06, 0.4), (0.14, 0.3)))
    return trim_tail(convolve(y, ir, 0.35), -60)


# ---------------------------------------------------------------- footsteps

def grains(rng, m, start_s, spread_s, count, flo, fhi, tau=(0.0006, 0.002), tone=0.0, gain=1.0):
    """Many tiny brittle contacts after a foot lands: grit, gravel, broken shell."""
    y = np.zeros(m)
    times = start_s + rng.gamma(1.6, spread_s / 1.6, count)
    for at in times:
        s = int(at * SR)
        if s >= m - 200:
            continue
        f = math.exp(rng.uniform(math.log(flo), math.log(fhi)))
        k = int(0.006 * SR)
        g = rng.uniform(0.05, 1.0) ** 2.2
        click = rng.standard_normal(k) * np.exp(-t_axis(k) / rng.uniform(*tau))
        click = bp(np.concatenate([click, np.zeros(64)]), f * 0.6, min(f * 1.6, SR / 2 - 1000))[:k]
        if tone:
            click += tone * modal([f, f * 2.3], [1, 0.3], [rng.uniform(0.002, 0.006), 0.0015], k, rng)
        y[s:s + k] += g * click
    return y * gain


def contact(rng, m, at, sharp, modes, gain):
    """One part of the shoe meeting the floor: a click that rings the floor's modes."""
    y = np.zeros(m)
    k = max(8, int(sharp * SR))
    imp = rng.standard_normal(k) * np.hanning(k)
    ring = modal([f for f, _, _ in modes], [a for _, a, _ in modes], [d for _, _, d in modes], int(0.12 * SR), rng, detune=0.03)
    hit = fftconvolve(imp, ring)
    hit = hit / (np.abs(hit).max() + 1e-12)
    add_at(y, at * SR, hit * gain)
    return y


def scuff(rng, m, at, dur, lo, hi, gain):
    y = np.zeros(m)
    k = int(dur * SR)
    e = np.sin(np.linspace(0, math.pi, k)) ** 2
    add_at(y, at * SR, bp(rng.standard_normal(k), lo, hi) * e * gain)
    return y


def step(surface, rng):
    m = int(0.9 * SR)
    heel_to_toe = rng.uniform(0.065, 0.11)
    weight = rng.uniform(0.85, 1.1)
    if surface == 'Tile':
        # leather heel on cement tile over a stone floor: a sharp tick with a short, hard ring
        modes = [(rng.uniform(1700, 2000), 1.0, 0.012), (rng.uniform(2900, 3300), 0.7, 0.008),
                 (rng.uniform(4300, 4800), 0.5, 0.006), (rng.uniform(900, 1100), 0.6, 0.02), (180, 0.5, 0.025)]
        y = contact(rng, m, 0.0, 0.0007, modes, 1.0 * weight)
        y += contact(rng, m, heel_to_toe, 0.0018, [(f * 0.9, a * 0.8, d * 0.7) for f, a, d in modes], 0.42 * weight)
        y += scuff(rng, m, heel_to_toe - 0.01, 0.03, 1500, 7000, 0.04)
        ir = reverb_ir(np.random.default_rng(81), 1.6, 1.0, 200, 7000, early=PARLOR_EARLY)
        y = convolve(y, ir, 0.16)
    elif surface == 'Rug':
        # through a wool rug and its felt: a soft low thud and the hush of pile, no ring at all
        y = contact(rng, m, 0.0, 0.006, [(110, 1.0, 0.03), (240, 0.6, 0.02), (520, 0.25, 0.01)], 1.0 * weight)
        y += contact(rng, m, heel_to_toe, 0.008, [(140, 0.8, 0.025), (300, 0.4, 0.015)], 0.5 * weight)
        y += scuff(rng, m, 0.005, 0.07, 300, 2500, 0.18 * weight)
        y += scuff(rng, m, heel_to_toe, 0.06, 400, 3000, 0.12 * weight)
        y = lp(y, 2500)
        ir = reverb_ir(np.random.default_rng(82), 1.2, 0.8, 200, 3000, early=PARLOR_EARLY)
        y = convolve(y, ir, 0.06)
    elif surface == 'Stone':
        # limestone flags outdoors, sea grit on them: a dull hard knock, a few grains under the sole
        modes = [(rng.uniform(600, 800), 1.0, 0.008), (rng.uniform(1300, 1600), 0.6, 0.005),
                 (rng.uniform(2400, 2900), 0.35, 0.004), (140, 0.6, 0.02)]
        y = contact(rng, m, 0.0, 0.0012, modes, 1.0 * weight)
        y += contact(rng, m, heel_to_toe, 0.0025, modes, 0.4 * weight)
        y += grains(rng, m, 0.003, 0.03, int(rng.integers(8, 18)), 1800, 6500, gain=0.14 * weight)
        y += grains(rng, m, heel_to_toe + 0.003, 0.03, int(rng.integers(6, 14)), 1800, 6500, gain=0.1 * weight)
        y += scuff(rng, m, heel_to_toe + 0.01, 0.05, 1200, 6000, 0.07 * weight)
        ir = reverb_ir(np.random.default_rng(83), 1.0, 0.5, 300, 6000, early=((0.018, 0.25), (0.041, 0.15)))
        y = convolve(y, ir, 0.07)
    elif surface == 'Shell':
        # crushed shell: no hard floor to hit. Hundreds of thin bright pieces crack and slide, and they ring a little
        y = contact(rng, m, 0.0, 0.01, [(90, 1.0, 0.03), (200, 0.5, 0.02)], 0.35 * weight)
        y += grains(rng, m, 0.0, 0.06, int(rng.integers(110, 170)), 1800, 7500, tau=(0.0006, 0.002), tone=0.8, gain=0.5 * weight)
        y += grains(rng, m, heel_to_toe, 0.07, int(rng.integers(80, 130)), 1800, 7500, tau=(0.0006, 0.002), tone=0.8, gain=0.4 * weight)
        y += grains(rng, m, 0.005, 0.1, int(rng.integers(50, 90)), 500, 1800, tau=(0.001, 0.003), gain=0.45 * weight)  # the deeper crunch
        y += scuff(rng, m, 0.02, 0.16, 1500, 6000, 0.04)
        y = lp(y, 9000)
        ir = reverb_ir(np.random.default_rng(84), 1.0, 0.4, 300, 8000, early=((0.02, 0.2),))
        y = convolve(y, ir, 0.05)
    else:
        raise ValueError(surface)
    return trim_tail(hp(y, 45), -60, keep=0.03)


STEP_SURFACES = ('Tile', 'Rug', 'Stone', 'Shell')
STEPS_PER_SURFACE = 8


# ---------------------------------------------------------------- levels and writing

# Integrated loudness each file is normalised to (LUFS), and the true-ish peak it may not pass (dBFS).
# Beds sit lower than one-shots so the manifest's levels stay close to what they were planned for.
# A footstep is too short for integrated loudness, so steps are matched on their loudest 50 ms instead (dBFS RMS):
# that keeps a sharp tile tick and a long shell crunch at the same felt level before the manifest's levels apply.
LEVELS = {'bed': (-24.0, -6.0), 'spot': (-20.0, -3.0), 'step': (-17.0, -1.0)}


def loudness(y):
    import pyloudnorm as pyln
    meter = pyln.Meter(SR)
    data = y if y.ndim == 2 else y[:, None]
    if len(data) < SR // 2:                                   # the meter needs at least one 400 ms block
        data = np.concatenate([data, np.zeros((SR // 2 - len(data) + 1, data.shape[1]))])
    return meter.integrated_loudness(data)


def normalise(y, kind):
    target, ceiling = LEVELS[kind]
    if kind == 'step':
        w = int(0.05 * SR)
        e = np.convolve(y ** 2, np.ones(w) / w, mode='valid') if y.ndim == 1 else np.convolve((y ** 2).mean(1), np.ones(w) / w, mode='valid')
        level = 10 * np.log10(e.max() + 1e-20)
    else:
        level = loudness(y)
    g = 10 ** ((target - level) / 20)
    y = y * g
    pk = np.abs(y).max()
    lim = 10 ** (ceiling / 20)
    if pk > lim:
        y *= lim / pk
    return y


# name: (function, seed, kind, loop)
SOUNDS = {
    'SFX_Clock_Tick': (clock_tick, 1, 'spot', True),
    'SFX_Clock_Chime_Quarter': (clock_chime, 2, 'spot', False),
    'SFX_Clock_Strike': (clock_strike, 3, 'spot', False),
    'AMB_Crickets_Bed': (crickets_bed, 4, 'bed', True),
    'AMB_Cricket_Solo': (cricket_solo, 5, 'spot', True),
    'AMB_Cicada_Lamp': (cicada_rasp, 6, 'spot', False),
    'AMB_Sea_Rocks': (sea_rocks, 7, 'bed', True),
    'AMB_Dawn_Birds': (dawn_birds, 8, 'bed', True),
    'AMB_Parlor_RoomTone': (room_tone, 9, 'bed', True),
    'AMB_Leaves_Breeze': (leaves_breeze, 10, 'bed', True),
    'SFX_Radio_Hum': (radio_hum, 11, 'bed', True),
    'SFX_Launch_Arriving': (launch_arriving, 12, 'spot', False),
}
for _i, _s in enumerate(STEP_SURFACES):
    for _k in range(1, STEPS_PER_SURFACE + 1):
        SOUNDS['FS_%s_%02d' % (_s, _k)] = ((lambda rng, s=_s: step(s, rng)), 100 + 10 * _i + _k, 'step', False)


def render(name):
    fn, seed, kind, loop = SOUNDS[name]
    y = fn(np.random.default_rng(seed))
    y = np.asarray(y, dtype=np.float64)
    if loop:
        y = y - np.mean(y, axis=0)                            # a loop's mean is removable without a seam
    else:
        y = fade_edges(hp(y, 20), a=0.0, r=0.01)              # a one-shot loses DC by filter, then ends on silence
    return normalise(y, kind), loop


def main(argv):
    out = OUT
    only = None
    args = list(argv)
    if '--only' in args:
        i = args.index('--only'); only = set(args[i + 1].split(',')); del args[i:i + 2]
    if args:
        out = args[0]
    os.makedirs(out, exist_ok=True)
    for name in SOUNDS:
        if only and name not in only:
            continue
        y, loop = render(name)
        path = os.path.join(out, name + '.flac')
        sf.write(path, y, SR, subtype='PCM_16')
        print('%-26s %5.1f s %s %s' % (name, len(y) / SR, 'stereo' if y.ndim == 2 else 'mono  ', 'loop' if loop else ''))


if __name__ == '__main__':
    main(sys.argv[1:])
