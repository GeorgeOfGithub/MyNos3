import argparse
import json
import os
import sys
import numpy as np
import pandas as pd

DEFAULT_INPUT_FILE = "nos3_telemetry_aggregated.csv"
DEFAULT_OUTPUT_STANDARDIZED = "features_standardized.csv"
DEFAULT_OUTPUT_SCALER = "scaler_params.json"
DEFAULT_OUTPUT_INVARIANTS = "baseline_invariants.json"

# Rolling window (seconds) to smooth 1 Hz Software Bus packet rates (~2.25 Hz QEMU cadence)
DEFAULT_SB_RATE_WINDOW_SEC = 5

# Categorization based on thesis dual-layer architecture
METADATA_COLS = [
    "@timestamp",
    "timestamp",
    "docker_ts",
    "host_timestamp",
    "sc_timestamp",
    "sim_timestamp",
    "sim_timestamp_unix",
    "obs_time",
    "msg_id",
    "attack_app",
    "tags",
    # Raw 1s packet counts (replaced by smoothed rate features + blackout rule check)
    "sb_pkt_count",
    "sb_eps_hk_count",
    "sb_gnss_hk_count",
]

INVARIANT_RULE_COLS = [
    "eps_power_used_w",
    "eps_power_balance_w",
    "eps_solar_power_w",
    "solar_array_mv",
    "eps_solar_array_enabled",
    "fss_valid",
    "gps_valid",
    "st_valid",
    "spacecraft_mode",
    "in_science_mode",
    "in_denmark_box",
    "sb_blackout_sec",
]

TRUTH_COLS = [
    "gnss_truth_lat",
    "gnss_truth_lon",
    "gnss_truth_alt_m",
    "imu_truth_acc_x",
    "imu_truth_acc_y",
    "imu_truth_acc_z",
    "imu_truth_gyro_x",
    "imu_truth_gyro_y",
    "imu_truth_gyro_z",
]

# Packet count columns produced by 2_aggregate_timestamps.py (summed per 1s, never ffilled)
SB_COUNT_COLS = [
    "sb_pkt_count",
    "sb_eps_hk_count",
    "sb_gnss_hk_count",
]

# Continuous scalar channels using 1s mean (prevents 50/50 flicker during 0x06 packet shadowing)
MEAN_RESAMPLE_COLS = [
    "battery_mv",
]


def wrap_angle_deg(diff_series: pd.Series) -> pd.Series:
    """Wrap longitude differences cleanly into [-180, 180) degrees."""
    return ((diff_series + 180.0) % 360.0) - 180.0


def compute_consecutive_zeros(series: pd.Series) -> pd.Series:
    """Return running count of consecutive seconds where SB packet count == 0."""
    is_zero = (series == 0).astype(np.int32)
    groups = (is_zero == 0).cumsum()
    return is_zero.groupby(groups).cumsum()


def resample_1hz(df: pd.DataFrame) -> pd.DataFrame:
    """Resample aggregated telemetry to 1 Hz aligned with the cFS Scheduler major frame."""
    df = df.set_index("@timestamp")

    count_cols = [c for c in SB_COUNT_COLS if c in df.columns]
    mean_cols = [c for c in MEAN_RESAMPLE_COLS if c in df.columns]
    other_cols = [
        c for c in df.columns if c not in count_cols and c not in mean_cols
    ]

    for col in count_cols + mean_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    parts = []
    if other_cols:
        parts.append(df[other_cols].resample("1s").last().ffill())
    if mean_cols:
        parts.append(df[mean_cols].resample("1s").mean().ffill())
    if count_cols:
        # Packet counts MUST sum per second and fill empty seconds with 0 (never ffill)
        parts.append(df[count_cols].resample("1s").sum().fillna(0.0))

    df_dense = pd.concat(parts, axis=1)
    df_dense = df_dense.dropna(how="all").reset_index()
    return df_dense


