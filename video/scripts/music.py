"""The film's music bed, synthesised from code: 120 BPM, A minor, sections cut to the film's beats.

  0-3      hook: pad and light hats
  3-25.5   the board: kick, hats, bass, pad; an arpeggio joins at film taste (15.5)
  25.5-31  world opinion: the beat drops out to a low pad, a noise riser from 29.4 into the payoff
  31-37    the averages: everything, with a clap on 2 and 4
  37-47    claim and network: kick, bass, pad; the arpeggio returns with the green field (42.5)
  47-52.5  end card: one last hit, the pad resolves and fades

Run: python3 scripts/music.py  (writes assets/bgm/bed.wav)
"""
import wave
from pathlib import Path

import numpy as np

SR, BPM, LENGTH = 44100, 120, 52.5
BEAT = 60 / BPM
N = int(SR * LENGTH)
rng = np.random.default_rng(7)

A_MINOR = [("A", [57, 60, 64]), ("F", [53, 57, 60]), ("C", [48, 52, 55]), ("G", [55, 59, 62])]  # one chord a bar


def hz(midi: float) -> float:
    return 440 * 2 ** ((midi - 69) / 12)


def env(n: int, attack: float, decay: float) -> np.ndarray:
    t = np.arange(n) / SR
    return np.minimum(1, t / max(attack, 1e-4)) * np.exp(-t / decay)


def tone(f: float, dur: float, harmonics: int, attack: float, decay: float, detune: float = 0.0) -> np.ndarray:
    """A soft saw: the first few harmonics at 1/n, optionally two voices detuned for width."""
    n = int(SR * dur)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for d in ([-detune, detune] if detune else [0.0]):
        for h in range(1, harmonics + 1):
            out += np.sin(2 * np.pi * f * (1 + d) * h * t) / h
    return out * env(n, attack, decay) / (2 if detune else 1)


def kick() -> np.ndarray:
    n = int(SR * 0.35)
    t = np.arange(n) / SR
    f = 45 + 95 * np.exp(-t / 0.035)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.12) + 0.15 * np.sin(2 * np.pi * 2 * np.cumsum(f) / SR) * np.exp(-t / 0.05)


def hat(decay: float = 0.03) -> np.ndarray:
    n = int(SR * 0.12)
    noise = np.diff(rng.standard_normal(n + 1))  # differencing tilts noise toward the top end
    return noise * np.exp(-np.arange(n) / SR / decay) * 0.25


def clap() -> np.ndarray:
    n = int(SR * 0.25)
    noise = rng.standard_normal(n)
    body = np.convolve(noise, np.ones(8) / 8, mode="same") - np.convolve(noise, np.ones(40) / 40, mode="same")
    bursts = sum(np.roll(env(n, 0.001, 0.008), int(SR * k * 0.011)) for k in range(3))
    return body * (bursts + env(n, 0.001, 0.06)) * 0.6


def place(track: np.ndarray, sound: np.ndarray, at: float, gain: float = 1.0) -> None:
    i = int(at * SR)
    j = min(N, i + len(sound))
    if i < N:
        track[i:j] += sound[: j - i] * gain


def section(t: float) -> str:
    for end, name in ((3, "hook"), (25.5, "board"), (31, "loss"), (37, "payoff"), (47, "claim"), (LENGTH + 1, "end")):
        if t < end:
            return name
    return "end"


def build() -> np.ndarray:
    drums, bass, pad, arp, fx = (np.zeros(N) for _ in range(5))
    duck = np.ones(N)
    beats = int(LENGTH / BEAT)
    for b in range(beats):
        t = b * BEAT
        s = section(t)
        chord = A_MINOR[int(t // (4 * BEAT)) % 4][1]
        if s in ("board", "payoff", "claim") or (s == "end" and b == int(47 / BEAT)):
            place(drums, kick(), t, 0.9)
            d = 1 - 0.55 * env(int(SR * 0.3), 0.002, 0.09)  # sidechain: bass and pad dip under each kick
            i = int(t * SR)
            duck[i:i + len(d)] = np.minimum(duck[i:i + len(d)], d[: max(0, min(len(d), N - i))])
        if s == "payoff" and b % 2 == 1:
            place(drums, clap(), t, 0.5)
        for k in range(2):  # eighth-note hats, the off-beat louder
            if s in ("hook", "board", "payoff", "claim"):
                place(drums, hat(0.025 if k == 0 else 0.04), t + k * BEAT / 2, 0.35 if k == 0 else 0.6)
        if s in ("board", "payoff", "claim"):
            root = chord[0] - 24
            for k in range(2):  # the bass on eighths, octave jump on the off-beat
                place(bass, tone(hz(root + (12 if k else 0)), BEAT / 2, 6, 0.005, 0.12), t + k * BEAT / 2, 0.42)
        arp_on = (s == "board" and t >= 15.5) or s == "payoff" or (s == "claim" and t >= 42.5)
        if arp_on:
            for k in range(4):  # sixteenths over the chord, an octave up
                note = (chord + [chord[0] + 12])[k] + 12
                place(arp, tone(hz(note), 0.2, 3, 0.002, 0.07), t + k * BEAT / 4, 0.16)
    for bar in range(int(LENGTH / (4 * BEAT)) + 1):  # one pad chord a bar, ringing into the next
        t = bar * 4 * BEAT
        s = section(t)
        level = {"hook": 0.16, "board": 0.13, "loss": 0.2, "payoff": 0.14, "claim": 0.13, "end": 0.2}[s]
        chord = A_MINOR[bar % 4][1] if s != "end" else [57, 60, 64]
        for m in chord:
            place(pad, tone(hz(m - (12 if s == "loss" else 0)), 4 * BEAT + 0.6, 4, 0.35, 3.5, detune=0.004), t, level)
    # The end card resolves on A minor with the root doubled low, from the last kick.
    place(pad, tone(hz(45), 5.5, 5, 0.05, 2.5), 47.0, 0.3)
    # Riser: noise swelling and brightening from 29.4 s into the payoff at 31 s, cut dead on the beat.
    n = int(SR * 1.6)
    ramp = np.linspace(0, 1, n) ** 2.2
    noise = np.diff(rng.standard_normal(n + 1)) * 0.5 + rng.standard_normal(n) * 0.2
    place(fx, noise * ramp * 0.35, 29.4)
    mix = drums + (bass + pad) * duck + arp + fx
    fade = np.ones(N)
    k = int(SR * 3)
    fade[-k:] = np.linspace(1, 0, k) ** 1.5
    fade[: int(SR * 0.02)] = np.linspace(0, 1, int(SR * 0.02))
    mix *= fade
    return mix / np.abs(mix).max() * 0.85


def write(x: np.ndarray, path: Path) -> None:
    # A touch of stereo: the arpeggio-heavy top end is the same in both, a 7 ms delay on the right widens the pad.
    left, right = x, np.concatenate([np.zeros(int(SR * 0.007)), x[: -int(SR * 0.007)]]) * 0.9 + x * 0.1
    pcm = (np.stack([left, right], 1) * 32767).astype(np.int16)
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


if __name__ == "__main__":
    out = Path(__file__).resolve().parent.parent / "assets" / "bgm" / "bed.wav"
    write(build(), out)
    print("wrote", out)
