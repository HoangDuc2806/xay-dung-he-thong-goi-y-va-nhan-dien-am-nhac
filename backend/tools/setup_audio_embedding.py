"""Download the pinned public CLAP checkpoint into this project's ignored data folder."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import urllib.request
from app.services.audio_embedding import MODEL_ID, REVISION, file_hash
from app.core.config import Settings

TOKENIZER_FILES = (
    "tokenizer.json",
    "tokenizer_config.json",
    "special_tokens_map.json",
    "vocab.json",
    "merges.txt",
)


def fetch(url, destination):
    destination = Path(destination)
    temporary = destination.with_suffix(destination.suffix + ".partial")
    # Windows curl uses the OS TLS stack; IPv4 also avoids failing local IPv6 routes.
    curl = shutil.which("curl.exe") or shutil.which("curl")
    if curl:
        subprocess.run(
            [
                curl,
                "-4",
                "-f",
                "-sS",
                "-L",
                "--retry",
                "2",
                "--retry-all-errors",
                "--connect-timeout",
                "20",
                "--max-time",
                "1800",
                url,
                "-o",
                str(temporary),
            ],
            check=True,
        )
    else:
        with urllib.request.urlopen(url, timeout=60) as response, temporary.open("wb") as output:
            shutil.copyfileobj(response, output)
    temporary.replace(destination)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "--model-dir", type=Path, default=Path(Settings().recognition_embedding_model_dir)
    )
    cli.add_argument(
        "--download", action="store_true", help="Download missing model files (about 776 MB)"
    )
    cli.add_argument(
        "--text-tokenizer",
        action="store_true",
        help="Also prepare the tokenizer for audio tag scoring",
    )
    args = cli.parse_args()
    args.model_dir.mkdir(parents=True, exist_ok=True)
    source = f"https://huggingface.co/{MODEL_ID}/resolve/{REVISION}"
    for name in ("config.json", "preprocessor_config.json", "pytorch_model.bin"):
        target = args.model_dir / name
        if not target.is_file():
            if not args.download:
                cli.error("Missing model; rerun with --download")
            fetch(f"{source}/{name}", target)
    # Compare the checkpoint to the official LFS digest, not just a local checksum.
    info = args.model_dir / "upstream.json"
    fetch(f"https://huggingface.co/api/models/{MODEL_ID}/revision/{REVISION}?blobs=true", info)
    metadata = json.loads(info.read_text(encoding="utf-8"))
    expected = next(
        row["lfs"]["sha256"]
        for row in metadata["siblings"]
        if row["rfilename"] == "pytorch_model.bin"
    )
    actual = file_hash(args.model_dir / "pytorch_model.bin")
    if actual != expected:
        raise ValueError(
            "Checkpoint checksum mismatch; remove the incomplete checkpoint and download again"
        )
    if args.text_tokenizer:
        files = {row["rfilename"]: row for row in metadata["siblings"]}
        for name in TOKENIZER_FILES:
            target = args.model_dir / name
            if not target.is_file():
                if not args.download:
                    cli.error(f"Missing {name}; rerun with --download")
                fetch(f"{source}/{name}", target)
            contents = target.read_bytes()
            blob = hashlib.sha1(f"blob {len(contents)}\0".encode() + contents).hexdigest()
            if blob != files[name]["blobId"]:
                raise ValueError(f"Tokenizer checksum mismatch for {name}")
    (args.model_dir / "provenance.json").write_text(
        json.dumps(
            {
                "model_id": MODEL_ID,
                "revision": REVISION,
                "license": "Apache-2.0",
                "checkpoint_sha256": actual,
                "source": source,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(
        "Verified pinned CLAP checkpoint. Next: python -m tools.evaluate_audio_embedding",
        flush=True,
    )


if __name__ == "__main__":
    main()
