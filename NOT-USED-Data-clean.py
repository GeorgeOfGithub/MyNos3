import sys
import pandas as pd

INPUT_FILE = "nos3_telemetry_aggregated.csv"
OUTPUT_FILE = "telemetry_clean.csv"

def clean_data():
    print(f"Loading {INPUT_FILE}...")
    try:
        # 1. Read raw text lines to normalize delimiters before parsing
        with open(INPUT_FILE, "r", encoding="utf-8") as f:
            lines = f.readlines()
    except FileNotFoundError:
        print(f"Error: Could not find '{INPUT_FILE}'.")
        sys.exit(1)

    print(f"Raw lines read: {len(lines)}")

    # Keep the expected header
    header = lines[0].strip().replace(",", ";")
    fixed_lines = [header + "\n"]

    # Convert any rogue comma-delimited lines into semicolon-delimited lines
    for line in lines[1:]:
        stripped = line.strip()
        if not stripped:
            continue
        # If line contains no semicolons but has commas, replace commas with semicolons
        if ";" not in stripped and "," in stripped:
            stripped = stripped.replace(",", ";")
        fixed_lines.append(stripped + "\n")

    # Ingest fixed lines into Pandas
    import io
    df = pd.read_csv(io.StringIO("".join(fixed_lines)), sep=";", decimal=".")
    print(f"Initial shape: {df.shape}")

    # 2. Robust timestamp conversion (coerce errors to NaT to prevent crashes)
    df["@timestamp"] = pd.to_datetime(df["@timestamp"], errors="coerce")
    df = df.dropna(subset=["@timestamp"]).reset_index(drop=True)

    # 3. Sort chronologically forward in time
    df = df.sort_values("@timestamp").reset_index(drop=True)

    # 4. Identify non-telemetry metadata and drop ghost/empty rows
    metadata_cols = ["@timestamp", "host_timestamp", "last_ping_time", "length"]
    feature_cols = [col for col in df.columns if col not in metadata_cols]

    # Coerce feature columns to numeric (protects against malformed string residues)
    for col in feature_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Drop rows that have no sensor values anywhere
    df = df.dropna(subset=feature_cols, how="all").reset_index(drop=True)

    # 5. Drop invariant/static columns (0 variance)
    zero_variance_cols = [col for col in feature_cols if df[col].nunique(dropna=True) <= 1]
    if zero_variance_cols:
        print(f"Dropping invariant/constant columns: {zero_variance_cols}")
        df = df.drop(columns=zero_variance_cols)

    # 6. Temporal Alignment (Resample to 1-second major frame and forward-fill)
    df = df.set_index("@timestamp")
    df_1s = df.resample("1s").last()
    df_dense = df_1s.ffill()

    # Drop early startup rows before all sensors have emitted their first packet
    df_dense = df_dense.dropna().reset_index()

    # 7. Save output
    df_dense.to_csv(OUTPUT_FILE, sep=";", index=False)
    print("Cleaning complete!")
    print(f"Final shape: {df_dense.shape}")
    print(f"Remaining null values: {df_dense.isna().sum().sum()}")
    print(f"Clean data saved to: {OUTPUT_FILE}")

if __name__ == "__main__":
    clean_data()