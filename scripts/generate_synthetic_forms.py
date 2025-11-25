# generate_synthetic_forms.py
import os, json, random, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np
from faker import Faker

fake = Faker()

# Resolve paths relative to this script file (robust)
SCRIPTDIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(SCRIPTDIR, ".."))
TEMPLATE_IMG = os.path.join(PROJECT_ROOT, "data", "template_a4.png")
OUT_DIR = os.path.join(PROJECT_ROOT, "out", "synthetic")
FONTS_DIR = os.path.join(PROJECT_ROOT, "fonts")   # robust absolute path
NUM_SAMPLES = 200

# debug print
print("Script dir:", SCRIPTDIR)
print("Project root:", PROJECT_ROOT)
print("Looking for template at:", TEMPLATE_IMG)
print("Fonts dir resolved to:", FONTS_DIR)

# sanity checks
if not os.path.exists(TEMPLATE_IMG):
    print("ERROR: template image not found at:", TEMPLATE_IMG)
    print("Please run make_template_png.py first to generate data/template_a4.png")
    sys.exit(1)

if not os.path.exists(FONTS_DIR):
    print("WARNING: fonts directory not found at:", FONTS_DIR)
else:
    print("Fonts directory exists. Listing .ttf files:")
    for f in sorted(os.listdir(FONTS_DIR)):
        if f.lower().endswith(".ttf"):
            print("  -", f)

# gather fonts (absolute paths)
fonts = []
if os.path.isdir(FONTS_DIR):
    fonts = [os.path.join(FONTS_DIR, f) for f in os.listdir(FONTS_DIR) if f.lower().endswith(".ttf")]
print("Found", len(fonts), "ttf fonts.")

# FIELD_BOXES in pixels for A4 @ 300 DPI (should match your template)
# If you changed the template you may need to adjust these coords.
FIELD_BOXES = {
    "full_name": (int(25*300/25.4), int(60*300/25.4), int(160*300/25.4), int(10*300/25.4)),
    "guardian_name": (int(25*300/25.4), int(78*300/25.4), int(160*300/25.4), int(10*300/25.4)),
    "dob": (int(25*300/25.4), int(96*300/25.4), int(80*300/25.4), int(10*300/25.4)),
    "gender": (int(115*300/25.4), int(96*300/25.4), int(40*300/25.4), int(10*300/25.4)),
    "mobile": (int(25*300/25.4), int(132*300/25.4), int(80*300/25.4), int(10*300/25.4)),
    "alt_number": (int(115*300/25.4), int(132*300/25.4), int(80*300/25.4), int(10*300/25.4)),
    "email": (int(25*300/25.4), int(150*300/25.4), int(170*300/25.4), int(10*300/25.4)),
    "address": (int(25*300/25.4), int(168*300/25.4), int(170*300/25.4), int(10*300/25.4)),
    "city_state_pin": (int(25*300/25.4), int(186*300/25.4), int(170*300/25.4), int(10*300/25.4)),
    "aadhar": (int(25*300/25.4), int(216*300/25.4), int(90*300/25.4), int(10*300/25.4)),
    "pan": (int(125*300/25.4), int(216*300/25.4), int(90*300/25.4), int(10*300/25.4)),
    "em_name": (int(25*300/25.4), int(246*300/25.4), int(120*300/25.4), int(10*300/25.4)),
    "em_rel": (int(145*300/25.4), int(246*300/25.4), int(60*300/25.4), int(10*300/25.4)),
    "em_phone": (int(25*300/25.4), int(266*300/25.4), int(120*300/25.4), int(10*300/25.4)),
}

os.makedirs(OUT_DIR, exist_ok=True)

def rand_text(field):
    if field == "full_name":
        return fake.name().upper()
    if field == "guardian_name":
        return fake.name()
    if field == "dob":
        return fake.date_of_birth(minimum_age=18, maximum_age=70).strftime("%d/%m/%Y")
    if field == "gender":
        return random.choice(["Male","Female","Other"])
    if field == "mobile" or field == "em_phone" or field == "alt_number":
        return "".join([str(random.randint(0,9)) for _ in range(10)])
    if field == "email":
        return fake.email()
    if field == "aadhar":
        return "".join([str(random.randint(0,9)) for _ in range(12)])
    if field == "pan":
        return fake.bothify(text="?????####?").upper()
    if field == "address":
        return fake.street_address()
    if field == "city_state_pin":
        return f"{fake.city()}, {fake.state()} - {fake.postcode()}"
    if field == "em_name":
        return fake.name()
    if field == "em_rel":
        return random.choice(["Father","Mother","Spouse","Friend","Sibling"])
    return "N/A"

def random_augment(img):
    if random.random() < 0.35:
        img = img.rotate(random.uniform(-1.2, 1.2), resample=Image.BILINEAR, expand=False)
    if random.random() < 0.45:
        img = img.filter(ImageFilter.GaussianBlur(radius=random.uniform(0.0, 0.7)))
    arr = np.array(img).astype(np.int16)
    if random.random() < 0.5:
        noise = (np.random.randn(*arr.shape) * 6).astype(np.int16)
        arr = np.clip(arr + noise, 0, 255).astype(np.uint8)
        img = Image.fromarray(arr)
    return img

for i in range(NUM_SAMPLES):
    base = Image.open(TEMPLATE_IMG).convert("RGB")
    draw = ImageDraw.Draw(base)
    labels = {}
    for field, (x,y,w,h) in FIELD_BOXES.items():
        val = rand_text(field)
        labels[field] = val
        # choose font (robust fallback)
        font = None
        if fonts:
            try:
                font_path = random.choice(fonts)
                font_size = max(12, int(h * random.uniform(0.6, 0.95)))
                font = ImageFont.truetype(font_path, font_size)
            except Exception as e:
                font = ImageFont.load_default()
        else:
            font = ImageFont.load_default()
        tx = x + 6

        # compute text height using getbbox
        bbox = font.getbbox(val)
        text_height = bbox[3] - bbox[1]

        ty = y + max(0, (h - text_height) // 2)

        val_draw = " ".join(list(val.upper())) if random.random() < 0.12 else val
        draw.text((tx, ty), val_draw, fill=(0,0,0), font=font)

    base = random_augment(base)
    fname = f"sample_{i:04d}.jpg"
    out_path = os.path.join(OUT_DIR, fname)
    base.save(out_path, quality=90)
    with open(out_path.replace(".jpg", ".json"), "w") as fh:
        json.dump(labels, fh, indent=2)
    if (i+1) % 20 == 0:
        print("Generated", i+1)
print("Done. Samples in", OUT_DIR)
