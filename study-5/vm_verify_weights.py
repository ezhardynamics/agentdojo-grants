"""On the rented machine: check the downloaded model files against the Hugging Face file list of the
pinned revision, which `hf download` stores in `<model dir>/.cache/huggingface/trees/<revision>.json`.
Every LFS file (the weights) is checked by its SHA-256 and every other file by its git blob id.

    python3 vm_verify_weights.py /ephemeral/models/Qwen3.6-27B 1cda14dd71a3f47115850eb790f416f165da1cb5
"""
import hashlib
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path


def check(job):
    root, name, meta = job
    path = Path(root) / name
    if not path.exists():
        return name, "MISSING"
    size = path.stat().st_size
    if size != meta["size"]:
        return name, f"SIZE {size} != {meta['size']}"
    if "lfs_sha256" in meta:
        h = hashlib.sha256()
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1 << 24), b""):
                h.update(chunk)
        return name, "ok sha256" if h.hexdigest() == meta["lfs_sha256"] else f"SHA256 MISMATCH {h.hexdigest()}"
    data = path.read_bytes()
    blob = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
    return name, "ok blob id" if blob == meta["blob_id"] else f"BLOB ID MISMATCH {blob}"


def main():
    root, revision = sys.argv[1], sys.argv[2]
    listing = Path(root) / ".cache" / "huggingface" / "trees" / f"{revision}.json"
    files = json.loads(listing.read_text())["files"]
    with ProcessPoolExecutor(8) as pool:
        results = sorted(pool.map(check, [(root, name, meta) for name, meta in files.items()]))
    for name, status in results:
        print(f"{status}  {name}")
    problems = [r for r in results if not r[1].startswith("ok")]
    print(f"{root} revision {revision}: {len(results)} files listed, {len(problems)} problems")


if __name__ == "__main__":
    main()
