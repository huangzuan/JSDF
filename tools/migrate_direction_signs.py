"""Write resource-pack overrides for vehicles using the legacy destination displays."""
import json
from train_lighting import stage_lighting, write
import sys
from pathlib import Path

PACK = Path(__file__).resolve().parents[1] / "train-pack"
ASSETS = PACK / "assets"
OUTPUT = Path(sys.argv[1])
LEGACY = {
    "vc60:front": "led_front",
    "vc60:side": "led_side",
    "kintetsu5800:rollsign_front": "roll_front",
    "kintetsu5800:rollsign_side": "roll_side",
}

catalog = json.loads((ASSETS / "mtr/mtr_custom_resources.json").read_bytes())
for vehicle in catalog["vehicles"]:
    vehicle["bveSoundBaseResource"] = "kintetsu_audio:fleet"
panels = json.loads((ASSETS / "kintetsu_signs/direction_signs/defaults.json").read_bytes())
properties = {model["modelPropertiesResource"] for car in catalog["vehicles"] for model in car["models"]}
written = set()
for resource in sorted(properties):
    path = Path("assets") / resource.replace(":", "/", 1)
    data = json.loads((PACK / path).read_bytes())
    changed = False
    for part in data["parts"]:
        mode = LEGACY.get(part.get("displayDefaultText"))
        if part.get("type") == "DISPLAY" and mode:
            ids = [panel["id"] for panel in panels if panel["id"].endswith("_" + mode)]
            part["displayDefaultText"] = f"rope_sign:{mode}/" + ",".join(ids)
            changed = True
    target = OUTPUT / path
    if changed:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
        written.add(target)
for old in OUTPUT.glob("assets/**/properties/*.json"):
    if not old.name.startswith("._") and old not in written:
        old.unlink(missing_ok=True)

stage_lighting(PACK, OUTPUT, catalog)

write(OUTPUT / "assets/mtr/mtr_custom_resources.json", catalog)
