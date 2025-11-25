import streamlit as st
import pandas as pd
import json
import cv2
from pathlib import Path
import numpy as np

# -------------------------------------------------------
# PATH SETUP
# -------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parents[1]
IMG_DIR = PROJECT_ROOT / "out" / "synthetic"
CSV_PATH = PROJECT_ROOT / "out" / "extracted_results.csv"
SAVE_DIR = PROJECT_ROOT / "out" / "real_labels"
SAVE_DIR.mkdir(parents=True, exist_ok=True)

st.set_page_config(layout="wide")
st.title("📄 OCR Review UI (Using CSV Results)")

# -------------------------------------------------------
# LOAD CSV
# -------------------------------------------------------
if not CSV_PATH.exists():
    st.error(f"CSV not found: {CSV_PATH}")
    st.stop()

df = pd.read_csv(CSV_PATH)

if "file" not in df.columns:
    st.error("CSV must contain a 'file' column.")
    st.stop()

file_list = df["file"].tolist()
file_index = st.sidebar.number_input("Select sample index", 
                                     min_value=0, 
                                     max_value=len(file_list)-1, 
                                     value=0, 
                                     step=1)

filename = file_list[file_index]
img_path = IMG_DIR / filename

st.sidebar.write(f"📄 Showing: {filename}")

# -------------------------------------------------------
# LOAD IMAGE
# -------------------------------------------------------
if not img_path.exists():
    st.error(f"Image not found: {img_path}")
    st.stop()

image = cv2.imread(str(img_path))
image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

# Show full form image
st.image(image_rgb, caption=filename, width=600)

# -------------------------------------------------------
# SHOW FIELDS FOR EDIT
# -------------------------------------------------------
st.subheader("📝 Extracted Fields (Editable)")

row = df.iloc[file_index].to_dict()

# Editable fields
editable_fields = [c for c in df.columns if not c.endswith("_conf") and c != "file"]

corrected_data = {}
cols = st.columns(2)

for i, field in enumerate(editable_fields):
    with cols[i % 2]:
        val = row.get(field, "")
        new_val = st.text_input(f"{field}", value=str(val))
        corrected_data[field] = new_val

# -------------------------------------------------------
# SAVE BUTTON
# -------------------------------------------------------
save_path = SAVE_DIR / (Path(filename).stem + ".json")

if st.button("💾 Save Corrected Labels"):
    with open(save_path, "w", encoding="utf-8") as f:
        json.dump(corrected_data, f, indent=4)
    st.success(f"Saved corrected labels to {save_path}")

# -------------------------------------------------------
# NAVIGATION BUTTONS
# -------------------------------------------------------
col_nav = st.sidebar.columns(2)

with col_nav[0]:
    if st.button("⬅ Previous") and file_index > 0:
        st.experimental_set_query_params(file=file_index - 1)

with col_nav[1]:
    if st.button("Next ➡") and file_index < len(file_list)-1:
        st.experimental_set_query_params(file=file_index + 1)

st.sidebar.markdown("---")
st.sidebar.write("Use the number box above to jump to any file.")
