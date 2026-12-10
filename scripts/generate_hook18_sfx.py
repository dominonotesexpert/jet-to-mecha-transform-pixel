#!/usr/bin/env python3
"""Generate crisp synced 18.00s stereo WAV SFX for valkyrie-transform-pixel-hook-18s.mp4.
Zero overwrite of existing assets/showcase_sfx.wav — writes assets/showcase_hook_18s_sfx.wav.
"""

import math
import os
import random
import struct
import wave

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_WAV = os.path.join(ROOT, "assets", "showcase_hook_18s_sfx.wav")
SR = 48000
DUR = 18.00
N = int(SR * DUR)

buf_l = [0.0] * N
buf_r = [0.0] * N
rng = random.Random(20261210)


def add_tone(t0, dur, f0, f1, amp, wave_type="sine", pan=0.0, attack=0.01, release=0.08):
    i0 = max(0, int(t0 * SR))
    i1 = min(N, int((t0 + dur) * SR))
    if i1 <= i0:
        return
    gl = math.sqrt(0.5 * (1.0 - pan))
    gr = math.sqrt(0.5 * (1.0 + pan))
    phase = 0.0
    total = i1 - i0
    for k in range(total):
        u = k / max(1, total - 1)
        t_loc = k / SR
        freq = f0 * ((f1 / max(1.0, f0)) ** u) if f0 > 0 and f1 > 0 else f0
        phase += 2.0 * math.pi * freq / SR
        if wave_type == "sine":
            s = math.sin(phase)
        elif wave_type == "saw":
            p = (phase / (2.0 * math.pi)) % 1.0
            s = 2.0 * p - 1.0
        elif wave_type == "tri":
            p = (phase / (2.0 * math.pi)) % 1.0
            s = 4.0 * abs(p - 0.5) - 1.0
        else:
            s = 1.0 if math.sin(phase) >= 0 else -1.0
        env = 1.0
        if t_loc < attack:
            env = t_loc / max(1e-4, attack)
        elif (dur - t_loc) < release:
            env = max(0.0, (dur - t_loc) / max(1e-4, release))
        v = s * amp * env
        idx = i0 + k
        buf_l[idx] += v * gl
        buf_r[idx] += v * gr


def add_noise(t0, dur, amp, lp_alpha=0.18, pan=0.0, attack=0.02, release=0.12):
    i0 = max(0, int(t0 * SR))
    i1 = min(N, int((t0 + dur) * SR))
    if i1 <= i0:
        return
    gl = math.sqrt(0.5 * (1.0 - pan))
    gr = math.sqrt(0.5 * (1.0 + pan))
    y = 0.0
    for k in range(i1 - i0):
        t_loc = k / SR
        x = rng.uniform(-1.0, 1.0)
        y = y + lp_alpha * (x - y)
        env = 1.0
        if t_loc < attack:
            env = t_loc / max(1e-4, attack)
        elif (dur - t_loc) < release:
            env = max(0.0, (dur - t_loc) / max(1e-4, release))
        v = y * amp * env
        idx = i0 + k
        buf_l[idx] += v * gl
        buf_r[idx] += v * gr


def add_transform_seq(t_start, span, intensity=1.0):
    # Classic 5-step Transformers / Macross interlocking hydraulic-metal clanks!
    steps = [
        (0.00, 440, 230, "saw", -0.25),
        (0.16, 260, 520, "tri", 0.25),
        (0.34, 580, 290, "saw", -0.15),
        (0.54, 210, 480, "tri", 0.20),
        (0.74, 500, 190, "saw", -0.10),
        (0.90, 320, 680, "tri", 0.0),
    ]
    for u, f0, f1, wt, pan in steps:
        ts = t_start + u * span
        d = max(0.09, span * 0.14)
        add_tone(ts, d, f0, f1, 0.16 * intensity, wt, pan, 0.008, d * 0.45)
        add_noise(ts, d * 0.65, 0.11 * intensity, 0.28, pan, 0.005, d * 0.4)


