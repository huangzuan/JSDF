"""Import the user's seven mono takes. Keep the two closing announcements intact."""
import json
import subprocess
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIO = ROOT / "train-pack/assets/kintetsu_audio"
FLEET = AUDIO / "sounds/fleet"
TAKES = ROOT / "build/preview/door-recording"
CLIPS = {"open": (2,), "close": (1, 3), "open_b": (4,), "close_b": (1, 5),
         "open_7000": (6,), "close_7000": (7,)}


def main():
    events = json.loads((AUDIO / "sounds.json").read_text())
    for name, takes in CLIPS.items():
        frames = []
        for take in takes:
            with wave.open(str(TAKES / f"{take:02}.wav")) as clip:
                assert (clip.getnchannels(), clip.getsampwidth(), clip.getframerate()) == (1, 2, 48000)
                frames.append(clip.readframes(clip.getnframes()))
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "s16le", "-ar", "48000",
                        "-ac", "1", "-i", "-", "-c:a", "libvorbis", "-q:a", "6",
                        str(FLEET / (name + ".ogg"))], input=b"".join(frames), check=True)
        events["fleet_" + name] = {"sounds": ["kintetsu_audio:fleet/" + name]}
    (AUDIO / "sounds.json").write_text(json.dumps(events, indent=2) + "\n")
    cfg = FLEET / "sound.cfg"
    cfg.write_text(cfg.read_text().replace("DoorCloseSoundLength = 1.5", "DoorCloseSoundLength = 1.0"))


if __name__ == "__main__":
    main()
