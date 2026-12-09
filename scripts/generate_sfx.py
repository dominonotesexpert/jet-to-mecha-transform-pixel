#!/usr/bin/env python3
"""Synthesize crisp sci-fi mechanical transformation, jet afterburner, and plasma laser SFX track.

Generates a stereo 48kHz WAV synced to our exact 22.00s showcase timeline (can also export individual clips).
Pure NumPy + SciPy-free digital synthesis (FM metallic servos, filtered jet roar, sub-bass plasma blast).
"""

import math
import os
import wave
import numpy as np

SR = 48000
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_WAV = os.path.join(ROOT, "assets", "showcase_sfx.wav")


def add_buf(dst, start_s, sig, gain=1.0, pan=0.0):
    i0 = int(start_s * SR)
    if i0 >= len(dst):
        return
    n = min(len(sig), len(dst) - i0)
    if n <= 0:
        return
    l_g = gain * math.sqrt(0.5 * (1.0 - pan))
    r_g = gain * math.sqrt(0.5 * (1.0 + pan))
    dst[i0:i0 + n, 0] += sig[:n] * l_g
    dst[i0:i0 + n, 1] += sig[:n] * r_g


def lp_filter(x, cutoff_hz):
    rc = 1.0 / (2.0 * math.pi * cutoff_hz)
    dt = 1.0 / SR
    alpha = dt / (rc + dt)
    out = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc += alpha * (x[i] - acc)
        out[i] = acc
    return out


def mech_clank(dur=0.18, f0=340.0, f1=190.0):
    """Transformers-style metallic FM ratchet + lock-in impact click."""
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    env = np.exp(-t * 24.0)
    # Inharmonic metallic FM partials
    mod = np.sin(2 * np.pi * (f0 * 2.41) * t) * (180.0 * np.exp(-t * 18.0))
    freq = np.linspace(f0, f1, len(t))
    phase = 2 * np.pi * np.cumsum(freq) / SR
    tone = np.sin(phase + mod) * 0.55 + np.sin(phase * 1.73) * 0.30
    rng = np.random.default_rng(int(f0 * 10))
    click = rng.standard_normal(len(t)) * np.exp(-t * 95.0) * 0.65
    return (tone * env + click) * 0.85


def servo_whine(dur=0.32, f0=220.0, f1=640.0):
    """Hydraulic electric actuator sweep."""
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    env = np.sin(np.pi * t / dur) ** 0.7
    freq = np.linspace(f0, f1, len(t))
    phase = 2 * np.pi * np.cumsum(freq) / SR
    sig = (np.sin(phase) * 0.5 + np.sin(phase * 2.02) * 0.25 + np.sin(phase * 3.0) * 0.12)
    # Subtle gear tooth rattle AM
    rattle = 0.75 + 0.25 * np.sin(2 * np.pi * 48.0 * t)
    return sig * env * rattle * 0.55


def transformers_combo(dst, t0, slow_factor=1.0, gain=0.95):
    """Iconic 6-beat staggered mechanical transformation cascade (Tch-chk-krrk-CLANK-SHING!)."""
    s = slow_factor
    add_buf(dst, t0 + 0.00 * s, servo_whine(0.32 * s, 260, 520), gain * 0.55, -0.2)
    add_buf(dst, t0 + 0.08 * s, mech_clank(0.14 * s, 460, 290), gain * 0.72, -0.3)
    add_buf(dst, t0 + 0.24 * s, servo_whine(0.36 * s, 540, 290), gain * 0.65, 0.2)
    add_buf(dst, t0 + 0.36 * s, mech_clank(0.16 * s, 320, 180), gain * 0.85, 0.25)
    add_buf(dst, t0 + 0.56 * s, servo_whine(0.34 * s, 310, 740), gain * 0.60, -0.15)
    add_buf(dst, t0 + 0.74 * s, mech_clank(0.18 * s, 520, 240), gain * 0.90, 0.0)
    add_buf(dst, t0 + 0.96 * s, mech_clank(0.22 * s, 210, 95), gain * 1.00, 0.0)
    # Visor ignite chime
    t = np.linspace(0, 0.28 * s, int(SR * 0.28 * s), endpoint=False)
    chime = (np.sin(2 * np.pi * 1320 * t) + 0.45 * np.sin(2 * np.pi * 1980 * t)) * np.exp(-t * 14.0)
    add_buf(dst, t0 + 1.12 * s, chime, gain * 0.42, 0.0)


def heavy_landing_thud(dst, t0, gain=0.95):
    dur = 0.45
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    freq = 92.0 * np.exp(-t * 9.0) + 32.0
    sub = np.sin(2 * np.pi * np.cumsum(freq) / SR) * np.exp(-t * 8.5)
    rng = np.random.default_rng(77)
    grit = lp_filter(rng.standard_normal(len(t)), 650.0) * np.exp(-t * 16.0) * 0.5
    add_buf(dst, t0, sub * 0.9 + grit, gain, 0.0)


