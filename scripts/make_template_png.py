# make_template_png.py
from PIL import Image, ImageDraw, ImageFont
import os

# OUTPUT settings
OUT = "../data/template_a4.png"
W_MM = 210    # A4 width mm
H_MM = 297    # A4 height mm
DPI = 300     # choose 300 for good OCR resolution

# convert mm to pixels
px_per_mm = DPI / 25.4
W = int(W_MM * px_per_mm)
H = int(H_MM * px_per_mm)

os.makedirs(os.path.dirname(OUT), exist_ok=True)

# create white A4 canvas
img = Image.new("RGB", (W, H), (255, 255, 255))
draw = ImageDraw.Draw(img)

# fonts: try to use a font from ../fonts or fallback to default
def get_font(size):
    fonts_dir = os.path.join(os.path.dirname(__file__), "..", "fonts")
    candidates = []
    if os.path.isdir(fonts_dir):
        candidates = [os.path.join(fonts_dir,f) for f in os.listdir(fonts_dir) if f.lower().endswith(".ttf")]
    try:
        if candidates:
            return ImageFont.truetype(candidates[0], size)
    except Exception:
        pass
    return ImageFont.load_default()

title_font = get_font(36)
label_font = get_font(18)

# helper to draw label + box
def labeled_box(x, y, w, h, label, line_height=4):
    draw.text((x, y-24), label, font=label_font, fill=(0,0,0))
    # draw rectangle for value area
    draw.rectangle([x, y, x+w, y+h], outline=(0,0,0), width=2)
    # draw a light baseline for handwriting if desired
    # draw.line([x+6, y+h-8, x+w-6, y+h-8], fill=(0,0,0), width=1)

# Header
draw.text((W//2 - 200, 40), "ORGANISATION NAME", font=title_font, fill=(0,0,0))
draw.text((W//2 - 200, 80), "Employee / Member Information Form", font=label_font, fill=(0,0,0))
draw.text((W-350, 90), "Date: __/__/____", font=label_font, fill=(0,0,0))

# Coordinates are in pixels; we choose a comfortable left margin
left = int(25 * px_per_mm)
cur_y = int(30 * px_per_mm)

cur_y += int(24 * px_per_mm)
# Personal details
draw.text((left, cur_y), "1. Personal Details", font=label_font, fill=(0,0,0))
cur_y += int(12 * px_per_mm)

labeled_box(left, cur_y, int(160 * px_per_mm), int(10 * px_per_mm), "Full Name:")
cur_y += int(18 * px_per_mm)
labeled_box(left, cur_y, int(160 * px_per_mm), int(10 * px_per_mm), "Father / Guardian:")
cur_y += int(18 * px_per_mm)
labeled_box(left, cur_y, int(80 * px_per_mm), int(10 * px_per_mm), "Date of Birth:")
labeled_box(left + int(90 * px_per_mm), cur_y, int(60 * px_per_mm), int(10 * px_per_mm), "Gender:")
cur_y += int(22 * px_per_mm)

# Contact details
cur_y += int(8 * px_per_mm)
draw.text((left, cur_y), "2. Contact Information", font=label_font, fill=(0,0,0))
cur_y += int(12 * px_per_mm)

labeled_box(left, cur_y, int(80 * px_per_mm), int(10 * px_per_mm), "Mobile Number:")
labeled_box(left + int(90 * px_per_mm), cur_y, int(80 * px_per_mm), int(10 * px_per_mm), "Alt Number:")
cur_y += int(18 * px_per_mm)
labeled_box(left, cur_y, int(170 * px_per_mm), int(10 * px_per_mm), "Email Address:")
cur_y += int(18 * px_per_mm)
labeled_box(left, cur_y, int(170 * px_per_mm), int(10 * px_per_mm), "Address (Line 1):")
cur_y += int(18 * px_per_mm)
labeled_box(left, cur_y, int(170 * px_per_mm), int(10 * px_per_mm), "City / State / PIN:")

# Identification
cur_y += int(26 * px_per_mm)
draw.text((left, cur_y), "3. Identification Details", font=label_font, fill=(0,0,0))
cur_y += int(12 * px_per_mm)
labeled_box(left, cur_y, int(90 * px_per_mm), int(10 * px_per_mm), "Aadhar Number:")
labeled_box(left + int(100 * px_per_mm), cur_y, int(90 * px_per_mm), int(10 * px_per_mm), "PAN Number:")
cur_y += int(20 * px_per_mm)

# Emergency Contact
cur_y += int(10 * px_per_mm)
draw.text((left, cur_y), "4. Emergency Contact", font=label_font, fill=(0,0,0))
cur_y += int(12 * px_per_mm)
labeled_box(left, cur_y, int(120 * px_per_mm), int(10 * px_per_mm), "Name:")
labeled_box(left + int(130 * px_per_mm), cur_y, int(90 * px_per_mm), int(10 * px_per_mm), "Relationship:")
cur_y += int(18 * px_per_mm)
labeled_box(left, cur_y, int(120 * px_per_mm), int(10 * px_per_mm), "Mobile Number:")

# Declaration + signature
cur_y += int(28 * px_per_mm)
draw.text((left, cur_y), "5. Declaration", font=label_font, fill=(0,0,0))
cur_y += int(12 * px_per_mm)
draw.text((left, cur_y), "I hereby declare that the information provided above is true and correct.", font=label_font, fill=(0,0,0))
cur_y += int(22 * px_per_mm)
draw.text((left, cur_y), "Signature: ____________________   Date: __/__/____", font=label_font, fill=(0,0,0))

# Save
img.save(os.path.join(os.path.dirname(__file__), OUT))
print("Saved template:", OUT)
