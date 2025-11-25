# scripts/google_sheet_auto_sync.py
import gspread
from oauth2client.service_account import ServiceAccountCredentials
from pathlib import Path
import json
import pandas as pd

# ---------------------------------------------------------
# CONFIG
# ---------------------------------------------------------
SCOPE = ["https://www.googleapis.com/auth/spreadsheets",
         "https://www.googleapis.com/auth/drive"]

CREDENTIALS_PATH = Path("credentials/service_account.json")
REAL_LABELS_DIR = Path("out/real_labels")

SPREADSHEET_ID = "1OkitFhHWl1RsG7f4SfjXHlCwQjm_s2X4Ymfa1KJSmjc"
SHEET_NAME = "Sheet1"

# ---------------------------------------------------------
# Connect to Google Sheet
# ---------------------------------------------------------
def connect_google_sheet():
    creds = ServiceAccountCredentials.from_json_keyfile_name(
        str(CREDENTIALS_PATH), SCOPE
    )
    client = gspread.authorize(creds)
    sheet = client.open_by_key(SPREADSHEET_ID).worksheet(SHEET_NAME)
    return sheet

# ---------------------------------------------------------
# Load all corrected JSON files → DataFrame (cleaned)
# ---------------------------------------------------------
def load_corrected_data():
    all_files = sorted(REAL_LABELS_DIR.glob("*.json"))
    if not all_files:
        print("No corrected JSON files found in:", REAL_LABELS_DIR)
        return pd.DataFrame()

    rows = []
    all_keys = set()
    for json_file in all_files:
        with open(json_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        data = {k: ("" if v is None else v) for k, v in data.items()}  # turn None -> ""
        data["file"] = json_file.stem + ".jpg"  # add filename
        rows.append(data)
        all_keys.update(data.keys())

    # ensure all rows have the same columns (fill missing with empty string)
    cols = ["file"] + sorted(k for k in all_keys if k != "file")
    normalized_rows = []
    for r in rows:
        nr = {c: (r.get(c, "") if r.get(c, "") is not None else "") for c in cols}
        normalized_rows.append(nr)

    df = pd.DataFrame(normalized_rows, columns=cols)

    # CLEANING: replace NaN, strip whitespace, convert floats that represent ints (e.g. "7717697647.0") -> "7717697647"
    df = df.fillna("")
    # remove accidental ".0" on all string cells that look like integer floats
    def fix_cell(v):
        if isinstance(v, float) and v.is_integer():
            return str(int(v))
        s = str(v)
        # remove trailing .0 that may have been introduced by earlier conversions
        if s.endswith(".0") and s.replace(".0","").isdigit():
            return s[:-2]
        return s
    df = df.applymap(lambda x: fix_cell(x).strip())

    return df

# ---------------------------------------------------------
# Sync DataFrame to Google Sheet (clean upload)
# ---------------------------------------------------------
def sync_to_google_sheet(df):
    sheet = connect_google_sheet()

    # Clear sheet
    sheet.clear()

    # Prepare rows as string lists
    header = df.columns.tolist()
    sheet.append_row(header)

    # Convert each row to strings and ensure no 'nan' literals
    for _, row in df.iterrows():
        values = [("" if pd.isna(v) else str(v)) for v in row.tolist()]
        # optionally strip trailing .0 again
        values = [v.rstrip(".0") if isinstance(v, str) else v for v in values]
        sheet.append_row(values)

    print(f"Uploaded {len(df)} corrected rows to Google Sheets!")

# ---------------------------------------------------------
# MAIN
# ---------------------------------------------------------
def main():
    df = load_corrected_data()
    if df.empty:
        print("Nothing to sync.")
        return

    sync_to_google_sheet(df)

if __name__ == "__main__":
    main()