def engineer_bus_features(
    df_dense: pd.DataFrame,
    sb_rate_window_sec: int = DEFAULT_SB_RATE_WINDOW_SEC,
    include_cross_layer_diffs: bool = True,
) -> pd.DataFrame:
    """Build FSW Software Bus rate/blackout features and optional cross-layer consistency deltas."""
    # 1. Smoothed Software Bus packet rates (Hz) + blackout duration (rule layer)
    if "sb_pkt_count" in df_dense.columns:
        df_dense["sb_pkt_rate_hz"] = (
            df_dense["sb_pkt_count"]
            .rolling(sb_rate_window_sec, min_periods=1)
            .mean()
        )
        df_dense["sb_blackout_sec"] = compute_consecutive_zeros(df_dense["sb_pkt_count"])

    if "sb_eps_hk_count" in df_dense.columns:
        df_dense["sb_eps_hk_rate_hz"] = (
            df_dense["sb_eps_hk_count"]
            .rolling(sb_rate_window_sec, min_periods=1)
            .mean()
        )

    if "sb_gnss_hk_count" in df_dense.columns:
        df_dense["sb_gnss_hk_rate_hz"] = (
            df_dense["sb_gnss_hk_count"]
            .rolling(sb_rate_window_sec, min_periods=1)
            .mean()
        )

    # 2. Purely FSW-onboard GNSS kinematic rate (catches 0x0C teleport & abrupt jumps)
    if "gnss_lat" in df_dense.columns:
        gnss_lat = pd.to_numeric(df_dense["gnss_lat"], errors="coerce")
        df_dense["gnss_lat_rate_dps"] = gnss_lat.diff().fillna(0.0)
    if "gnss_lon" in df_dense.columns:
        gnss_lon = pd.to_numeric(df_dense["gnss_lon"], errors="coerce")
        df_dense["gnss_lon_rate_dps"] = wrap_angle_deg(gnss_lon.diff()).fillna(0.0)

    # 3. Cross-layer consistency deltas (FSW Software Bus vs. hardware-sim channels)
    #    Prevents subtle 3-deg GNSS drift (0x0E) from being masked by +/-60 deg orbital variance
    if include_cross_layer_diffs:
        if "gnss_lat" in df_dense.columns and "gps_lat" in df_dense.columns:
            df_dense["gnss_bus_gps_lat_diff"] = (
                pd.to_numeric(df_dense["gnss_lat"], errors="coerce")
                - pd.to_numeric(df_dense["gps_lat"], errors="coerce")
            )
        if "gnss_lon" in df_dense.columns and "gps_lon" in df_dense.columns:
            df_dense["gnss_bus_gps_lon_diff"] = wrap_angle_deg(
                pd.to_numeric(df_dense["gnss_lon"], errors="coerce")
                - pd.to_numeric(df_dense["gps_lon"], errors="coerce")
            )
        if "battery_mv" in df_dense.columns and "eps_battery_mv" in df_dense.columns:
            df_dense["eps_bus_sim_mv_diff"] = (
                pd.to_numeric(df_dense["battery_mv"], errors="coerce")
                - pd.to_numeric(df_dense["eps_battery_mv"], errors="coerce")
            )

    return df_dense


