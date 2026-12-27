from pathlib import Path
from zipfile import ZipFile
import json
import struct
import hashlib

mod_id = "mtr_rope_platform_doors"
path = Path("build/libs/MTR_Rope_Platform_Doors_0.0.0alpha_Build000001.jar")
with ZipFile(path) as jar:
    assert jar.testzip() is None
    entries = jar.namelist()
    assert len(entries) == len(set(entries))
    assert all(not any(part.startswith("._") for part in entry.split("/")) for entry in entries)
    assert not any(entry.startswith("org/mtr/") or "DoorGameTests" in entry for entry in entries)
    for entry in entries:
        if entry.endswith(".json"):
            json.loads(jar.read(entry))
        elif entry.endswith(".png"):
            assert jar.read(entry).startswith(b"\x89PNG\r\n\x1a\n")
        elif entry.endswith(".class"):
            assert struct.unpack(">H", jar.read(entry)[6:8])[0] == 61
    manifest = json.loads(jar.read("fabric.mod.json"))
    assert manifest["id"] == mod_id
    assert manifest["version"] == "0.0.0alpha"
    assert manifest["depends"]["mtr"] == "4.0.5"
    assert {entry.rsplit("/", 1)[-1] for entry in entries if "/lang/" in entry and entry.endswith(".json")} == {
        "en_us.json", "zh_cn.json", "zh_tw.json", "zh_hk.json", "ja_jp.json"
    }
    assert "assets/mtr_rope_platform_doors/textures/entity/carriage.png" in entries
bbmodel = json.loads(Path("models/rope_platform_door.bbmodel").read_text())
assert {part["name"] for part in bbmodel["outliner"]} == {"fixed", "moving"}
assert sum(element["name"].startswith("rope_") for element in bbmodel["elements"]) == 5
assert Path("build-number.txt").read_text().strip() == "000002"
digest = hashlib.sha256(path.read_bytes()).hexdigest()
print(f"{digest}  {path}")