def plasma_laser_sequence(dst, t_charge, charge_dur=0.45, fire_dur=0.90, gain=0.95):
    """3-phase laser audio: converging whine -> sub-bass plasma blast -> steam vent."""
    # Phase 1: Charge-up rising resonance + electric crackle
    tc = np.linspace(0, charge_dur, int(SR * charge_dur), endpoint=False)
    f_c = 190.0 * (8.5 ** (tc / charge_dur))
    ph_c = 2 * np.pi * np.cumsum(f_c) / SR
    charge = (np.sin(ph_c) * 0.55 + np.sin(ph_c * 2.0) * 0.25) * (tc / charge_dur) ** 1.3
    crackle = np.sin(2 * np.pi * 55.0 * tc) * np.sin(2 * np.pi * 1900.0 * tc) * 0.16 * (tc / charge_dur)
    add_buf(dst, t_charge, charge + crackle, gain * 0.68, -0.15)

    # Phase 2: Main discharge sub punch + roaring harmonic plasma beam
    t_fire = t_charge + charge_dur
    tf = np.linspace(0, fire_dur, int(SR * fire_dur), endpoint=False)
    env_f = np.minimum(1.0, tf / 0.025) * np.minimum(1.0, (fire_dur - tf) / 0.14)
    sub_f = 135.0 * np.exp(-tf * 14.0) + 46.0
    punch = np.sin(2 * np.pi * np.cumsum(sub_f) / SR) * np.exp(-tf * 5.5) * 0.95
    beam_core = (
        np.sin(2 * np.pi * 165.0 * tf + 1.8 * np.sin(2 * np.pi * 38.0 * tf)) * 0.45
        + np.sin(2 * np.pi * 330.0 * tf) * 0.25
        + np.sin(2 * np.pi * 660.0 * tf) * 0.14
    ) * env_f
    rng = np.random.default_rng(123)
    roar = lp_filter(rng.standard_normal(len(tf)), 2400.0) * env_f * 0.55
    add_buf(dst, t_fire, punch + beam_core + roar, gain * 0.95, 0.0)

    # Impact explosion burst slightly after beam hits target
    heavy_landing_thud(dst, t_fire + 0.08, gain * 0.72)

    # Phase 3: Cool-down steam hiss
    t_cool = t_fire + fire_dur - 0.05
    th = np.linspace(0, 0.35, int(SR * 0.35), endpoint=False)
    hiss = rng.standard_normal(len(th)) * np.exp(-th * 9.0) * 0.22
    add_buf(dst, t_cool, hiss, gain * 0.65, 0.15)


def jet_bed(total_dur):
    """Subtle continuous jet turbine + thruster wind bed modulated by flight state."""
    t = np.linspace(0, total_dur, int(SR * total_dur), endpoint=False)
    rng = np.random.default_rng(999)
    noise = lp_filter(rng.standard_normal(len(t)), 900.0)
    turbine = np.sin(2 * np.pi * 620.0 * t) * 0.08 + np.sin(2 * np.pi * 930.0 * t) * 0.04
    # Stronger during Jet Flight (0..5.2s) and Reverse Transform Exit (19.0..22.0s)
    env = np.full_like(t, 0.10)
    env += 0.38 * np.exp(-((t - 2.6) / 2.8) ** 4)
    env += 0.42 * np.exp(-((t - 20.6) / 1.8) ** 4)
    # Thruster hover dash boost around 11.8s
    env += 0.30 * np.exp(-((t - 11.9) / 0.8) ** 2)
    return (noise * 0.42 + turbine) * env


def build_showcase_audio(total_dur=22.0, out_path=OUT_WAV):
    n = int(SR * total_dur)
    dst = np.zeros((n, 2), dtype=np.float64)

    bed = jet_bed(total_dur)
    dst[:, 0] += bed * 0.65
    dst[:, 1] += bed * 0.65

    # Act 2A: Real-time Jet -> Gerwalk -> Mecha Transform (5.2s -> 7.0s) + Heavy Landing (7.05s)
    transformers_combo(dst, 5.20, slow_factor=1.0, gain=0.95)
    heavy_landing_thud(dst, 7.05, gain=1.0)

    # Act 2B: 0.35x Slow-Mo Mechanical Joint Close-Up Replay (7.8s -> 10.6s)
    transformers_combo(dst, 8.00, slow_factor=1.65, gain=0.65)
    heavy_landing_thud(dst, 10.35, gain=0.70)

    # Act 3: Hover-Dash + Aim Lock + Twin Plasma Laser Cannon Volleys!
    add_buf(dst, 11.45, servo_whine(0.40, 280, 760), 0.55, 0.3)
    add_buf(dst, 12.15, mech_clank(0.18, 420, 220), 0.70, -0.25)
    # Volley 1: 12.45s charge -> 12.90s main beam!
    plasma_laser_sequence(dst, 12.45, charge_dur=0.45, fire_dur=0.95, gain=1.0)
    # Volley 2: Quick follow-up burst at 14.55s!
    plasma_laser_sequence(dst, 14.55, charge_dur=0.35, fire_dur=0.80, gain=0.95)

    # Act 4: Reverse Transform back to Fighter Jet (18.8s -> 20.4s) + Afterburner Flyout
    transformers_combo(dst, 18.80, slow_factor=0.92, gain=0.85)

    # Soft limiter & normalize
    peak = np.max(np.abs(dst))
    if peak > 0.01:
        dst = np.tanh(dst / peak * 1.15) * 0.88

    pcm = (np.clip(dst, -1.0, 1.0) * 32767.0).astype(np.int16)
    with wave.open(out_path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    print(f"Synthesized {total_dur:.2f}s stereo SFX -> {out_path} ({os.path.getsize(out_path)} bytes)")


if __name__ == "__main__":
    build_showcase_audio()
