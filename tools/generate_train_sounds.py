"""Generate original mono vehicle effects for the MTR BVE sound loader."""
import json
from pathlib import Path

import numpy as np
import soundfile as sf

ASSETS = Path(__file__).resolve().parents[1] / "train-pack/assets/kintetsu_audio"
RATE = 24000
rng = np.random.default_rng(5200)
events = {}


def save(name, samples, peak):
    path = ASSETS / "sounds" / "fleet" / (name + ".ogg")
    path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(path, peak * samples / np.max(np.abs(samples)), RATE, subtype="VORBIS")
    events["fleet_" + name] = {"sounds": ["kintetsu_audio:fleet/" + name]}


def noise(seconds, low, high):
    n = round(seconds * RATE)
    spectrum = np.fft.rfft(rng.normal(size=n))
    freq = np.fft.rfftfreq(n, 1 / RATE)
    spectrum *= (freq >= low) & (freq <= high)
    signal = np.fft.irfft(spectrum, n)
    return signal / signal.std()


def tone(t, hz):
    return np.sin(2 * np.pi * t * hz)


def transient(t, start, duration):
    elapsed = np.maximum(0, t - start)
    return (t >= start) * np.exp(-elapsed / duration)


def main():
    t = np.arange(2 * RATE) / RATE
    save("run", noise(2, 35, 180) + .4 * noise(2, 180, 1300), .44)
    save("loop", noise(2, 50, 350) + .6 * tone(t, 100), .09)
    save("rub", noise(2, 400, 2300) + .5 * tone(t, 820), .24)
    for index, hz in enumerate((112, 260, 144, 340)):
        wave = tone(t, hz) + .4 * tone(t, hz * 2) + .18 * tone(t, hz * 3)
        save("motor" + str(index), wave + .15 * noise(2, 60, 500), .21)
    t = np.arange(RATE) / RATE
    save("joint", (noise(1, 45, 950) + tone(t, 72)) * transient(t, .01, .045), .55)
    for name, duration in (("release", .16), ("brake", .29)):
        save(name, noise(1, 480, 5500) * transient(t, .01, duration) * (1-t), .32)
    for name, duration in (("open", 1.3), ("close", 1.5)):
        t = np.arange(round(duration * RATE)) / RATE
        closing = name == "close"
        stop = duration - .19
        # Valve release, air flow through the cylinder, then a cushioned stop.
        valve = transient(t, .012, .014) * noise(duration, 280, 3800)
        pressure = np.clip((t - .04) / .075, 0, 1) * np.clip((stop - t) / .24, 0, 1)
        air = noise(duration, 700, 5300) + .6 * noise(duration, 280, 1100)
        air *= pressure * (.55 + .45 * np.exp(-t / .32))
        air += .55 * noise(duration, 1500, 6500) * transient(t, stop, .047)
        motion = np.sin(np.pi * np.clip((t-.1)/(stop-.1), 0, 1)) ** 2
        slide = .25 * motion * noise(duration, 55, 460)
        impact = transient(t, stop, .049) * (tone(t-stop, 78) + .55 * tone(t-stop, 144))
        latch = transient(t, stop+.021, .022) * noise(duration, 140, 2100)
        sound = .8 * valve + .65 * air + slide + (2.5 if closing else 1.3) * impact + .65 * latch
        save(name, sound * np.clip((duration-t) / .03, 0, 1), .65)
    folder = ASSETS / "sounds/fleet"
    (folder / "sound.cfg").write_text("""Version 1.0
[MTR]
DoorCloseSoundLength = 1.5
MotorNoiseDataType = 4
MotorOutputAtCoast = 0.15
[Run]
0 = run.wav
[Joint]
0 = joint.wav
[Motor]
0 = motor0.wav
1 = motor1.wav
2 = motor2.wav
3 = motor3.wav
[Brake]
BcReleaseFull = brake.wav
BcReleaseHigh = release.wav
[Door]
Open = open.wav
Close = close.wav
[Others]
Noise = loop.wav
Shoe = rub.wav
""")
    sections = []
    for index, name in enumerate(("P1", "P2", "B1", "B2")):
        sections.append("#MOTOR_" + name)
        for step in range(801):
            speed = step / 5
            pitch = 52 + speed * (1.35 if index % 2 == 0 else .85)
            volume = min(1, speed / 8) * max(0, 1 - speed / 180)
            sections.append(f"{index},{pitch:.2f},{volume * (98 if index % 2 == 0 else 40):.2f}")
    (folder / "train.dat").write_text("\n".join(sections) + "\n")
    (ASSETS / "sounds.json").write_text(json.dumps(events, indent=2) + "\n")


if __name__ == "__main__":
    main()
