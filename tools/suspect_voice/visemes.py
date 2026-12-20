"""Lip sync: timed speech sounds in, mouth curves out.

The on-device voice reports when it makes each sound, so the mouth is drawn from
the same numbers the audio was made from and cannot drift. Each sound maps to
one of thirteen mouth shapes; the shapes are blended into ten curves named after
the ARKit face curves every MetaHuman already understands.

A track is sent to the game as plain text: one letter per curve per frame,
'A' (0.0) to 'Y' (1.0), thirty frames a second. A Blueprint reads frame
`floor(seconds * fps)` with two string nodes and needs no JSON arrays.

Standard library only.
"""
from __future__ import annotations

from dataclasses import dataclass, field

FPS = 30
LEVELS = 24                     # 'A'..'Y'
LEAD = 0.045                    # the mouth moves this many seconds before the sound, as real mouths do
TAIL = 0.20                     # seconds for the mouth to settle after the last sound

MOUTH = ["jawOpen", "mouthClose", "mouthFunnel", "mouthPucker", "mouthStretch",
         "mouthRollLower", "mouthUpperUp", "mouthLowerDown", "mouthPress", "tongueOut"]

SHAPES = {
    "sil": {},
    "PP": {"mouthClose": 0.35, "mouthPress": 0.60},                                    # p b m: lips shut
    "FF": {"jawOpen": 0.08, "mouthRollLower": 0.65, "mouthUpperUp": 0.25},             # f v: lip under teeth
    "TH": {"jawOpen": 0.18, "tongueOut": 0.35, "mouthStretch": 0.10},
    "DD": {"jawOpen": 0.16, "mouthStretch": 0.12, "mouthUpperUp": 0.08},               # t d n l
    "SS": {"jawOpen": 0.07, "mouthStretch": 0.38, "mouthUpperUp": 0.12},               # s z
    "KK": {"jawOpen": 0.20, "mouthStretch": 0.06},                                     # k g h
    "CH": {"jawOpen": 0.14, "mouthFunnel": 0.55, "mouthPucker": 0.20},                 # sh ch j
    "RR": {"jawOpen": 0.15, "mouthFunnel": 0.25, "mouthPucker": 0.35},
    "WW": {"jawOpen": 0.12, "mouthFunnel": 0.30, "mouthPucker": 0.75},                 # w, oo
    "OH": {"jawOpen": 0.34, "mouthFunnel": 0.60, "mouthPucker": 0.25},
    "AA": {"jawOpen": 0.50, "mouthLowerDown": 0.28, "mouthUpperUp": 0.10},
    "EH": {"jawOpen": 0.30, "mouthStretch": 0.25, "mouthLowerDown": 0.15},
    "IH": {"jawOpen": 0.16, "mouthStretch": 0.55, "mouthUpperUp": 0.10},
}
CLOSED = ("PP", "FF")           # shapes that must be seen even when they are one frame long
VOWELS = ("AA", "EH", "IH", "OH", "WW")
SCALED = ("jawOpen", "mouthLowerDown", "mouthStretch", "mouthFunnel", "mouthUpperUp")

# The voice model's sound alphabet. A capital letter is a glide between two vowels.
IPA = {}
for _shape, _sounds in {"AA": "aɑæʌɐ", "EH": "eɛəɜɚᵊᵻøœ", "IH": "iɪjɨy", "OH": "oɔɒ", "WW": "uʊwɯɥ",
                        "PP": "pbmβɸ", "FF": "fvʋ", "TH": "θð", "DD": "tdnlɾrɲʎɳɖʈɽ", "SS": "szʦʣ",
                        "KK": "kɡgŋhxɣχʔçʝɟcqʁɴɰ", "CH": "ʃʒʧʤʨʥɕʂꭧ", "RR": "ɹɻ"}.items():
    for _s in _sounds:
        IPA[_s] = _shape
GLIDES = {"A": ("EH", "IH"), "I": ("AA", "IH"), "O": ("OH", "WW"), "Q": ("EH", "WW"),
          "W": ("AA", "WW"), "Y": ("OH", "IH")}
ROUGH = {"A": "AA", "E": "EH", "I": "IH", "O": "OH", "U": "WW", "P": "PP", "F": "FF", "W": "WW", "R": "RR",
         "D": "DD", "S": "SS", "K": "KK", "C": "CH", "T": "TH", "_": "sil"}
STRESS = {"ˈ": 1.18, "ˌ": 1.0}
UNSTRESSED = 0.82
PAUSE_MIN = 0.09                # a gap shorter than this does not close the mouth


@dataclass
class Key:
    start: float
    end: float
    shape: str
    weight: float = 1.0


@dataclass
class Track:
    channels: list
    frames: list = field(default_factory=list)      # each a list of floats, 0..1
    fps: int = FPS

    @property
    def seconds(self) -> float:
        return len(self.frames) / self.fps

    def encode(self) -> str:
        return "".join(chr(65 + max(0, min(LEVELS, round(v * LEVELS)))) for f in self.frames for v in f)

    def at(self, seconds: float) -> dict:
        """What a Blueprint reads at this moment: curve name to value."""
        if not self.frames:
            return dict.fromkeys(self.channels, 0.0)
        f = self.frames[max(0, min(len(self.frames) - 1, int(seconds * self.fps)))]
        return dict(zip(self.channels, f))