def standardize_pipeline(
    input_file: str,
    output_standardized: str,
    output_scaler: str,
    output_invariants: str,
    apply_scaler: str = None,
    include_cross_layer_diffs: bool = True,
    sb_rate_window_sec: int = DEFAULT_SB_RATE_WINDOW_SEC,
):
    if not os.path.exists(input_file):
        print(f"Error: Could not find '{input_file}'.")
        sys.exit(1)

    # In transform mode, lock feature-engineering settings to saved scaler_params.json
    scaler_params = None
    if apply_scaler is not None:
        if not os.path.exists(apply_scaler):
            print(f"Error: Could not find scaler file '{apply_scaler}'.")
            sys.exit(1)
        with open(apply_scaler, "r", encoding="utf-8") as f:
            scaler_params = json.load(f)
        include_cross_layer_diffs = scaler_params.get(
            "include_cross_layer_diffs", include_cross_layer_diffs
        )
        sb_rate_window_sec = scaler_params.get(
            "sb_rate_window_sec", sb_rate_window_sec
        )

    print(f"Loading {input_file}...")
    df = pd.read_csv(input_file, sep=";", decimal=".", low_memory=False)
    print(f"Loaded shape: {df.shape}")

    # 1. Parse timestamp as UTC and sort chronologically
    df["@timestamp"] = pd.to_datetime(df["@timestamp"], utc=True, errors="coerce")
    df = df.dropna(subset=["@timestamp"]).sort_values("@timestamp").reset_index(drop=True)

    # 2. Resample to uniform 1 Hz cadence aligned with cFS Scheduler major frame
    print("Resampling to 1 Hz uniform cadence...")
    df_dense = resample_1hz(df)

    # 3. Engineer Software Bus traffic & FSW consistency features
    df_dense = engineer_bus_features(
        df_dense,
        sb_rate_window_sec=sb_rate_window_sec,
        include_cross_layer_diffs=include_cross_layer_diffs,
    )

    # 4. Select candidate dynamic features
    if scaler_params is not None:
        candidate_features = scaler_params["features"]
        means = np.array(scaler_params["mean"], dtype=np.float64)
        stds = np.array(scaler_params["std"], dtype=np.float64)
        missing_feats = [c for c in candidate_features if c not in df_dense.columns]
        if missing_feats:
            print(f"Error: Missing required scaler features in '{input_file}': {missing_feats}")
            sys.exit(1)
        print(
            f"Transform mode: applying saved scaler '{apply_scaler}' "
            f"({len(candidate_features)} features)."
        )
    else:
        drop_cols = set(METADATA_COLS + INVARIANT_RULE_COLS + TRUTH_COLS)
        candidate_features = [c for c in df_dense.columns if c not in drop_cols]

    # Ensure all candidate features are numeric
    for col in candidate_features:
        df_dense[col] = pd.to_numeric(df_dense[col], errors="coerce")

    # Guard against silently empty columns (e.g., missing fields in ES export)
    all_nan_cols = [c for c in candidate_features if df_dense[c].isna().all()]
    if all_nan_cols:
        if scaler_params is not None:
            print(f"Error: Required scaler features are 100% NaN in '{input_file}': {all_nan_cols}")
            sys.exit(1)
        print(f"[WARN] Dropping 100% empty columns (verify ES export mapping): {all_nan_cols}")
        candidate_features = [c for c in candidate_features if c not in all_nan_cols]

    # Drop early initialization rows before all dynamic sensors published valid values
    rows_before = len(df_dense)
    df_clean = df_dense.dropna(subset=candidate_features).reset_index(drop=True)
    if len(df_clean) == 0:
        print("Error: 0 rows remain after dropna(). Top columns with missing values:")
        print(df_dense[candidate_features].isna().sum().sort_values(ascending=False).head(10))
        sys.exit(1)
    if rows_before != len(df_clean):
        print(f"Trimmed {rows_before - len(df_clean)} startup rows awaiting initial sensor packets.")

    # 5. Fit mode: route zero-variance channels to rule-layer baselines and fit scaler
    if scaler_params is None:
        variances = df_clean[candidate_features].var(ddof=0)
        zero_var_cols = variances[variances == 0].index.tolist()
        if zero_var_cols:
            print(f"Routing zero-variance channels to rule-based baselines: {zero_var_cols}")
            candidate_features = [c for c in candidate_features if c not in zero_var_cols]

        invariants_found = [
            c for c in INVARIANT_RULE_COLS if c in df_clean.columns
        ] + zero_var_cols
        baseline_dict = {}
        for col in dict.fromkeys(invariants_found):
            mode_val = df_clean[col].mode(dropna=True)
            baseline_dict[col] = mode_val.iloc[0] if not mode_val.empty else None

        with open(output_invariants, "w", encoding="utf-8") as f:
            json.dump(baseline_dict, f, indent=4, default=str)
        print(f"Saved {len(baseline_dict)} rule-based baseline values to {output_invariants}")

        X = df_clean[candidate_features].to_numpy(dtype=np.float64)
        means = np.mean(X, axis=0)
        stds = np.std(X, axis=0, ddof=0)
        stds[stds == 0.0] = 1.0

        print(f"Selected {len(candidate_features)} dynamic channels for ML/PCA:")
        for feat, m, s in zip(candidate_features, means, stds):
            print(f"  - {feat:<26} (mean={m:12.4f}, std={s:10.4f})")

        out_scaler = {
            "features": candidate_features,
            "mean": means.tolist(),
            "std": stds.tolist(),
            "sb_rate_window_sec": sb_rate_window_sec,
            "include_cross_layer_diffs": include_cross_layer_diffs,
        }
        with open(output_scaler, "w", encoding="utf-8") as f:
            json.dump(out_scaler, f, indent=4)
        print(f"Saved scaler parameters to {output_scaler}")
    else:
        X = df_clean[candidate_features].to_numpy(dtype=np.float64)

    # 6. Apply Z-score transformation: Z = (X - mu) / sigma
    Z = (X - means) / stds

    # 7. Export standardized dataframe (keeps exact schema expected by downstream PCA script)
    df_std = pd.DataFrame(Z, columns=candidate_features)
    df_std.insert(0, "@timestamp", df_clean["@timestamp"].dt.strftime("%Y-%m-%dT%H:%M:%SZ"))

    if "attack_app" in df_clean.columns:
        df_std["attack_app"] = df_clean["attack_app"].values
    if "tags" in df_clean.columns:
        df_std["tags"] = df_clean["tags"].values

    df_std.to_csv(output_standardized, sep=";", index=False)
    print(f"Standardization complete! Output saved to {output_standardized}")
    print(f"Standardized matrix shape: {df_std.shape}")


