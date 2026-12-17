"""Generate original synthetic game sounds with Python's standard library.

Run from the project root: python tools/generate_audio.py
Existing files are preserved; remove a generated file first to regenerate it.
"""
from pathlib import Path
import math
import random
import struct
import wave

ROOT = Path(__file__).resolve().parent.parent
RATE = 22050

def write_wav(path, seconds, sample):
    if path.exists(): return
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), 'wb') as output:
        output.setparams((1, 2, RATE, 0, 'NONE', 'not compressed'))
        frames = bytearray()
        for i in range(int(seconds * RATE)):
            value = max(-1, min(1, sample(i / RATE, i)))
            frames.extend(struct.pack('<h', int(value * 32767)))
        output.writeframes(frames)

def effect(name, duration, tone, noise, decay):
    rng = random.Random(name)
    def sample(t, i):
        env = math.exp(-t * decay) * min(1, t * 150)
        chirp = math.sin(2 * math.pi * (tone*t - min(t, .18)*t*tone*.7))
        return .42 * env * ((1-noise)*chirp + noise*rng.uniform(-1,1))
    write_wav(ROOT/'assets'/'sounds'/f'{name}.wav', duration, sample)

for spec in [('punch',.20,115,.55,18), ('kick',.25,75,.45,13),
             ('block',.18,510,.4,20), ('perfect',.32,920,.15,10),
             ('guard_break',.4,160,.8,9), ('super',.7,155,.25,5),
             ('special',.5,450,.18,6), ('ko',.75,90,.4,5),
             ('menu',.10,700,.05,25)]:
    effect(*spec)

# A quiet, original eight-second loop: bass pulse, minor-key arpeggio and percussion.
def music(t, i):
    beat = t % .5
    step = int(t / .5) % 8
    notes = [110, 130.81, 164.81, 130.81, 98, 130.81, 146.83, 130.81]
    bass = math.sin(2*math.pi*notes[step]*t) * math.exp(-beat*4)
    arp = math.sin(2*math.pi*notes[step]*2*t) * math.exp(-beat*7)
    kick = math.sin(2*math.pi*(55*beat-25*beat*beat)) * math.exp(-beat*18)
    end_fade = min(1.0, t*8, (8-t)*8)
    return max(0, end_fade)*(.13*bass+.045*arp+.12*kick)
write_wav(ROOT/'assets'/'music'/'arena_loop.wav', 8, music)
