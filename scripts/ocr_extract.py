# scripts/ocr_extract.py
import os
import sys
from pathlib import Path
import re
import json

import cv2
import numpy as np
from PIL import Image
import pytesseract
import pandas as pd

# optional date parser
try:
    from dateutil import parser as date_parser
    _HAS_DATEUTIL = True
except Exception:
    _HAS_DATEUTIL = False

# ----------------------------
# Paths (robust)
# ----------------------------
SCRIPTDIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPTDIR.parent
IMG_DIR = PROJECT_ROOT / "out" / "synthetic"
OUT_CSV = PROJECT_ROOT / "out" / "extracted_results.csv"

print("Script dir:", SCRIPTDIR)
print("Project root:", PROJECT_ROOT)
print("Looking for images in:", IMG_DIR)
print("Will write CSV to:", OUT_CSV)

if not IMG_DIR.exists():
    print("ERROR: Image folder not found:", IMG_DIR)
    sys.exit(1)

# Quick tesseract check
try:
    ver = pytesseract.get_tesseract_version()
    print("Tesseract version found:", ver)
except Exception as e:
    print("ERROR: pytesseract cannot find the tesseract binary.")
    print("Make sure Tesseract is installed and added to your PATH.")
    print("Exception:", e)
    sys.exit(1)

# ----------------------------
# OCR helpers & cleaners
# ----------------------------
def preprocess_for_ocr(img_bgr):
    """Denoise, adaptive threshold, remove small speckle."""
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    # denoise
    gray = cv2.fastNlMeansDenoising(gray, None, 10, 7, 21)
    # sharpen (unsharp mask)
    gaussian = cv2.GaussianBlur(gray, (0,0), sigmaX=1.0)
    sharp = cv2.addWeighted(gray, 1.5, gaussian, -0.5, 0)
    # adaptive threshold for uneven lighting
    th = cv2.adaptiveThreshold(sharp, 255,
                               cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                               cv2.THRESH_BINARY, 15, 3)
    # morphological opening to reduce small noise
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (1,1))
    th = cv2.morphologyEx(th, cv2.MORPH_OPEN, kernel)
    return th

def ocr_with_conf(img_crop, psm=6, whitelist=None):
    """
    Run Tesseract on the provided crop (numpy array).
    Returns (text, avg_confidence)
    """
    pil = Image.fromarray(img_crop)
    config = f"--psm {psm}"
    if whitelist:
        # ensure no spaces in whitelist string
        config += f" -c tessedit_char_whitelist={whitelist}"
    data = pytesseract.image_to_data(pil, output_type=pytesseract.Output.DICT, config=config)
    words = [w for w in data.get("text", []) if str(w).strip() != ""]
    text = " ".join(words).strip()
    confs = []
    for c in data.get("conf", []):
        try:
            # conf may be '-1' or numeric string
            ci = int(float(c))
            if ci >= 0:
                confs.append(ci)
        except Exception:
            continue
    avg_conf = float(np.mean(confs)) if confs else 0.0
    return text, avg_conf

# cleaners / formatters
def clean_digits_only(s):
    return re.sub(r"\D", "", str(s) or "")

def clean_pan(s):
    s2 = re.sub(r"[^A-Za-z0-9]", "", str(s or "")).upper()
    if re.match(r"^[A-Z]{5}[0-9]{4}[A-Z]$", s2):
        return s2
    return s2

def clean_phone(s):
    s2 = re.sub(r"[^0-9+]", "", str(s or ""))
    return s2

def parse_date_robust(s):
    s0 = str(s or "")
    if not s0.strip():
        return ""
    s0 = s0.replace("\\", "/").replace("-", "/").replace(".", "/").strip()
    # try dateutil if available
    if _HAS_DATEUTIL:
        try:
            dt = date_parser.parse(s0, dayfirst=True, fuzzy=True)
            return dt.strftime("%d/%m/%Y")
        except Exception:
            pass
    # fallback: simple dd/mm/yyyy regex
    m = re.search(r"(\d{1,2})\D+(\d{1,2})\D+(\d{2,4})", s0)
    if m:
        d, mo, y = m.group(1), m.group(2), m.group(3)
        if len(y) == 2:
            # heuristics: treat 00-30 as 2000-2030 else 1900s
            yy = int(y)
            if yy <= 30:
                y = "20" + y
            else:
                y = "19" + y
        return f"{int(d):02d}/{int(mo):02d}/{int(y):04d}"
    return ""

