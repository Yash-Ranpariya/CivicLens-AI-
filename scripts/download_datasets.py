"""Automated, resumable dataset downloader for CivicLens AI.

Supports:
- Resuming interrupted HTTP downloads via Range requests (.part files)
- Skipping already-complete verified files
- Size and MD5 checksum verification
- Structured logging to data/metadata/download_log.json
- Graceful handling of unavailable URLs and explicit auth prompts
"""

from __future__ import annotations

import argparse
import getpass
import json
import os
import shutil
import sys
import time
import zlib
from pathlib import Path
from typing import Any

import pandas as pd
import requests
from dotenv import load_dotenv
from requests.adapters import HTTPAdapter
from tqdm import tqdm
from urllib3.util.retry import Retry

from common import (
    METADATA_DIR,
    PROJECT_ROOT,
    RAW_DIR,
    DOWNLOAD_LOG_FILE,
    file_hash,
    format_bytes,
    load_sources,
    read_json,
    utc_now_iso,
    write_json,
)

DEFAULT_RDD_COUNTRIES = [
    "India",
    "Japan",
    "United_States",
    "Czech",
    "China_MotorBike",
    "China_Drone",
]

NYC_COMPLAINT_TYPES = [
    "Street Condition",
    "Sidewalk Condition",
    "Street Light Condition",
    "Traffic Signal Condition",
    "Dirty Condition",
    "Illegal Dumping",
    "UNSANITARY CONDITION",
    "Water System",
    "WATER LEAK",
    "Sewer",
    "Damaged Tree",
    "Missed Collection",
]

USER_AGENT = "CivicLens-AI-DatasetDownloader/1.0"


