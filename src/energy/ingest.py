"""Step 1. Fetch the raw CSV (if missing) and verify its checksum."""
import hashlib
import urllib.request

from .config import RAW_CSV, SOURCE_SHA256, SOURCE_URL


def sha256(path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run() -> None:
    if not RAW_CSV.exists():
        RAW_CSV.parent.mkdir(parents=True, exist_ok=True)
        print(f"  downloading {SOURCE_URL}")
        urllib.request.urlretrieve(SOURCE_URL, RAW_CSV)
    if sha256(RAW_CSV) != SOURCE_SHA256:
        raise RuntimeError(
            "Raw file checksum changed. Review the new data, then update "
            "SOURCE_SHA256 in config.py."
        )
    print(f"  {RAW_CSV.name}: {RAW_CSV.stat().st_size / 1e6:.1f} MB, checksum ok")
