# scripts/evaluate.py  -- robust evaluator (paste/replace)
import os, sys, json
from pathlib import Path
from difflib import SequenceMatcher

import pandas as pd

# Resolve project paths
SCRIPTDIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPTDIR.parent
SYN_DIR = PROJECT_ROOT / "out" / "synthetic"
OCR_CSV = PROJECT_ROOT / "out" / "extracted_results.csv"

print("Project root:", PROJECT_ROOT)
print("Synthetic dir:", SYN_DIR)
print("OCR CSV:", OCR_CSV)

if not SYN_DIR.exists():
    print("ERROR: synthetic ground-truth folder not found:", SYN_DIR)
    sys.exit(1)
if not OCR_CSV.exists():
    print("ERROR: OCR CSV not found:", OCR_CSV)
    sys.exit(1)

# Load CSV with robust settings
try:
    df = pd.read_csv(OCR_CSV, dtype=str, encoding="utf-8", keep_default_na=False)
except Exception as e:
    print("ERROR reading CSV:", e)
    print("Try opening the CSV manually to inspect formatting.")
    sys.exit(1)

if df.shape[0] == 0:
    print("CSV looks empty. Exiting.")
    sys.exit(1)

# Normalize column names so they match JSON keys more reliably
def norm_col(c):
    # lower, strip, replace spaces and punctuation with underscore
    import re
    c2 = c.lower().strip()
    c2 = re.sub(r"[^\w]+", "_", c2)            # non-word chars -> underscore
    c2 = re.sub(r"_{2,}", "_", c2)             # collapse underscores
    c2 = c2.strip("_")
    return c2

orig_columns = list(df.columns)
normed_columns = {col: norm_col(col) for col in orig_columns}
df = df.rename(columns=normed_columns)

print("Columns found in CSV (normalized):")
for orig, norm in normed_columns.items():
    print(f"  {orig!r}  ->  {norm!r}")

# We expect a 'file' column (containing sample_0000.jpg). Find best candidate
file_col = None
for candidate in ("file","filename","image","img"):
    if candidate in df.columns:
        file_col = candidate
        break
if file_col is None:
    # try to find a column whose values look like sample_*.jpg
    for c in df.columns:
        sample_vals = df[c].dropna().astype(str).head(10).tolist()
        if any(v.lower().endswith(".jpg") or v.lower().endswith(".png") for v in sample_vals):
            file_col = c
            break

if file_col is None:
    print("ERROR: could not find a 'file' column (e.g. sample_0000.jpg) in the CSV.")
    print("Available columns:", list(df.columns))
    print("Hint: ocr_extract.py must write a 'file' column. If your file names are in another column, rename it to 'file'.")
    sys.exit(1)

print("Using file column:", file_col)

# Helper to load truth
def load_truth_for_row(fname):
    # fname may be e.g. "sample_0001.jpg" or full path; take basename and replace extension
    base = Path(str(fname)).name
    json_name = Path(base).with_suffix(".json").name
    json_path = SYN_DIR / json_name
    if not json_path.exists():
        return None, json_path
    with open(json_path, "r", encoding="utf-8") as fh:
        return json.load(fh), json_path

# Metrics accumulator
metrics = {}
num_files_evaluated = 0
missing_jsons = []

# iterate rows
for idx, row in df.iterrows():
    fname = str(row[file_col]).strip()
    truth, json_path = load_truth_for_row(fname)
    if truth is None:
        missing_jsons.append((fname, json_path))
        continue
    num_files_evaluated += 1
    # for each field in truth, compare with CSV column if present (normalized)
    for field, gt_val in truth.items():
        norm_field = norm_col(field)
        pred = str(row.get(norm_field, "")).strip()
        gt = "" if gt_val is None else str(gt_val).strip()
        if norm_field not in metrics:
            metrics[norm_field] = {"matches":0, "total":0, "sum_ratio":0.0, "examples":[]}
        metrics[norm_field]["total"] += 1
        if pred.upper() == gt.upper():
            metrics[norm_field]["matches"] += 1
        ratio = SequenceMatcher(None, pred.upper(), gt.upper()).ratio()
        metrics[norm_field]["sum_ratio"] += ratio
        # store a few mismatches for debug
        if len(metrics[norm_field]["examples"]) < 6 and pred.upper() != gt.upper():
            metrics[norm_field]["examples"].append({"file": fname, "pred": pred, "gt": gt, "sim": ratio})

if num_files_evaluated == 0:
    print("No files matched between CSV and synthetic JSONs. Check filenames are consistent.")
    if missing_jsons:
        print("Missing JSONs (first 10):")
        for m in missing_jsons[:10]:
            print("  csv-file:", m[0], "expected-json:", m[1])
    sys.exit(1)

# Print results
print(f"Evaluated {num_files_evaluated} files. Field-wise results:")
for field, stats in sorted(metrics.items(), key=lambda x: x[0]):
    total = stats["total"]
    exact_pct = stats["matches"] / total * 100 if total else 0.0
    avg_sim = stats["sum_ratio"] / total if total else 0.0
    print(f"- {field:25s}  exact={exact_pct:6.1f}%   avg_sim={avg_sim:.3f}   n={total}")
    if stats["examples"]:
        print("   Examples of mismatches (up to 6):")
        for ex in stats["examples"]:
            p = ex["pred"] if ex["pred"]!="" else "<EMPTY>"
            g = ex["gt"] if ex["gt"]!="" else "<EMPTY>"
            print(f"     {ex['file']}: pred={p!r}  gt={g!r}  sim={ex['sim']:.3f}")
print()

if missing_jsons:
    print("Note: Some CSV rows had no corresponding JSON ground-truth. First 10 missing:")
    for m in missing_jsons[:10]:
        print("  csv-file:", m[0], "expected-json:", m[1])


