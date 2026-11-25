"""Assemble rendered source-pose thumbnails and an optional running GIF."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "artifacts/blitz/python"))
from PIL import Image, ImageDraw, ImageFont

out = ROOT / "artifacts/blitz/authoring/previews"
labels = [("idle", "IDLE / source breathing"), ("run", "RUN / original cycle"),
          ("tackle", "TACKLE / shoulder dive"), ("spear_tackle", "SPEAR / head-first dive"),
          ("ground_drop", "GROUND DROP / butt drop"), ("jump", "JUMP / hurdle candidate"),
          ("stiff_arm", "STIFF ARM / original motion"), ("throw_ball", "THROW / arm motion only"),
          ("ground_elbow_alt", "ALT / elbow drop")]
font_path = Path("C:/Windows/Fonts/arial.ttf")
font = ImageFont.truetype(str(font_path), 20) if font_path.exists() else ImageFont.load_default()
small = ImageFont.truetype(str(font_path), 17) if font_path.exists() else font
sheet = Image.new("RGB", (1260, 1450), "#101820")
draw = ImageDraw.Draw(sheet)
draw.text((24, 20), "NFL BLITZ / FIRST AUTHORING PASS", fill="white", font=font)
draw.text((24, 54), "Original arcade mesh and motion candidates. Smash gameplay integration remains.", fill="#b4c8d8", font=small)
for index, (name, label) in enumerate(labels):
    x, y = (index % 3)*420, 100+(index//3)*430
    im = Image.open(out / (name+".png")).convert("RGB").resize((420, 390))
    sheet.paste(im, (x, y))
    draw.text((x+12, y+398), label, fill="white", font=small)
draw.text((24, 1414), "Working Bears uniform; no jersey digits or ball attachment yet. Timing is provisional.", fill="#b4c8d8", font=small)
sheet.save(out / "animation_contact_sheet.png")
frames = sorted((out / "run_frames").glob("*.png"))
if frames:
    images = [Image.open(path).convert("RGB") for path in frames]
    images[0].save(out / "run.gif", save_all=True, append_images=images[1:], loop=0,
                   duration=67, disposal=2)
print(out / "animation_contact_sheet.png")
if frames:
    print(out / "run.gif")
