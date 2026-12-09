import csv
import json
import sys
import time
import urllib.error
import urllib.request

ES_URL = "http://localhost:9202"
INDEX_NAME = "nos3-telemetry-*"
OUTPUT_CSV = "nos3_telemetry_raw.csv"

# Target extraction count
TARGET_RECORDS = 15_000_000
BATCH_SIZE = 10_000
KEEP_ALIVE = "5m"

# Selected high-value dynamic, baseline, and truth channels
SELECTED_FIELDS = [
    "@timestamp",
    # Dynamic Features (PCA Layer)
    "eps_battery_soc_pct",
    "eps_battery_wh",
    "eps_battery_mv",
    "imu_acc_x",
    "imu_acc_y",
    "imu_acc_z",
    "imu_gyro_x",
    "imu_gyro_y",
    "imu_gyro_z",
    "rw0_momentum",
    "rw1_momentum",
    "rw2_momentum",
    "rw_momentum",
    "gps_lat",
    "gps_lon",
    "gps_alt",
    "gps_ecef_x",
    "gps_ecef_y",
    "gps_ecef_z",
    "elevation_deg",
    "slant_range_km",
    "doppler_hz",
    "fss_alpha",
    "fss_beta",
    "st_q0",
    "st_q1",
    "st_q2",
    "st_q3",
    "mag_x",
    "mag_y",
    "mag_z",
    "CPU_PCT",
    "TOTAL_CPU_PCT",
    # Invariant Operational Baselines (Rule Checks)
    "eps_power_used_w",
    "eps_power_balance_w",
    "eps_solar_power_w",
    "solar_array_mv",
    "eps_solar_array_enabled",
    "fss_valid",
    "gps_valid",
    "st_valid",
    "gnss_pdop",
    "spacecraft_mode",
    "in_science_mode",
    "in_denmark_box",
    # Simulation Truth & Ground-Truth Labels
    "gnss_truth_lat",
    "gnss_truth_lon",
    "gnss_truth_alt_m",
    "imu_truth_acc_x",
    "imu_truth_acc_y",
    "imu_truth_acc_z",
    "imu_truth_gyro_x",
    "imu_truth_gyro_y",
    "imu_truth_gyro_z",
    "attack_app",
    "tags",
]


def send_es_request(url, method="GET", body=None):
    headers = {"Content-Type": "application/json"}
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(
        url, data=data, headers=headers, method=method
    )
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=90) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError) as e:
            time.sleep(2**attempt)
            if attempt == 4:
                raise e


def open_pit():
    url = f"{ES_URL}/{INDEX_NAME}/_pit?keep_alive={KEEP_ALIVE}"
    res = send_es_request(url, method="POST")
    return res["id"]


def close_pit(pit_id):
    url = f"{ES_URL}/_pit"
    body = {"id": pit_id}
    try:
        send_es_request(url, method="DELETE", body=body)
    except Exception:
        pass


def export_telemetry():
    print(f"Connecting to Elasticsearch at {ES_URL}...")
    try:
        pit_id = open_pit()
    except Exception as e:
        print(f"Failed to open PIT context: {e}")
        sys.exit(1)

    print(f"Opened Point-in-Time (PIT) context: {pit_id[:16]}...")
    print(
        f"Exporting up to {TARGET_RECORDS:,} documents into '{OUTPUT_CSV}'..."
    )

    total_exported = 0
    search_after = None
    start_time = time.time()

    with open(
        OUTPUT_CSV, mode="w", newline="", encoding="utf-8"
    ) as csv_file:
        writer = csv.writer(csv_file, delimiter=";")
        writer.writerow(SELECTED_FIELDS)

        try:
            while total_exported < TARGET_RECORDS:
                query_size = min(BATCH_SIZE, TARGET_RECORDS - total_exported)
                query_body = {
                    "size": query_size,
                    "_source": SELECTED_FIELDS,
                    "pit": {"id": pit_id, "keep_alive": KEEP_ALIVE},
                    "sort": [
                        {"@timestamp": {"order": "desc"}},
                        {"_shard_doc": {"order": "desc"}},
                    ],
                    "track_total_hits": False,
                }
                if search_after:
                    query_body["search_after"] = search_after

                res = send_es_request(
                    f"{ES_URL}/_search", method="POST", body=query_body
                )

                # Keep PIT refreshed with updated ID if returned
                if "pit_id" in res:
                    pit_id = res["pit_id"]

                hits = res.get("hits", {}).get("hits", [])
                if not hits:
                    print(
                        f"\nNo more documents available. Exported {total_exported:,} records."
                    )
                    break

                rows = []
                for hit in hits:
                    source = hit.get("_source", {})
                    row = []
                    for f in SELECTED_FIELDS:
                        val = source.get(f, "")
                        if val is None:
                            val = ""
                        elif isinstance(val, list):
                            val = ",".join(map(str, val))
                        row.append(val)
                    rows.append(row)

                writer.writerows(rows)
                total_exported += len(hits)
                search_after = hits[-1]["sort"]

                # Progress tracking
                elapsed = time.time() - start_time
                rate = total_exported / elapsed if elapsed > 0 else 0
                sys.stdout.write(
                    f"\rStreamed: {total_exported:,} / {TARGET_RECORDS:,} rows | "
                    f"Rate: {rate:,.0f} rows/s | Elapsed: {elapsed/60:.1f}m"
                )
                sys.stdout.flush()

        finally:
            print("\nClosing PIT context...")
            close_pit(pit_id)

    print(f"Export finished! Output saved to: {OUTPUT_CSV}")


if __name__ == "__main__":
    export_telemetry()