def add_laser_blast(t_ch, ch_dur, t_fire, fire_dur, intensity=1.0):
    # Charge-up vortex whine + crisp crackle
    add_tone(t_ch, ch_dur, 210, 1520, 0.17 * intensity, "sine", 0.20, 0.02, 0.04)
    add_tone(t_ch, ch_dur, 420, 2400, 0.08 * intensity, "tri", -0.10, 0.05, 0.04)
    add_noise(t_ch, ch_dur, 0.09 * intensity, 0.42, 0.15, 0.05, 0.04)
    # Mega-Plasma Beam roar
    add_tone(t_fire, fire_dur, 185, 58, 0.24 * intensity, "saw", 0.0, 0.012, 0.25)
    add_tone(t_fire, fire_dur, 880, 260, 0.11 * intensity, "tri", 0.12, 0.01, 0.22)
    add_noise(t_fire, fire_dur * 0.9, 0.22 * intensity, 0.34, -0.08, 0.01, 0.30)
    # Target Drone 4-layer Fireball Detonation boom (+0.04s after muzzle fire)
    t_b = t_fire + 0.04
    add_tone(t_b, 0.65, 115, 28, 0.34 * intensity, "sine", -0.25, 0.004, 0.52)
    add_noise(t_b, 0.95, 0.36 * intensity, 0.14, -0.28, 0.005, 0.72)
    add_noise(t_b + 0.02, 0.45, 0.20 * intensity, 0.48, -0.20, 0.004, 0.35)


def main():
    # 0.00-0.95s: Supersonic F-14 jet roar + crisp digital pixel-wipe shimmer
    add_noise(0.00, 1.35, 0.22, 0.12, 0.18, 0.04, 0.35)
    add_tone(0.14, 0.68, 620, 1480, 0.09, "sine", 0.15, 0.04, 0.18)

    # 0.95-2.50s: Hook Act 5-step Transformation + Heavy Battroid Landing Thud at 2.48s!
    add_transform_seq(0.95, 1.48, 1.05)
    add_tone(2.48, 0.28, 125, 36, 0.32, "sine", 0.10, 0.004, 0.22)
    add_noise(2.48, 0.22, 0.22, 0.16, 0.10, 0.004, 0.18)

    # 2.75-4.20s: First Hook Straight Laser + Fireball Explosion!
    add_laser_blast(2.75, 0.37, 3.12, 0.92, 1.02)

    # 4.25-4.75s: Left card slide-out whoosh
    add_noise(4.20, 0.48, 0.12, 0.26, -0.35, 0.06, 0.25)

    # 4.95-8.25s: Slow-Mo 0.35x 5-Step Mechanical Replay
    add_transform_seq(4.95, 3.15, 0.85)
    add_noise(4.85, 2.20, 0.10, 0.10, 0.0, 0.10, 0.50)

    # 8.80-9.75s: Hover-Dash Thruster Strafe
    add_noise(8.80, 0.88, 0.20, 0.22, -0.20, 0.05, 0.32)
    add_tone(8.80, 0.75, 190, 340, 0.10, "tri", -0.15, 0.05, 0.25)

    # 9.75-13.35s: Full-Screen Double Laser Salvo + Giant Fireball Obliteration!
    add_laser_blast(9.75, 0.50, 10.25, 0.90, 1.05)
    add_laser_blast(11.75, 0.40, 12.15, 0.95, 1.15)

    # 13.40-15.40s: Livery Swap crisp synth ticks
    for ts in [13.42, 14.10, 14.75]:
        add_tone(ts, 0.14, 780, 1180, 0.11, "sine", 0.0, 0.005, 0.10)

    # 15.50-18.00s: Reverse Transform + Twin Mach Afterburner Flyout!
    add_transform_seq(15.50, 1.30, 0.92)
    add_noise(16.40, 1.60, 0.30, 0.16, 0.15, 0.12, 0.45)
    add_tone(16.55, 1.40, 140, 420, 0.14, "saw", 0.12, 0.10, 0.40)

    # Soft limiter & write 16-bit PCM stereo WAV
    peak = max(max(abs(x) for x in buf_l), max(abs(x) for x in buf_r), 1e-6)
    gain = min(1.0, 0.88 / peak)
    os.makedirs(os.path.dirname(OUT_WAV), exist_ok=True)
    with wave.open(OUT_WAV, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        frames = bytearray(N * 4)
        for i in range(N):
            sl = int(max(-1.0, min(1.0, math.tanh(buf_l[i] * gain * 1.15))) * 32767)
            sr = int(max(-1.0, min(1.0, math.tanh(buf_r[i] * gain * 1.15))) * 32767)
            struct.pack_into("<hh", frames, i * 4, sl, sr)
        wf.writeframes(frames)
    print(f"Wrote synced 18.00s stereo SFX -> {OUT_WAV} ({os.path.getsize(OUT_WAV)/1024:.1f} KB)")


if __name__ == "__main__":
    main()
