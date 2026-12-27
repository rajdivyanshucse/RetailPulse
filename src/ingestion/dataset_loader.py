"""Safe CSV discovery, loading, and manifest generation for RetailPulse AI."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional, Sequence

import pandas as pd

from src.utils.logging_config import get_logger

logger = get_logger("ingestion.dataset_loader")

DEFAULT_RAW_DIR = Path("data/raw")
DEFAULT_SOURCE_URL = "https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce"
DEFAULT_ENCODING_CANDIDATES: tuple[str, ...] = ("utf-8", "utf-8-sig", "latin-1")


def discover_csv_files(raw_dir: Path = DEFAULT_RAW_DIR) -> list[Path]:
    """Discover CSV files in ``raw_dir`` sorted deterministically by filename."""
    directory = Path(raw_dir)
    if not directory.exists():
        logger.error("Raw data directory does not exist", extra={"context": {"dir": str(directory)}})
        raise FileNotFoundError(f"Raw data directory not found: {directory}")
    if not directory.is_dir():
        logger.error("Raw data path is not a directory", extra={"context": {"path": str(directory)}})
        raise NotADirectoryError(f"Path is not a directory: {directory}")

    csv_files = sorted(
        p for p in directory.iterdir() if p.is_file() and p.suffix.lower() == ".csv"
    )
    logger.info(
        "Discovered CSV files",
        extra={"context": {"dir": str(directory), "count": len(csv_files)}},
    )
    return csv_files


def compute_sha256(file_path: Path, chunk_size: int = 1024 * 1024) -> str:
    """Compute the SHA-256 hex digest of a file using streaming reads."""
    path = Path(file_path)
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(chunk_size)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def load_csv_safely(
    file_path: Path,
    *,
    dtype: Any = None,
    keep_default_na: bool = True,
    encoding_candidates: Sequence[str] = DEFAULT_ENCODING_CANDIDATES,
    low_memory: bool = False,
) -> tuple[pd.DataFrame, str]:
    """Load a CSV file without silently mutating values, with encoding fallback.

    Returns a tuple of ``(dataframe, encoding_used)``.
    """
    path = Path(file_path)
    if not path.is_file():
        logger.error("CSV file not found", extra={"context": {"file": str(path)}})
        raise FileNotFoundError(f"CSV file not found: {path}")

    last_error: Optional[Exception] = None
    for encoding in encoding_candidates:
        try:
            df = pd.read_csv(
                path,
                dtype=dtype,
                keep_default_na=keep_default_na,
                encoding=encoding,
                low_memory=low_memory,
            )
            logger.info(
                "Loaded CSV file",
                extra={
                    "context": {
                        "file": path.name,
                        "encoding": encoding,
                        "rows": len(df),
                        "cols": df.shape[1],
                    }
                },
            )
            return df, encoding
        except UnicodeDecodeError as exc:
            last_error = exc
            logger.warning(
                "Encoding decode failed; trying next candidate",
                extra={"context": {"file": path.name, "encoding": encoding}},
            )
        except Exception as exc:
            logger.exception(
                "Failed to load CSV file",
                extra={"context": {"file": path.name, "encoding": encoding}},
            )
            raise RuntimeError(f"Failed to load {path.name}: {exc}") from exc

    raise UnicodeDecodeError(
        "csv",
        b"",
        0,
        0,
        f"Unable to decode {path.name} with encodings {list(encoding_candidates)}: {last_error}",
    )


def load_csv_as_text(
    file_path: Path,
    *,
    encoding_candidates: Sequence[str] = DEFAULT_ENCODING_CANDIDATES,
) -> tuple[pd.DataFrame, str]:
    """Load every column as raw text preserving leading zeros and literal empty strings."""
    return load_csv_safely(
        file_path,
        dtype=str,
        keep_default_na=False,
        encoding_candidates=encoding_candidates,
        low_memory=False,
    )


def build_manifest_entry(
    file_path: Path,
    *,
    record_count: Optional[int] = None,
    column_count: Optional[int] = None,
    encoding: Optional[str] = None,
    acquisition_date: Optional[str] = None,
    repo_root: Optional[Path] = None,
) -> dict[str, Any]:
    """Create a metadata record for a single raw dataset file."""
    path = Path(file_path).resolve()
    base = Path(repo_root).resolve() if repo_root else Path.cwd().resolve()
    try:
        rel_path = path.relative_to(base).as_posix()
    except ValueError:
        rel_path = path.name
    stat = path.stat()
    acq_date = acquisition_date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    entry: dict[str, Any] = {
        "filename": path.name,
        "relative_path": rel_path,
        "file_size_bytes": stat.st_size,
        "file_size_mb": round(stat.st_size / (1024 * 1024), 4),
        "file_format": path.suffix.lstrip(".").lower() or "unknown",
        "acquisition_date_utc": acq_date,
        "sha256": compute_sha256(path),
        "record_count": record_count,
        "column_count": column_count,
        "encoding_detected": encoding,
    }
    return entry


def generate_manifest(
    raw_dir: Path = DEFAULT_RAW_DIR,
    output_path: Optional[Path] = None,
    *,
    record_counts: Optional[dict[str, int]] = None,
    column_counts: Optional[dict[str, int]] = None,
    encodings: Optional[dict[str, str]] = None,
    source_url: str = DEFAULT_SOURCE_URL,
    acquisition_date: Optional[str] = None,
) -> dict[str, Any]:
    """Build and optionally persist a JSON manifest for all raw CSV files."""
    csv_files = discover_csv_files(raw_dir)
    acq_date = acquisition_date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    files_meta: list[dict[str, Any]] = []
    total_bytes = 0
    total_records = 0
    all_counts_known = True

    for path in csv_files:
        rec_count = record_counts.get(path.name) if record_counts else None
        col_count = column_counts.get(path.name) if column_counts else None
        enc = encodings.get(path.name) if encodings else None
        entry = build_manifest_entry(
            path,
            record_count=rec_count,
            column_count=col_count,
            encoding=enc,
            acquisition_date=acq_date,
        )
        total_bytes += entry["file_size_bytes"]
        if rec_count is None:
            all_counts_known = False
        else:
            total_records += rec_count
        files_meta.append(entry)

    manifest: dict[str, Any] = {
        "dataset_name": "Brazilian E-Commerce Public Dataset by Olist",
        "source_url": source_url,
        "acquisition_date_utc": acq_date,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "file_count": len(files_meta),
        "total_size_bytes": total_bytes,
        "total_size_mb": round(total_bytes / (1024 * 1024), 4),
        "total_records": total_records if all_counts_known else None,
        "files": files_meta,
    }

    if output_path is not None:
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        logger.info(
            "Wrote dataset manifest",
            extra={"context": {"output": str(out), "files": len(files_meta)}},
        )

    return manifest


def verify_manifest_checksums(
    manifest: dict[str, Any], raw_dir: Path = DEFAULT_RAW_DIR
) -> list[dict[str, Any]]:
    """Verify on-disk files against SHA-256 checksums and sizes recorded in ``manifest``."""
    base = Path(raw_dir)
    results: list[dict[str, Any]] = []
    for entry in manifest.get("files", []):
        filename = entry["filename"]
        path = base / filename
        if not path.is_file():
            results.append(
                {
                    "filename": filename,
                    "exists": False,
                    "size_match": False,
                    "checksum_match": False,
                    "status": "MISSING",
                }
            )
            continue

        actual_size = path.stat().st_size
        actual_sha = compute_sha256(path)
        size_match = actual_size == entry["file_size_bytes"]
        sha_match = actual_sha == entry["sha256"]
        status = "OK" if (size_match and sha_match) else "MISMATCH"
        results.append(
            {
                "filename": filename,
                "exists": True,
                "size_match": size_match,
                "checksum_match": sha_match,
                "actual_size_bytes": actual_size,
                "actual_sha256": actual_sha,
                "status": status,
            }
        )
    return results
