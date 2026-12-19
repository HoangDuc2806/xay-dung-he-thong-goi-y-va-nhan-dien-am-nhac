"""Score prompted audio tags using the pinned CLAP index and text encoder."""

import argparse
from collections import Counter
import json
import math
from pathlib import Path
from tempfile import NamedTemporaryFile

import numpy as np

from app.core.config import Settings
from app.services.audio_content_recommendation import ARTIFACT_NAME, VERSION, AudioContentCatalog
from app.services.audio_embedding import MODEL_ID, REVISION, file_hash, load_index, unit_vectors


TAGS = {
    "genre": (
        ("Ballad", "a slow melodic pop ballad with emotional singing"),
        ("Pop", "catchy mainstream radio pop music"),
        ("Rap / Hip-hop", "hip-hop with rhythmic rapped verses and a hip-hop beat"),
        ("R&B / Soul", "smooth rhythm and blues music with soulful vocals"),
        ("EDM / Dance", "electronic dance music with a prominent dance beat"),
        ("Acoustic", "an acoustic song with a sparse stripped-down arrangement"),
        ("Rock", "rock music with electric guitar riffs and drums"),
    ),
    "mood": (
        ("Buồn", "melancholic and sad music"),
        ("Thư giãn", "calm and relaxing music"),
        ("Vui tươi", "cheerful and upbeat music"),
        ("Sôi động", "energetic and intense music"),
        ("Lãng mạn", "tender romantic music"),
    ),
    "sound": (
        ("Giọng hát", "a prominently sung lead vocal"),
        ("Giọng rap", "a prominent spoken rhythmic rap vocal"),
        ("Piano", "a prominent piano part"),
        ("Guitar acoustic", "a prominent acoustic guitar part"),
        ("Synthesizer", "prominent electronic synthesizer sounds"),
        ("Trống và bass", "prominent drums and a heavy bass line"),
    ),
}


def text_vectors(model_dir):
    import torch
    from transformers import AutoTokenizer, ClapTextModelWithProjection

    checkpoint = model_dir / "pytorch_model.bin"
    provenance = json.loads((model_dir / "provenance.json").read_text(encoding="utf-8"))
    if provenance["revision"] != REVISION or provenance["checkpoint_sha256"] != file_hash(
        checkpoint
    ):
        raise ValueError("Unverified CLAP text model")
    torch.set_num_threads(4)
    tokenizer = AutoTokenizer.from_pretrained(model_dir, local_files_only=True)
    model, loading = ClapTextModelWithProjection.from_pretrained(
        model_dir, local_files_only=True, weights_only=True, output_loading_info=True
    )
    if loading["missing_keys"] or loading["mismatched_keys"] or loading["error_msgs"]:
        raise ValueError("Incomplete pretrained text model")
    prompts = [
        prompt
        for entries in TAGS.values()
        for _, phrase in entries
        for prompt in (f"A music recording featuring {phrase}.", f"This song features {phrase}.")
    ]
    inputs = tokenizer(prompts, padding=True, return_tensors="pt")
    with torch.inference_mode():
        encoded = model.eval()(**inputs).text_embeds.numpy()
    return unit_vectors(unit_vectors(encoded).reshape(-1, 2, encoded.shape[1]).mean(axis=1))


def tag_weights(vectors, track_indices, text, tracks):
    sums = np.zeros((tracks, len(text)), dtype=np.float64)
    counts = np.bincount(track_indices, minlength=tracks)
    np.add.at(sums, track_indices, vectors @ text.T)
    mean = sums / counts[:, None]
    # CLAP prompt baselines and score ranges differ by tag. Standardize each
    # tag across the reference catalog before comparing tags within a group.
    mean = (mean - mean.mean(axis=0)) / np.maximum(mean.std(axis=0), 1e-6)
    offset = 0
    for entries in TAGS.values():
        block = mean[:, offset : offset + len(entries)]
        relative = np.exp(block - block.max(axis=1, keepdims=True))
        block[:] = relative / relative.sum(axis=1, keepdims=True)
        offset += len(entries)
    return mean.astype(np.float32)


def evaluate(index, k=10):
    genres = np.asarray([row["genre"] for row in index.tracks])
    total = Counter()
    seeds = set()
    unique_mask = np.zeros(len(index.tracks), dtype=bool)
    _, unique_indices = np.unique(index.recordings, return_index=True)
    unique_mask[unique_indices] = True
    for seed, sha in enumerate(index.recordings):
        if sha in seeds:
            continue
        seeds.add(sha)
        candidates = unique_mask & (index.recordings != sha)
        relevant = (genres == genres[seed]) & candidates
        count = int(relevant.sum())
        hits = [bool(relevant[i]) for i, _ in index.ranked(seed, k)]
        total["precision@10"] += sum(hits) / k
        total["recall@10"] += sum(hits) / max(1, count)
        dcg = sum(1 / math.log2(pos + 2) for pos, match in enumerate(hits) if match)
        ideal = sum(1 / math.log2(pos + 2) for pos in range(min(k, count)))
        total["ndcg@10"] += dcg / ideal if ideal else 0
        total["random_precision@10"] += count / max(1, int(candidates.sum()))
    return {
        "queries": len(seeds),
        "catalog_tracks": len(index.tracks),
        **{key: round(value / len(seeds), 6) for key, value in total.items()},
        "criterion": "A recommendation is relevant when it has the same source genre label as the query track. Identical audio is excluded. This measures genre consistency.",
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "--output", type=Path, help="Defaults beside the active full-recording CLAP index"
    )
    args = cli.parse_args()
    settings = Settings()
    bundle = Path(settings.recognition_embedding_bundle)
    meta, vectors, _, indices, _, _ = load_index(settings)
    tracks = meta["tracks"]
    if not all(row.get("reference_coverage") == "full_recording" for row in tracks):
        cli.error("The active embedding index needs complete recordings")
    text = text_vectors(Path(settings.recognition_embedding_model_dir))
    weights = tag_weights(vectors, indices, text, len(tracks))
    tags = [
        {"group": group, "label": label} for group, labels in TAGS.items() for label, _ in labels
    ]
    public = [
        {
            key: row.get(key)
            for key in ("id", "title", "artist", "duration_seconds", "genre", "sha256", "file")
        }
        for row in tracks
    ]
    benchmark = evaluate(AudioContentCatalog(public, tags, weights, {}))
    artifact = {
        "version": VERSION,
        "model_id": MODEL_ID,
        "revision": REVISION,
        "embedding_index_sha256": file_hash(bundle),
        "reference_windows": len(vectors),
        "weighting": "Catalog-standardized mean cosine score, followed by softmax within each tag group",
        "ranking": "Cosine similarity after subtracting uniform weights within each tag group",
        "tracks": public,
        "tags": tags,
        "evaluation": benchmark,
        "weights": weights.astype(np.float64).round(7).tolist(),
    }
    target = args.output or bundle.with_name(ARTIFACT_NAME)
    target.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=target.parent, delete=False, mode="w", encoding="utf-8") as file:
        temporary = Path(file.name)
        json.dump(artifact, file, ensure_ascii=False, separators=(",", ":"))
    try:
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)
    target.with_name("audio-content-evaluation.json").write_text(
        json.dumps(benchmark, indent=2), encoding="utf-8"
    )
    print(
        f"Generated {len(tracks)} weighted tag vectors from {len(vectors)} audio windows",
        flush=True,
    )
    print(json.dumps(benchmark, indent=2))


if __name__ == "__main__":
    main()
