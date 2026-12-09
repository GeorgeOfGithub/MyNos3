import argparse
import csv
from datetime import datetime, timezone
import http.client
import json
import multiprocessing as mp
import os
import shutil
import sys
import tempfile
import time
from urllib.parse import urlencode, urlparse

# Optional fast JSON decoder (falls back seamlessly to stdlib json)
try:
    import orjson

    def json_loads(raw_bytes):
        return orjson.loads(raw_bytes)

    def json_dumps(obj):
        return orjson.dumps(obj)
except ImportError:
    def json_loads(raw_bytes):
        return json.loads(raw_bytes.decode("utf-8"))

    def json_dumps(obj):
        return json.dumps(obj, separators=(",", ":")).encode("utf-8")


ES_URL = "http://localhost:9202"
INDEX_NAME = "nos3-telemetry-*"
DEFAULT_OUTPUT_CSV = "nos3_telemetry_raw.csv"

# Default target extraction timeframe (override via --start / --end)
DEFAULT_START_TIME = "2026-11-22T11:50:00Z"
DEFAULT_END_TIME = "2026-11-22T11:53:06Z"
BATCH_SIZE = 10_000
KEEP_ALIVE = "5m"
DEFAULT_WORKERS = min(6, max(2, (os.cpu_count() or 4)))