def build_session() -> requests.Session:
    """Create a requests Session with automatic retries and backoff."""
    session = requests.Session()
    retry = Retry(
        total=4,
        backoff_factor=2.0,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("HEAD", "GET"),
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    session.headers.update({"User-Agent": USER_AGENT})
    return session


SESSION = build_session()


def record_dataset_log(
    log_data: dict[str, Any],
    dataset_key: str,
    entry: dict[str, Any],
) -> None:
    """Append dataset attempt to log_data and persist immediately."""
    entry["timestamp_utc"] = utc_now_iso()
    log_data.setdefault("datasets", {})[dataset_key] = entry
    write_json(DOWNLOAD_LOG_FILE, log_data)


def resumable_download(
    url: str,
    dest_path: Path,
    expected_size: int | None = None,
    expected_md5: str | None = None,
    timeout: tuple[int, int] = (20, 120),
) -> dict[str, Any]:
    """Download a file with HTTP Range resume, size validation, and MD5 verification."""
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    part_path = dest_path.with_suffix(dest_path.suffix + ".part")

    # Skip if complete verified file already exists
    if dest_path.exists():
        actual_size = dest_path.stat().st_size
        size_ok = expected_size is None or actual_size == expected_size
        md5_ok = True
        actual_md5 = None
        if size_ok and expected_md5:
            actual_md5 = file_hash(dest_path, "md5")
            md5_ok = actual_md5.lower() == expected_md5.lower()
        if size_ok and md5_ok:
            return {
                "status": "skipped_existing",
                "url": url,
                "path": str(dest_path.relative_to(PROJECT_ROOT)),
                "bytes": actual_size,
                "md5": actual_md5 or expected_md5,
                "checksum_verified": bool(expected_md5),
            }
        # Incomplete or corrupt existing file -> remove and re-download
        dest_path.unlink()

    last_err: Exception | None = None
    for attempt in range(1, 4):
        try:
            existing_bytes = part_path.stat().st_size if part_path.exists() else 0
            headers = {"User-Agent": USER_AGENT}
            if existing_bytes > 0:
                headers["Range"] = f"bytes={existing_bytes}-"

            with SESSION.get(
                url, headers=headers, stream=True, timeout=timeout, allow_redirects=True
            ) as resp:
                if resp.status_code == 416 and expected_size and existing_bytes == expected_size:
                    part_path.replace(dest_path)
                    actual_md5 = file_hash(dest_path, "md5") if expected_md5 else None
                    if expected_md5 and actual_md5.lower() != expected_md5.lower():
                        dest_path.unlink()
                        raise ValueError(
                            f"MD5 mismatch after 416 resume: expected {expected_md5}, got {actual_md5}"
                        )
                    return {
                        "status": "success",
                        "resumed_from_bytes": existing_bytes,
                        "url": url,
                        "path": str(dest_path.relative_to(PROJECT_ROOT)),
                        "bytes": existing_bytes,
                        "md5": actual_md5,
                        "checksum_verified": bool(expected_md5),
                    }

                if resp.status_code >= 400:
                    raise requests.HTTPError(
                        f"HTTP {resp.status_code} for {url}", response=resp
                    )

                is_resumed = resp.status_code == 206 and existing_bytes > 0
                mode = "ab" if is_resumed else "wb"
                if not is_resumed and part_path.exists():
                    existing_bytes = 0

                content_len = resp.headers.get("Content-Length")
                total_bytes = (
                    existing_bytes + int(content_len)
                    if content_len and content_len.isdigit()
                    else expected_size
                )

                desc = dest_path.name
                with (
                    part_path.open(mode) as f,
                    tqdm(
                        total=total_bytes,
                        initial=existing_bytes,
                        unit="B",
                        unit_scale=True,
                        unit_divisor=1024,
                        desc=desc,
                    ) as pbar,
                ):
                    for chunk in resp.iter_content(chunk_size=1024 * 1024):
                        if chunk:
                            f.write(chunk)
                            pbar.update(len(chunk))
            last_err = None
            break
        except (requests.Timeout, requests.ConnectionError, requests.exceptions.ChunkedEncodingError) as exc:
            last_err = exc
            if attempt < 3:
                wait_s = attempt * 3
                print(f"  [retry {attempt}/3] {dest_path.name}: {exc} (waiting {wait_s}s)")
                time.sleep(wait_s)
    if last_err is not None:
        raise last_err

    actual_size = part_path.stat().st_size
    if expected_size is not None and actual_size != expected_size:
        raise ValueError(
            f"Size mismatch for {dest_path.name}: expected {expected_size}, got {actual_size}"
        )

    actual_md5 = file_hash(part_path, "md5")
    if expected_md5 and actual_md5.lower() != expected_md5.lower():
        part_path.unlink()
        raise ValueError(
            f"MD5 mismatch for {dest_path.name}: expected {expected_md5}, got {actual_md5}"
        )

    part_path.replace(dest_path)
    return {
        "status": "success",
        "resumed_from_bytes": existing_bytes,
        "url": url,
        "path": str(dest_path.relative_to(PROJECT_ROOT)),
        "bytes": actual_size,
        "md5": actual_md5,
        "checksum_verified": bool(expected_md5),
    }


def crc32_file(path: Path) -> int:
    """Compute CRC32 checksum of a local file."""
    crc = 0
    with path.open("rb") as f:
        while chunk := f.read(1024 * 1024):
            crc = zlib.crc32(chunk, crc)
    return crc & 0xFFFFFFFF


def download_rdd2022_subset_remotezip(
    figshare_url: str,
    dest_dir: Path,
    countries: list[str],
) -> dict[str, Any]:
    """Selectively fetch specified RDD2022 country ZIPs via HTTP Range requests."""
    from remotezip import RemoteZip

    dest_dir.mkdir(parents=True, exist_ok=True)
    target_names = {f"RDD2022/{c}.zip" for c in countries}
    downloaded_zips: list[str] = []
    skipped_zips: list[str] = []
    total_bytes = 0

    with RemoteZip(figshare_url, session=SESSION) as rz:
        members = [
            info
            for info in rz.infolist()
            if not info.is_dir() and info.filename in target_names
        ]
        if not members:
            raise RuntimeError(f"No country archives matched {countries} in remote ZIP")

        for info in members:
            target_path = dest_dir / info.filename
            part_path = target_path.with_suffix(".zip.part")
            target_path.parent.mkdir(parents=True, exist_ok=True)

            if (
                target_path.exists()
                and target_path.stat().st_size == info.file_size
                and crc32_file(target_path) == (info.CRC & 0xFFFFFFFF)
            ):
                skipped_zips.append(info.filename)
                total_bytes += info.file_size
                continue

            with (
                rz.open(info) as src,
                part_path.open("wb") as dst,
                tqdm(
                    total=info.file_size,
                    unit="B",
                    unit_scale=True,
                    unit_divisor=1024,
                    desc=Path(info.filename).name,
                ) as pbar,
            ):
                while chunk := src.read(1024 * 1024):
                    dst.write(chunk)
                    pbar.update(len(chunk))

            if part_path.stat().st_size != info.file_size:
                raise ValueError(
                    f"Size mismatch for {info.filename}: expected {info.file_size}, got {part_path.stat().st_size}"
                )
            if crc32_file(part_path) != (info.CRC & 0xFFFFFFFF):
                part_path.unlink()
                raise ValueError(f"CRC32 verification failed for {info.filename}")

            part_path.replace(target_path)
            downloaded_zips.append(info.filename)
            total_bytes += info.file_size

    return {
        "status": "partial_subset",
        "url": figshare_url,
        "countries": countries,
        "excluded_countries": ["Norway (10.61 GB excluded due to disk constraint)"],
        "downloaded_country_zips": downloaded_zips,
        "skipped_existing_country_zips": skipped_zips,
        "checksum_verified": True,
        "bytes": total_bytes,
    }


def download_road_damage(
    sources: dict[str, Any],
    rdd_mode: str,
    rdd_countries: list[str],
) -> dict[str, Any]:
    """Attempt primary S3 RDD2022 URL, then fall back to official Figshare release."""
    cfg = sources["road_damage"]
    raw_dir = RAW_DIR / "road_damage"
    raw_dir.mkdir(parents=True, exist_ok=True)

    primary_url = cfg["primary_url"]
    primary_error: str | None = None

    # Always test the primary URL explicitly so unavailable links are logged
    try:
        probe = SESSION.get(
            primary_url,
            headers={"Range": "bytes=0-15"},
            timeout=(15, 30),
        )
        if probe.status_code in (200, 206):
            res = resumable_download(
                primary_url,
                raw_dir / "RDD2022.zip",
            )
            res["primary_url_status"] = probe.status_code
            return res
        primary_error = f"HTTP {probe.status_code} ({probe.reason}) at {primary_url}"
    except Exception as exc:
        primary_error = f"{type(exc).__name__}: {exc}"

    print(f"[road_damage] Primary S3 URL unavailable: {primary_error}")
    print(f"[road_damage] Using official sekilab/RoadDamageDetector Figshare release: {cfg['official_figshare_article']}")

    # Fetch official Figshare metadata files (tiny)
    fig_api = SESSION.get(cfg["official_figshare_api"], timeout=(15, 60))
    fig_api.raise_for_status()
    fig_data = fig_api.json()
    for f_info in fig_data.get("files", []):
        if f_info["name"] in ("Directory_Structure_CRDDC_RDD2022.txt", "label_map.pbtxt"):
            resumable_download(
                f_info["download_url"],
                raw_dir / f_info["name"],
                expected_size=f_info["size"],
                expected_md5=f_info.get("computed_md5"),
            )

    fig_url = cfg["official_figshare_download_url"]
    expected_size = cfg["expected_size_bytes"]
    expected_md5 = cfg["expected_md5"]
    free_bytes = shutil.disk_usage(raw_dir).free
    needed_full_bytes = int(expected_size * 2.1)  # archive + extraction

    if rdd_mode == "full":
        if free_bytes < expected_size + 512 * 1024 * 1024:
            return {
                "status": "failed",
                "primary_url": primary_url,
                "primary_error": primary_error,
                "fallback_url": fig_url,
                "error": (
                    f"Insufficient disk space for full RDD2022 archive: "
                    f"free={format_bytes(free_bytes)}, archive={format_bytes(expected_size)}, "
                    f"recommended_with_extract={format_bytes(needed_full_bytes)}"
                ),
            }
        res = resumable_download(
            fig_url,
            raw_dir / "RDD2022_released_through_CRDDC2022.zip",
            expected_size=expected_size,
            expected_md5=expected_md5,
        )
        res["primary_url"] = primary_url
        res["primary_error"] = primary_error
        return res

    if rdd_mode == "auto" and free_bytes >= needed_full_bytes:
        res = resumable_download(
            fig_url,
            raw_dir / "RDD2022_released_through_CRDDC2022.zip",
            expected_size=expected_size,
            expected_md5=expected_md5,
        )
        res["primary_url"] = primary_url
        res["primary_error"] = primary_error
        return res

    # Auto fallback to country subset when free space < 28 GB, or explicit subset mode
    print(
        f"[road_damage] Free space is {format_bytes(free_bytes)} "
        f"(full archive + extraction requires ~{format_bytes(needed_full_bytes)}). "
        f"Downloading official RDD2022 subset via HTTP Range for countries: {rdd_countries}"
    )
    res = download_rdd2022_subset_remotezip(fig_url, raw_dir, rdd_countries)
    res["primary_url"] = primary_url
    res["primary_error"] = primary_error
    res["note"] = (
        f"Downloaded official Figshare subset ({', '.join(rdd_countries)}) due to local disk constraint "
        f"({format_bytes(free_bytes)} free). Run with --rdd-mode full if you free >= 28 GB."
    )
    return res


def download_garbage(sources: dict[str, Any]) -> dict[str, Any]:
    """Download TACO dataset from Zenodo record 3587843 with MD5 verification."""
    cfg = sources["garbage"]
    raw_dir = RAW_DIR / "garbage"
    raw_dir.mkdir(parents=True, exist_ok=True)

    # Query Zenodo API for canonical file size & MD5
    resp = SESSION.get(cfg["zenodo_api_url"], timeout=(20, 90))
    resp.raise_for_status()
    record = resp.json()
    files = record.get("files", [])
    if not files:
        raise RuntimeError(f"No files found in Zenodo record {cfg['zenodo_api_url']}")

    taco_file = files[0]
    dl_url = taco_file["links"]["self"]
    expected_size = taco_file["size"]
    checksum_str = taco_file.get("checksum", "")
    expected_md5 = checksum_str.split("md5:")[-1] if checksum_str.startswith("md5:") else None

    result = resumable_download(
        dl_url,
        raw_dir / taco_file["key"],
        expected_size=expected_size,
        expected_md5=expected_md5,
    )
    result["zenodo_record"] = cfg["zenodo_record_url"]
    return result


def download_water_leakage(
    sources: dict[str, Any],
    api_key: str | None,
) -> dict[str, Any]:
    """Download Water Leakage Detection dataset via official Roboflow SDK."""
    cfg = sources["water_leakage"]
    raw_dir = RAW_DIR / "water_leakage"
    raw_dir.mkdir(parents=True, exist_ok=True)

    # Check if already downloaded cleanly
    existing_yaml = raw_dir / "data.yaml"
    if existing_yaml.exists() and (raw_dir / "train").exists():
        return {
            "status": "skipped_existing",
            "url": cfg["source_url"],
            "path": str(raw_dir.relative_to(PROJECT_ROOT)),
            "note": "Existing Roboflow YOLOv8 export found",
        }

    key = api_key or os.getenv("ROBOFLOW_API_KEY", "").strip()
    if not key and sys.stdin.isatty():
        print(
            "\n[water_leakage] Roboflow authentication is required for "
            f"{cfg['source_url']}."
        )
        key = getpass.getpass("Enter your Roboflow API key (leave empty to skip): ").strip()

    if not key:
        return {
            "status": "auth_required",
            "url": cfg["source_url"],
            "error": (
                "Roboflow API key required. Set ROBOFLOW_API_KEY in environment/.env "
                "or pass --roboflow-api-key. Never invent credentials."
            ),
        }

    from roboflow import Roboflow

    rf = Roboflow(api_key=key)
    project = rf.workspace(cfg["workspace"]).project(cfg["project"])
    version = project.version(cfg["version"])
    dataset = version.download(cfg["export_format"], location=str(raw_dir), overwrite=True)

    return {
        "status": "success",
        "url": cfg["source_url"],
        "export_format": cfg["export_format"],
        "path": str(Path(dataset.location).relative_to(PROJECT_ROOT)),
    }


def download_complaints(
    sources: dict[str, Any],
    total_limit: int,
    app_token: str | None,
) -> dict[str, Any]:
    """Download a stratified, manageable sample of NYC 311 civic complaints via Socrata API."""
    cfg = sources["complaints"]
    raw_dir = RAW_DIR / "complaints"
    raw_dir.mkdir(parents=True, exist_ok=True)

    json_path = raw_dir / "nyc_311_raw.json"
    csv_path = raw_dir / "nyc_311_raw.csv"
    manifest_path = raw_dir / "nyc_311_manifest.json"

    if json_path.exists() and csv_path.exists() and manifest_path.exists():
        manifest = read_json(manifest_path, {})
        if manifest.get("record_count", 0) >= min(total_limit, 1000):
            return {
                "status": "skipped_existing",
                "url": cfg["api_endpoint"],
                "path": str(json_path.relative_to(PROJECT_ROOT)),
                "records": manifest["record_count"],
                "bytes": json_path.stat().st_size + csv_path.stat().st_size,
            }

    token = app_token or os.getenv("NYC_APP_TOKEN", "").strip()
    headers = {"User-Agent": USER_AGENT}
    if token:
        headers["X-App-Token"] = token

    per_type_target = max(250, total_limit // len(NYC_COMPLAINT_TYPES))
    all_records: list[dict[str, Any]] = []
    seen_keys: set[str] = set()
    per_type_counts: dict[str, int] = {}

    select_cols = (
        "unique_key,created_date,closed_date,agency,agency_name,"
        "complaint_type,descriptor,location_type,incident_zip,incident_address,"
        "street_name,city,borough,status,latitude,longitude"
    )

    for c_type in tqdm(NYC_COMPLAINT_TYPES, desc="NYC 311 categories", unit="type"):
        fetched_for_type = 0
        offset = 0
        batch_size = min(1000, per_type_target)

        while fetched_for_type < per_type_target:
            limit_now = min(batch_size, per_type_target - fetched_for_type)
            params = {
                "$select": select_cols,
                "$where": f"complaint_type='{c_type}' AND created_date >= '2023-01-01T00:00:00'",
                "$order": "created_date DESC",
                "$limit": limit_now,
                "$offset": offset,
            }
            resp = SESSION.get(
                cfg["api_endpoint"], headers=headers, params=params, timeout=(15, 60)
            )
            resp.raise_for_status()
            rows = resp.json()
            if not rows:
                break
            for row in rows:
                uid = str(row.get("unique_key", ""))
                if uid and uid not in seen_keys:
                    seen_keys.add(uid)
                    all_records.append(row)
                    fetched_for_type += 1
            if len(rows) < limit_now:
                break
            offset += len(rows)

        per_type_counts[c_type] = fetched_for_type

    if not all_records:
        raise RuntimeError("NYC 311 API returned 0 records for configured filters")

    write_json(json_path, all_records)
    df = pd.DataFrame(all_records)
    df.to_csv(csv_path, index=False, encoding="utf-8")

    manifest = {
        "fetched_at_utc": utc_now_iso(),
        "endpoint": cfg["api_endpoint"],
        "record_count": len(all_records),
        "per_complaint_type": per_type_counts,
    }
    write_json(manifest_path, manifest)

    return {
        "status": "success",
        "url": cfg["api_endpoint"],
        "path": str(json_path.relative_to(PROJECT_ROOT)),
        "csv_path": str(csv_path.relative_to(PROJECT_ROOT)),
        "records": len(all_records),
        "bytes": json_path.stat().st_size + csv_path.stat().st_size,
        "per_complaint_type": per_type_counts,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="CivicLens AI dataset downloader")
    parser.add_argument(
        "--datasets",
        nargs="+",
        default=["all"],
        choices=["all", "road_damage", "garbage", "water_leakage", "complaints"],
        help="Datasets to download (default: all)",
    )
    parser.add_argument(
        "--rdd-mode",
        choices=["auto", "full", "subset"],
        default="auto",
        help="RDD2022 mode: auto checks free disk space; full downloads 13.26 GB zip; subset extracts selected countries via Range requests",
    )
    parser.add_argument(
        "--rdd-countries",
        nargs="+",
        default=DEFAULT_RDD_COUNTRIES,
        help="Countries to fetch when RDD2022 runs in subset mode",
    )
    parser.add_argument(
        "--roboflow-api-key",
        default=None,
        help="Roboflow API key (or set ROBOFLOW_API_KEY env var)",
    )
    parser.add_argument(
        "--nyc-limit",
        type=int,
        default=24000,
        help="Total NYC 311 records to sample across civic complaint types (default: 24000)",
    )
    parser.add_argument(
        "--nyc-app-token",
        default=None,
        help="Optional Socrata App Token (or set NYC_APP_TOKEN env var)",
    )
    return parser.parse_args()


def main() -> int:
    load_dotenv(PROJECT_ROOT / ".env")
    args = parse_args()
    sources = load_sources()
    METADATA_DIR.mkdir(parents=True, exist_ok=True)

    log_data = read_json(DOWNLOAD_LOG_FILE, {"runs": [], "datasets": {}})
    selected = (
        ["road_damage", "garbage", "water_leakage", "complaints"]
        if "all" in args.datasets
        else args.datasets
    )

    run_summary: dict[str, Any] = {
        "started_at_utc": utc_now_iso(),
        "requested": selected,
        "results": {},
    }
    failures: list[str] = []

    for key in selected:
        print(f"\n=== Downloading [{key}] ===")
        try:
            if key == "road_damage":
                res = download_road_damage(sources, args.rdd_mode, args.rdd_countries)
            elif key == "garbage":
                res = download_garbage(sources)
            elif key == "water_leakage":
                res = download_water_leakage(sources, args.roboflow_api_key)
            elif key == "complaints":
                res = download_complaints(sources, args.nyc_limit, args.nyc_app_token)
            else:
                raise ValueError(f"Unknown dataset key: {key}")
        except Exception as exc:
            res = {"status": "failed", "error": f"{type(exc).__name__}: {exc}"}

        record_dataset_log(log_data, key, res)
        run_summary["results"][key] = res["status"]
        print(f"[{key}] status = {res['status']}")
        if res["status"] in ("failed", "auth_required"):
            failures.append(f"{key}: {res.get('error', res['status'])}")

    run_summary["finished_at_utc"] = utc_now_iso()
    log_data.setdefault("runs", []).append(run_summary)
    write_json(DOWNLOAD_LOG_FILE, log_data)

    if failures:
        print("\n[ERROR] Some datasets did not complete:")
        for msg in failures:
            print(f"  - {msg}")
        return 1

    print("\nAll requested datasets completed successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