def decode(text: str, channels: list, fps: int = FPS) -> Track:
    n = len(channels)
    values = [(ord(c) - 65) / LEVELS for c in text]
    return Track(channels, [values[i:i + n] for i in range(0, len(values) - n + 1, n)], fps)


def keys_from_ipa(phones) -> list[Key]:
    """phones: (sound, start, end) in seconds, in the voice model's alphabet. The model
    gives a stress mark and a length mark their own slice of time: a stress mark's slice
    belongs to the vowel after it, a length mark's to the sound before it."""
    keys, stress, since = [], None, None
    for sound, start, end in phones:
        if sound in STRESS:
            stress, since = STRESS[sound], start
            continue
        if sound == "ː":
            if keys:
                keys[-1].end = end
            continue
        if end <= start:
            continue
        shape = IPA.get(sound)
        vowel = sound in GLIDES or (shape in VOWELS and sound not in "jw")
        if vowel and since is not None:
            start = since
        if vowel:
            weight, stress, since = stress or UNSTRESSED, None, None
        if sound in GLIDES:
            a, b = GLIDES[sound]
            mid = start + (end - start) * 0.55
            keys += [Key(start, mid, a, weight), Key(mid, end, b, weight * 0.9)]
        elif vowel:
            keys.append(Key(start, end, shape, weight))
        elif shape:
            keys.append(Key(start, end, shape))
        elif end - start >= PAUSE_MIN:              # a space or a comma long enough to see
            keys.append(Key(start, end, "sil"))
            stress = since = None
    return keys


def keys_from_rough(phones, seconds: float, lead_in: float = 0.0, lead_out: float = 0.0) -> list[Key]:
    """For a voice that reports no timings: spread the typical lengths of the
    line's sounds over the part of the clip that is not silence."""
    total = sum(d for _, d in phones) or 1.0
    span = max(0.05, seconds - lead_in - lead_out)
    keys, at = [], lead_in
    for sound, d in phones:
        length = d * span / total
        stressed = sound.startswith("'")
        shape = ROUGH.get(sound.lstrip("'"), "sil")
        if shape != "sil" or length >= PAUSE_MIN:
            weight = (STRESS["ˈ"] if stressed else UNSTRESSED) if shape in VOWELS else 1.0
            keys.append(Key(at, at + length, shape, weight))
        at += length
    return keys


def track(keys: list[Key], seconds: float, mouth: float = 1.0, fps: int = FPS) -> Track:
    """Blend the keys into curves. `mouth` is how wide this suspect opens in this
    register (casting.py): a whisper is small, a shout is large."""
    n = int((seconds + TAIL) * fps) + 1
    blend = 0.04                                    # each shape leans this far into its neighbours
    raw = []
    for i in range(n):
        t = i / fps + LEAD
        total, acc = 0.0, dict.fromkeys(MOUTH, 0.0)
        for k in keys:
            if k.end + blend < t or k.start - blend > t:
                continue
            inside = min(t - (k.start - blend), (k.end + blend) - t, 2 * blend) / (2 * blend)
            w = max(0.0, min(1.0, inside))
            if w <= 0:
                continue
            total += w
            for ch, v in SHAPES[k.shape].items():
                scale = (k.weight * mouth) if ch in SCALED else 1.0
                acc[ch] += w * v * scale
        raw.append([min(1.0, acc[ch] / total) if total else 0.0 for ch in MOUTH])
    # A mouth has mass: ease each curve toward its target, opening a little slower than closing.
    frames, prev = [], [0.0] * len(MOUTH)
    up, down = min(1.0, (1 / fps) / 0.030), min(1.0, (1 / fps) / 0.022)
    for target in raw:
        prev = [p + (t - p) * (up if t > p else down) for p, t in zip(prev, target)]
        frames.append(list(prev))
    # Lips that must shut are shown shut for at least one frame, however short the sound.
    jaw = MOUTH.index("jawOpen")
    for k in keys:
        if k.shape not in CLOSED:
            continue
        first, last = int(max(0.0, k.start - LEAD) * fps + 0.999), int(max(0.0, k.end - LEAD) * fps)
        for i in range(first, max(first, last) + 1):
            if i < len(frames):
                frames[i] = [SHAPES[k.shape].get(ch, 0.0) for ch in MOUTH]
                frames[i][jaw] = SHAPES[k.shape].get("jawOpen", 0.03)
    frames[-1] = [0.0] * len(MOUTH)
    return Track(list(MOUTH), frames, fps)


def silence_edges(pcm: bytes, rate: int, floor: float = 0.02) -> tuple[float, float]:
    """Seconds of quiet at the start and end of 16-bit mono audio."""
    import array
    a = array.array("h")
    a.frombytes(pcm[:len(pcm) // 2 * 2])
    if not a:
        return 0.0, 0.0
    step = max(1, rate // 200)
    loud = [max(abs(x) for x in a[i:i + step]) / 32768 for i in range(0, len(a), step)]
    peak = max(loud) or 1.0
    on = [i for i, v in enumerate(loud) if v >= floor * max(1.0, peak / 0.5) or v >= peak * 0.08]
    if not on:
        return 0.0, 0.0
    return on[0] * step / rate, (len(loud) - 1 - on[-1]) * step / rate