# Selected high-value dynamic, FSW-bus, baseline, and truth channels (86 fields)
SELECTED_FIELDS = [
    "@timestamp",
    # Software Bus Stream Metadata (pkt rate / blackout / shadowing)
    "obs_time",
    "msg_id",
    # FSW Software Bus Decoded Channels (targeted by 0x06, 0x0C, 0x0E)
    "battery_mv",
    "gnss_lat",
    "gnss_lon",
    # Dynamic Features (Simulator + FSW)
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
    "gnss_hdop",                
    "gnss_vdop",                
    "gnss_num_sats_total",      
    "gnss_num_sats_gps",        
    "gnss_num_sats_glonass",    
    "gnss_num_sats_galileo",    
    "gnss_num_sats_beidou",     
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
    "TOTAL_CPU_PCT",            # Optional: remove or drop in 3_standardize.py if WSL2 jitter causes FPs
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
    "rw0_enabled",              
    "rw1_enabled",              
    "rw2_enabled",              
    "mgr_mode_num",             
    "link_state_code",          
    "gnss_solution_type_code",  
    "lc_state",                 
    "num_rts_active",           
    "NUM_PIDS",                 
    "cmd_err_count",            
    "hs_resets_performed",      
    "packets_dropped",          
    "rw0_dev_err_count",        
    "rw1_dev_err_count",        
    "rw2_dev_err_count",        
    "rw_cmd_err_count",         
    "sb_gap_size",              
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

KEY_NEW_FIELDS = ["obs_time", "msg_id", "battery_mv", "gnss_lat", "gnss_lon"]


class ESClient:
    """Persistent HTTP/1.1 Keep-Alive client for Elasticsearch (stdlib only)."""

    def __init__(self, base_url: str, timeout: int = 90):
        parsed = urlparse(base_url)
        self.scheme = parsed.scheme or "http"
        self.host = parsed.hostname or "localhost"
        self.port = parsed.port or (443 if self.scheme == "https" else 80)
        self.timeout = timeout
        self.conn = None

    def _connect(self):
        if self.conn is not None:
            try:
                self.conn.close()
            except Exception:
                pass
        if self.scheme == "https":
            self.conn = http.client.HTTPSConnection(
                self.host, self.port, timeout=self.timeout
            )
        else:
            self.conn = http.client.HTTPConnection(
                self.host, self.port, timeout=self.timeout
            )

    def request(self, method: str, path: str, body=None):
        payload = json_dumps(body) if body is not None else None
        headers = {
            "Content-Type": "application/json",
            "Connection": "keep-alive",
        }
        for attempt in range(5):
            try:
                if self.conn is None:
                    self._connect()
                self.conn.request(method, path, body=payload, headers=headers)
                resp = self.conn.getresponse()
                raw = resp.read()
                if resp.status >= 400:
                    msg = raw.decode("utf-8", errors="replace")[:500]
                    raise RuntimeError(f"HTTP {resp.status} on {method} {path}: {msg}")
                return json_loads(raw) if raw else {}
            except Exception as e:
                self._connect()
                if attempt == 4:
                    raise e
                time.sleep(min(8, 2**attempt))

    def close(self):
        if self.conn is not None:
            try:
                self.conn.close()
            except Exception:
                pass
            self.conn = None


def parse_iso_utc(ts_str: str) -> datetime:
    s = ts_str.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    dt = datetime.fromisoformat(s)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def format_iso_ms(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def build_time_windows(start_iso: str, end_iso: str, n_windows: int):
    """Split [start_iso, end_iso] into exact non-overlapping sub-windows."""
    t0 = parse_iso_utc(start_iso)
    t1 = parse_iso_utc(end_iso)
    if t1 <= t0:
        raise ValueError(f"END_TIME ({end_iso}) must be after START_TIME ({start_iso}).")

    total_sec = (t1 - t0).total_seconds()
    n_windows = max(1, min(n_windows, max(1, int(total_sec))))

    bounds = [format_iso_ms(t0)]
    for i in range(1, n_windows):
        bounds.append(format_iso_ms(t0 + (t1 - t0) * (i / n_windows)))
    bounds.append(format_iso_ms(t1))

    return [
        (i, bounds[i], bounds[i + 1], i == n_windows - 1)
        for i in range(n_windows)
    ]


def flatten_mapping_properties(props, prefix=""):
    fields = set()
    for key, val in props.items():
        full = f"{prefix}.{key}" if prefix else key
        if isinstance(val, dict) and "properties" in val:
            fields.update(flatten_mapping_properties(val["properties"], full))
        else:
            fields.add(full)
    return fields


def verify_index_mapping(client: ESClient, start_time_utc: str, end_time_utc: str):
    """Verify SELECTED_FIELDS exist in ES mapping and check doc counts for new fields."""
    try:
        res = client.request("GET", f"/{INDEX_NAME}/_mapping")
    except Exception as e:
        print(f"[WARN] Could not fetch ES mapping for verification: {e}")
        return None

    mapped = set()
    for idx_data in res.values():
        props = idx_data.get("mappings", {}).get("properties", {})
        mapped.update(flatten_mapping_properties(props))

    missing = [f for f in SELECTED_FIELDS if f not in mapped]
    print(
        f"Mapping check: {len(SELECTED_FIELDS) - len(missing)}/{len(SELECTED_FIELDS)} "
        f"selected fields present in '{INDEX_NAME}'."
    )
    if missing:
        print(f"[WARN] Fields NOT found in current ES mapping: {missing}")

    total_docs = None
    try:
        cnt_res = client.request(
            "POST",
            f"/{INDEX_NAME}/_count",
            body={"query": {"range": {"@timestamp": {"gte": start_time_utc, "lte": end_time_utc}}}},
        )
        total_docs = int(cnt_res["count"])
        print(f"Total documents in [{start_time_utc} -> {end_time_utc}]: {total_docs:,}")
    except Exception as e:
        print(f"[WARN] Could not count total documents: {e}")

    print("Checking non-empty doc counts for new FSW/SB fields:")
    for field in KEY_NEW_FIELDS:
        body = {
            "query": {
                "bool": {
                    "filter": [
                        {"range": {"@timestamp": {"gte": start_time_utc, "lte": end_time_utc}}},
                        {"exists": {"field": field}},
                    ]
                }
            }
        }
        try:
            cnt = client.request("POST", f"/{INDEX_NAME}/_count", body=body)["count"]
            print(f"  - {field:<14}: {cnt:>12,} docs")
        except Exception as e:
            print(f"  - {field:<14}: [count failed: {e}]")

    return total_docs


def worker_export_window(args):
    """Run in a dedicated CPU process: stream one time window with PIT + _shard_doc order."""
    (
        worker_id,
        w_start,
        w_end,
        is_last,
        part_path,
        es_url,
        index_name,
        batch_size,
        progress_queue,
    ) = args

    client = ESClient(es_url)
    pit_id = None
    exported = 0
    fields = SELECTED_FIELDS
    # Strip unused ES response metadata to cut JSON bandwidth & parse CPU
    search_path = "/_search?" + urlencode(
        {"filter_path": "pit_id,hits.hits._source,hits.hits.sort"}
    )

    time_filter = {"gte": w_start, "lte": w_end} if is_last else {"gte": w_start, "lt": w_end}

    try:
        pit_res = client.request("POST", f"/{index_name}/_pit?keep_alive={KEEP_ALIVE}")
        pit_id = pit_res["id"]

        search_after = None
        with open(
            part_path, mode="w", newline="", encoding="utf-8", buffering=4 * 1024 * 1024
        ) as f_out:
            writer = csv.writer(f_out, delimiter=";", lineterminator="\n")

            while True:
                query_body = {
                    "size": batch_size,
                    "query": {"range": {"@timestamp": time_filter}},
                    "_source": fields,
                    "pit": {"id": pit_id, "keep_alive": KEEP_ALIVE},
                    # Native Lucene doc-ID scan: zero sort overhead across shards/indices
                    "sort": [{"_shard_doc": "asc"}],
                    "track_total_hits": False,
                }
                if search_after is not None:
                    query_body["search_after"] = search_after

                res = client.request("POST", search_path, body=query_body)
                if "pit_id" in res:
                    pit_id = res["pit_id"]

                hits = res.get("hits", {}).get("hits", [])
                if not hits:
                    break

                rows = []
                append_row = rows.append
                for hit in hits:
                    src = hit.get("_source")
                    if not src:
                        continue
                    get = src.get
                    row = []
                    append_col = row.append
                    for col in fields:
                        val = get(col)
                        if val is None:
                            append_col("")
                        elif type(val) is list:
                            append_col(",".join(map(str, val)))
                        else:
                            append_col(val)
                    append_row(row)

                writer.writerows(rows)
                n_hits = len(hits)
                exported += n_hits
                search_after = hits[-1]["sort"]
                progress_queue.put(n_hits)

    finally:
        if pit_id is not None:
            try:
                client.request("DELETE", "/_pit", body={"id": pit_id})
            except Exception:
                pass
        client.close()

    return worker_id, exported, part_path


def export_telemetry(
    start_time_utc: str,
    end_time_utc: str,
    output_csv: str,
    workers: int,
    batch_size: int,
    check_only: bool = False,
):
    print(f"Connecting to Elasticsearch at {ES_URL}...")
    client = ESClient(ES_URL)
    try:
        total_docs = verify_index_mapping(client, start_time_utc, end_time_utc)
    finally:
        client.close()

    if check_only:
        return

    if total_docs == 0:
        print("0 documents matched the requested timeframe. Skipping export.")
        return

    windows = build_time_windows(start_time_utc, end_time_utc, workers)
    actual_workers = len(windows)
    print(
        f"Exporting {len(SELECTED_FIELDS)} fields from {start_time_utc} to {end_time_utc} "
        f"using {actual_workers} parallel processes (batch={batch_size:,})..."
    )

    out_dir = os.path.dirname(os.path.abspath(output_csv)) or "."
    tmp_dir = tempfile.mkdtemp(prefix=".nos3_export_parts_", dir=out_dir)
    wall_start = time.time()

    try:
        manager = mp.Manager()
        progress_queue = manager.Queue()

        tasks = []
        part_files = []
        for idx, w_start, w_end, is_last in windows:
            part_path = os.path.join(tmp_dir, f"part_{idx:03d}.csv")
            part_files.append(part_path)
            tasks.append(
                (
                    idx,
                    w_start,
                    w_end,
                    is_last,
                    part_path,
                    ES_URL,
                    INDEX_NAME,
                    batch_size,
                    progress_queue,
                )
            )

        total_exported = 0
        with mp.Pool(processes=actual_workers) as pool:
            async_res = pool.map_async(worker_export_window, tasks)

            while not async_res.ready():
                drained = 0
                while True:
                    try:
                        drained += progress_queue.get_nowait()
                    except Exception:
                        break
                if drained:
                    total_exported += drained
                    elapsed = time.time() - wall_start
                    rate = total_exported / elapsed if elapsed > 0 else 0
                    if total_docs:
                        pct = min(100.0, 100.0 * total_exported / total_docs)
                        eta_s = max(0.0, (total_docs - total_exported) / rate) if rate > 0 else 0.0
                        sys.stdout.write(
                            f"\rStreamed: {total_exported:,} / {total_docs:,} ({pct:5.1f}%) | "
                            f"Rate: {rate:,.0f} rows/s | Elapsed: {elapsed/60:.1f}m | ETA: {eta_s/60:.1f}m   "
                        )
                    else:
                        sys.stdout.write(
                            f"\rStreamed: {total_exported:,} rows | "
                            f"Rate: {rate:,.0f} rows/s | Elapsed: {elapsed/60:.1f}m   "
                        )
                    sys.stdout.flush()
                time.sleep(0.15)

            results = async_res.get()
            total_exported = sum(r[1] for r in results)

        elapsed = time.time() - wall_start
        rate = total_exported / elapsed if elapsed > 0 else 0
        print(
            f"\nAll {actual_workers} workers finished: {total_exported:,} rows "
            f"in {elapsed:.1f}s ({rate:,.0f} rows/s)."
        )

        # Fast binary merge of temporary CSV parts into final output file
        print(f"Merging {len(part_files)} partition files into '{output_csv}'...")
        merge_start = time.time()
        with open(output_csv, mode="wb", buffering=8 * 1024 * 1024) as f_dst:
            header_line = (";".join(SELECTED_FIELDS) + "\n").encode("utf-8")
            f_dst.write(header_line)
            for part_path in part_files:
                if os.path.exists(part_path):
                    with open(part_path, mode="rb") as f_src:
                        shutil.copyfileobj(f_src, f_dst, length=8 * 1024 * 1024)

        merge_elapsed = time.time() - merge_start
        total_elapsed = time.time() - wall_start
        print(
            f"Export finished! Output saved to: {output_csv} "
            f"(merge: {merge_elapsed:.1f}s, total: {total_elapsed/60:.1f}m)"
        )
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def parse_args():
    parser = argparse.ArgumentParser(
        description="High-speed parallel NOS3 telemetry exporter from Elasticsearch to CSV."
    )
    parser.add_argument(
        "--start", default=DEFAULT_START_TIME, help="UTC start time (ISO-8601)"
    )
    parser.add_argument(
        "--end", default=DEFAULT_END_TIME, help="UTC end time (ISO-8601)"
    )
    parser.add_argument(
        "--output", default=DEFAULT_OUTPUT_CSV, help="Output CSV filename"
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=DEFAULT_WORKERS,
        help=f"Number of parallel worker processes (default: {DEFAULT_WORKERS})",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=BATCH_SIZE,
        help=f"Documents per ES search request (default: {BATCH_SIZE}, ES default cap is 10000)",
    )
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="Only verify Elasticsearch field mappings and doc counts, then exit",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    export_telemetry(
        start_time_utc=args.start,
        end_time_utc=args.end,
        output_csv=args.output,
        workers=args.workers,
        batch_size=args.batch_size,
        check_only=args.check_only,
    )