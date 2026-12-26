"""Keep the Hong Kong platform top continuous at APG doors."""
import json
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from PIL import Image

root = Path(__file__).resolve().parents[1]
texture = "assets/mtr/textures/block/platform_arrow.png"
with ZipFile(root / ".deps/mtr.jar") as mtr:
    original = Image.open(BytesIO(mtr.read(texture))).convert("RGBA")
    for variant in ("", "_indented", "_slab_bottom", "_slab_top"):
        path = f"assets/mtr/models/block/platform_apg{variant}.json"
        model = json.loads(mtr.read(path))
        model["textures"]["top"] = "mtr:block/platform_hk_1"
        output = root / "src/main/resources" / path
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(model, indent=2) + "\n")

# Hide the whole decal so its backing cannot cover the restored platform top.
result = Image.new("RGBA", original.size)
output = root / "src/main/resources" / texture
output.parent.mkdir(parents=True, exist_ok=True)
result.save(output)