def clean_name(s):
    s0 = str(s or "")
    # remove weird chars but keep letters dot dash comma
    s1 = re.sub(r"[^A-Za-z\s\.\-\,]", "", s0)
    s1 = re.sub(r"\s{2,}", " ", s1).strip()
    return s1.title()

# ----------------------------
# Field boxes (A4 @ 300 DPI) - same as generator
# ----------------------------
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

# ----------------------------
# Main loop: process images and write CSV
# ----------------------------
rows = []
files = sorted([f for f in os.listdir(str(IMG_DIR)) if f.lower().endswith((".jpg", ".jpeg", ".png"))])
if not files:
    print("No images found in", IMG_DIR)
    sys.exit(1)

print("Found", len(files), "images. Processing...")

for i, fname in enumerate(files, start=1):
    path = str(IMG_DIR / fname)
    img = cv2.imread(path)
    if img is None:
        print("Warning: failed to read", path)
        continue

    row = {"file": fname}
    for k, (x,y,w,h) in FIELD_BOXES.items():
        # clamp bbox
        ih, iw = img.shape[:2]
        x1, y1 = max(0, int(x)), max(0, int(y))
        x2, y2 = min(iw, int(x+w)), min(ih, int(y+h))
        crop = img[y1:y2, x1:x2]
        if crop.size == 0:
            text = ""
            conf = 0.0
            row[k] = ""
            continue

        pre = preprocess_for_ocr(crop)

        # Field-specific OCR + cleaning
        if k in ("aadhar",):
            txt, conf = ocr_with_conf(pre, psm=7, whitelist="0123456789")
            cleaned = clean_digits_only(txt)
            # enforce length 12 if possible
            if len(cleaned) >= 12:
                cleaned = cleaned[:12]
            row[k] = cleaned

        elif k in ("mobile", "alt_number", "em_phone"):
            txt, conf = ocr_with_conf(pre, psm=7, whitelist="0123456789+")
            row[k] = clean_phone(txt)

        elif k == "pan":
            txt, conf = ocr_with_conf(pre, psm=7, whitelist="ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")
            row[k] = clean_pan(txt)

        elif k == "dob":
            txt, conf = ocr_with_conf(pre, psm=7, whitelist="0123456789/")
            row[k] = parse_date_robust(txt)

        elif k in ("full_name", "guardian_name", "em_name"):
            txt, conf = ocr_with_conf(pre, psm=6)
            row[k] = clean_name(txt)

        elif k == "email":
            txt, conf = ocr_with_conf(pre, psm=6)
            # simple cleanup: remove leading/trailing non-email junk
            txt2 = txt.replace("\n", "").strip()
            # if multiple tokens, try to find the token containing '@'
            if "@" in txt2:
                # split and take token with @
                toks = re.split(r"\s+", txt2)
                tok = next((t for t in toks if "@" in t), txt2)
                row[k] = tok.strip().strip(',.')
            else:
                row[k] = txt2

        else:
            txt, conf = ocr_with_conf(pre, psm=6)
            row[k] = txt.strip()

        # optionally store confidences if you want (add columns like k+"_conf")
        row[f"{k}_conf"] = round(conf, 1)

    rows.append(row)
    if i % 20 == 0:
        print("Processed", i, "images")

# write CSV
df = pd.DataFrame(rows)
outdir = OUT_CSV.parent
outdir.mkdir(parents=True, exist_ok=True)
df.to_csv(OUT_CSV, index=False)
print("Saved OCR results to", OUT_CSV)



