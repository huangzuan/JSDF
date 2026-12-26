"""Render both Tobashima Memory liveries and open-sided interior views."""
from preview_1252 import Image, np, render, root

folder = root / "train-pack/assets/kintetsu1259"
for code in ("vc67", "vc68"):
    for end, angle in (("a", 57), ("b", 123)):
        name = f"cab_{end}_{code}"
        texture = np.array(Image.open(folder / "textures" / f"{name}.png"))
        render(angle, 7, 5.65, [0, 22, 0], f"{code.upper()}-{end}.png",
               name, folder, texture, folder.parent / "kintetsu1252")
    name = f"cab_a_{code}"
    texture = np.array(Image.open(folder / "textures" / f"{name}.png"))
    render(78, 12, 17, [0, 18, -37], f"{code.upper()}-interior.png",
           name, folder, texture, folder.parent / "kintetsu1252", cutaway=True)
