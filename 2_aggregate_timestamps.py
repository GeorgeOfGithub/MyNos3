import argparse
import os
import sys
import numpy as np
import pandas as pd

DEFAULT_INPUT_FILE = "nos3_telemetry_raw.csv"
DEFAULT_OUTPUT_FILE = "nos3_telemetry_aggregated.csv"
CHUNK_SIZE = 500_000

# String/discrete metadata to aggregate with 'last' (last non-null) rather than mean
NON_NUMERIC_COLS = [
    "@timestamp",
    "obs_time",
    "msg_id",
    "eps_solar_array_enabled",
    "fss_valid",
    "gps_valid",
    "st_valid",
    "spacecraft_mode",
    "in_science_mode",
    "in_denmark_box",
    "attack_app",
    "tags",
]

# Derived per-timestamp Software Bus packet counters (must be summed, never averaged)
COUNT_COLS = [
    "sb_pkt_count",
    "sb_eps_hk_count",
    "sb_gnss_hk_count",
]

# Known CCSDS Message IDs for key FSW Housekeeping telemetry packets
EPS_HK_MIDS = {"0x091a", "0x91a", "2330"}
GNSS_HK_MIDS = {"0x0952", "0x952", "2386"}


def add_sb_packet_counts(chunk: pd.DataFrame) -> pd.DataFrame:
    """Derive per-row SB packet indicators from msg_id before collapsing timestamps."""
    if "msg_id" in chunk.columns:
        raw_mid = chunk["msg_id"]
        norm_mid = raw_mid.astype(str).str.strip().str.lower()
        is_sb = raw_mid.notna() & (~norm_mid.isin({"", "nan", "none"}))
        chunk["sb_pkt_count"] = is_sb.astype(np.int32)
        chunk["sb_eps_hk_count"] = (is_sb & norm_mid.isin(EPS_HK_MIDS)).astype(np.int32)
        chunk["sb_gnss_hk_count"] = (is_sb & norm_mid.isin(GNSS_HK_MIDS)).astype(np.int32)
    else:
        chunk["sb_pkt_count"] = np.int32(0)
        chunk["sb_eps_hk_count"] = np.int32(0)
        chunk["sb_gnss_hk_count"] = np.int32(0)
    return chunk


def aggregate_pipeline(input_file: str, output_file: str, chunk_size: int = CHUNK_SIZE):
    if not os.path.exists(input_file):
        print(f"Error: {input_file} not found.")
        sys.exit(1)

    print(f"Aggregating {input_file} in chunks of {chunk_size:,} rows...")

    temp_chunks = []
    chunk_idx = 0
    total_raw_rows = 0
    total_sb_pkts = 0

    reader = pd.read_csv(
        input_file,
        sep=";",
        decimal=".",
        chunksize=chunk_size,
        low_memory=False,
    )

    non_num_set = set(NON_NUMERIC_COLS)
    count_set = set(COUNT_COLS)

    for chunk in reader:
        chunk_idx += 1
        total_raw_rows += len(chunk)
        print(f"Processing chunk {chunk_idx} ({len(chunk):,} rows)...")

        # Parse timestamp safely as UTC
        chunk["@timestamp"] = pd.to_datetime(
            chunk["@timestamp"], utc=True, errors="coerce"
        )
        chunk = chunk.dropna(subset=["@timestamp"])
        if chunk.empty:
            continue

        # Derive Software Bus packet count indicators before grouping
        chunk = add_sb_packet_counts(chunk)
        total_sb_pkts += int(chunk["sb_pkt_count"].sum())

        # Partition columns into numeric sensors, packet counts, and discrete/string metadata
        num_cols = [
            c
            for c in chunk.columns
            if c not in non_num_set and c not in count_set and c != "@timestamp"
        ]
        cat_cols = [
            c
            for c in chunk.columns
            if c in non_num_set and c != "@timestamp"
        ]
        cnt_cols = [c for c in COUNT_COLS if c in chunk.columns]

        for col in num_cols:
            chunk[col] = pd.to_numeric(chunk[col], errors="coerce")

        # Group within chunk to collapse sub-millisecond multi-packet records
        agg_rules = {col: "mean" for col in num_cols}
        for col in cnt_cols:
            agg_rules[col] = "sum"
        for col in cat_cols:
            agg_rules[col] = "last"

        chunk_agg = (
            chunk.groupby("@timestamp", as_index=False)
            .agg(agg_rules)
            .reset_index(drop=True)
        )
        temp_chunks.append(chunk_agg)

    if not temp_chunks:
        print("Error: No valid timestamped rows found in input file.")
        sys.exit(1)

    print("Concatenating and performing global boundary consolidation...")
    df_all = pd.concat(temp_chunks, ignore_index=True)
    del temp_chunks

    # Second pass consolidation for timestamps split across chunk boundaries
    num_cols = [
        c
        for c in df_all.columns
        if c not in non_num_set and c not in count_set and c != "@timestamp"
    ]
    cat_cols = [
        c
        for c in df_all.columns
        if c in non_num_set and c != "@timestamp"
    ]
    cnt_cols = [c for c in COUNT_COLS if c in df_all.columns]

    global_rules = {col: "mean" for col in num_cols}
    for col in cnt_cols:
        global_rules[col] = "sum"
    for col in cat_cols:
        global_rules[col] = "last"

    df_final = (
        df_all.groupby("@timestamp", as_index=False)
        .agg(global_rules)
        .sort_values("@timestamp", ascending=True)
        .reset_index(drop=True)
    )

    df_final["@timestamp"] = df_final["@timestamp"].dt.strftime("%Y-%m-%dT%H:%M:%S.%fZ")

    print(
        f"Consolidation complete. Raw rows: {total_raw_rows:,} | "
        f"SB packets counted: {total_sb_pkts:,} | "
        f"Final aggregated shape: {df_final.shape}"
    )
    df_final.to_csv(output_file, sep=";", index=False)
    print(f"Aggregated dataset saved to: {output_file}")


def parse_args():
    parser = argparse.ArgumentParser(
        description="Aggregate raw NOS3 Elasticsearch telemetry CSV by timestamp."
    )
    parser.add_argument(
        "--input", default=DEFAULT_INPUT_FILE, help="Raw telemetry CSV path"
    )
    parser.add_argument(
        "--output", default=DEFAULT_OUTPUT_FILE, help="Aggregated CSV output path"
    )
    parser.add_argument(
        "--chunk-size", type=int, default=CHUNK_SIZE, help="Rows per chunk"
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    aggregate_pipeline(args.input, args.output, args.chunk_size)