def parse_args():
    parser = argparse.ArgumentParser(
        description="Resample aggregated NOS3 telemetry to 1 Hz and Z-score standardize."
    )
    parser.add_argument(
        "--input", default=DEFAULT_INPUT_FILE, help="Aggregated telemetry CSV path"
    )
    parser.add_argument(
        "--output",
        default=DEFAULT_OUTPUT_STANDARDIZED,
        help="Standardized features CSV output path",
    )
    parser.add_argument(
        "--scaler-out",
        default=DEFAULT_OUTPUT_SCALER,
        help="Output JSON path for fitted scaler parameters (fit mode)",
    )
    parser.add_argument(
        "--invariants-out",
        default=DEFAULT_OUTPUT_INVARIANTS,
        help="Output JSON path for rule-layer baseline invariants (fit mode)",
    )
    parser.add_argument(
        "--apply-scaler",
        default=None,
        help="Existing scaler_params.json to apply without refitting (for calibration/attack runs)",
    )
    parser.add_argument(
        "--no-cross-layer-diffs",
        action="store_true",
        help="Disable FSW-vs-sim delta features (gnss_bus_gps_*_diff, eps_bus_sim_mv_diff)",
    )
    parser.add_argument(
        "--sb-rate-window",
        type=int,
        default=DEFAULT_SB_RATE_WINDOW_SEC,
        help="Rolling window (seconds) for smoothing SB packet rates (default: 5)",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    standardize_pipeline(
        input_file=args.input,
        output_standardized=args.output,
        output_scaler=args.scaler_out,
        output_invariants=args.invariants_out,
        apply_scaler=args.apply_scaler,
        include_cross_layer_diffs=not args.no_cross_layer_diffs,
        sb_rate_window_sec=args.sb_rate_window,
    )