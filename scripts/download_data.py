"""Acquire and verify the four pinned BDG2 files locally."""
import hashlib
import http.client
from pathlib import Path
import time
import urllib.error
import urllib.request

REVISION = "9b97ccbe90096aff42ed4fd6493bf7ae692d7118"
BASE_URL = f"https://media.githubusercontent.com/media/buds-lab/building-data-genome-project-2/{REVISION}"
DESTINATION = Path(__file__).resolve().parents[1] / "data" / "raw"
MANIFEST = (
    ("electricity.csv", "data/meters/raw/electricity.csv", 174239039,
     "039d909d8981e2d69eaeb366144e6ab7e84fa5e7e216aee42bddd95384a66418"),
    ("chilledwater.csv", "data/meters/raw/chilledwater.csv", 78842043,
     "6a225cc78fb778f5b4bf0d4ebd34e3b544e20900776be2241c425dae07d0c119"),
    ("metadata.csv", "data/metadata/metadata.csv", 272024,
     "992d0b29f24f96ad4332bc4dbb534b7bdd7dd2689aad093f94e93068ecddca02"),
    ("weather.csv", "data/weather/weather.csv", 19457782,
     "a8189f1c6acdf3b9933a9e6354b8e7c1278cd56a7075929623a17565d44f04bd"),
)
CHUNK_SIZE = 1024 * 1024


def verify(path, expected_size, expected_hash):
    size = path.stat().st_size
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(CHUNK_SIZE), b""):
            digest.update(chunk)
    actual_hash = digest.hexdigest()
    if size != expected_size or actual_hash != expected_hash:
        raise ValueError(f"{path.name}: size or SHA-256 mismatch")
    return size, actual_hash


def acquire(name, source_path, expected_size, expected_hash):
    target = DESTINATION / name
    part = DESTINATION / (name + ".part")
    if target.exists():
        size, digest = verify(target, expected_size, expected_hash)
        print(f"Verified existing {name} {size} {digest}", flush=True)
        return
    if part.exists():
        raise FileExistsError(f"Existing partial file requires review: {part.name}")
    url = f"{BASE_URL}/{source_path}"
    for attempt in range(2):
        created = False
        try:
            deadline = time.monotonic() + 600
            with urllib.request.urlopen(url, timeout=30) as response:
                with part.open("xb") as output:
                    created = True
                    total = 0
                    while True:
                        if time.monotonic() > deadline:
                            raise TimeoutError("Download deadline exceeded")
                        chunk = response.read(CHUNK_SIZE)
                        if not chunk:
                            break
                        total += len(chunk)
                        if total > expected_size:
                            raise ValueError(f"{name}: response exceeds expected size")
                        output.write(chunk)
            size, digest = verify(part, expected_size, expected_hash)
            if target.exists():
                raise FileExistsError(f"Destination appeared during download: {name}")
            part.rename(target)
            print(f"Verified {name} {size} {digest}", flush=True)
            return
        except (OSError, urllib.error.URLError, http.client.HTTPException) as exc:
            if created:
                part.unlink(missing_ok=True)
            if attempt == 1 or isinstance(exc, FileExistsError):
                raise
            print(f"Retrying {name} after {type(exc).__name__}", flush=True)
        except ValueError:
            if created:
                part.unlink(missing_ok=True)
            raise


def main():
    DESTINATION.mkdir(parents=True, exist_ok=True)
    for entry in MANIFEST:
        acquire(*entry)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, http.client.HTTPException) as error:
        raise SystemExit(f"Acquisition stopped: {error}") from error

