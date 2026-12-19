"""Measure the local comparison endpoint once per reference song plus outside recordings."""

import argparse
import csv
from hashlib import sha256
import io
import json
import logging
from pathlib import Path
import random
from time import perf_counter
import wave

from fastapi.testclient import TestClient
import numpy as np

from app.core.auth import get_auth_context
from app.core.config import get_settings
from app.main import create_app
from app.services.local_recognition import load_reference_tracks


METHODS = ("landmark", "mfcc_dtw", "audio_embedding")
ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "data/vietnamese-modern-800/full/catalog.json"
OUTSIDE = ROOT / "data/vietnamese-modern-800/_checks/web-benchmark/unknown.json"
OUTPUT = ROOT.parent / "outputs/recognition-full-800"
SECONDS = 8


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def clip(path, seed):
    rng = random.Random(seed)
    with wave.open(str(path), "rb") as audio:
        rate = audio.getframerate()
        frames = rate * SECONDS
        start = rng.randrange(audio.getnframes() - frames + 1)
        audio.setpos(start)
        data = audio.readframes(frames)
        stream = io.BytesIO()
        with wave.open(stream, "wb") as target:
            target.setparams(audio.getparams())
            target.writeframes(data)
    return stream.getvalue(), start / rate


def summarize(rows, recordings):
    report = {}
    for method in METHODS:
        tp = fn = fp = tn = wrong = equivalent = 0
        for row in rows:
            expected, predicted = row["expected"], row[method]
            if expected:
                tp += bool(predicted)
                fn += not predicted
                if predicted and predicted != expected:
                    if recordings[predicted] == recordings[expected]:
                        equivalent += 1
                    else:
                        wrong += 1
            else:
                fp += bool(predicted)
                tn += not predicted
        correct = tp - wrong
        report[method] = dict(
            TP=tp,
            FN=fn,
            FP=fp,
            TN=tn,
            wrong_recording=wrong,
            correct_recording=correct,
            exact_id=correct - equivalent,
            equivalent_ids=equivalent,
            recording_recall=correct / (tp + fn),
            recording_precision=correct / (tp + fp) if tp + fp else 0,
            unknown_rejection=tn / (tn + fp),
            balanced_score=(correct / (tp + fn) + tn / (tn + fp)) / 2,
            median_seconds=float(np.median([float(r[method + "_s"]) for r in rows])),
            p95_seconds=float(np.percentile([float(r[method + "_s"]) for r in rows], 95)),
        )
    times = np.array([float(r["request_s"]) for r in rows])
    return dict(
        queries=len(rows),
        methods=report,
        seconds_recorded=SECONDS,
        first_request=float(times[0]),
        warm_request_p95=float(np.percentile(times[1:], 95)),
        request_p50=float(np.median(times)),
        request_p95=float(np.percentile(times, 95)),
        request_max=float(times.max()),
        requests_over_30=int(sum(times > 30)),
        with_recording_over_30=int(sum(times + SECONDS > 30)),
    )


def write_report(rows, known, cases):
    expected = {
        str((root / track["file"]).relative_to(ROOT)): label for label, track, root in cases
    }
    if len(rows) != len(cases) or {r["source"]: r["expected"] for r in rows} != expected:
        raise ValueError("Incomplete catalog coverage")
    recordings = {track["id"]: track["sha256"] for track in known}
    result = summarize(rows, recordings)
    (OUTPUT / "summary.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    lines = [
        "# Đánh giá nhận diện trên 800 mục trong kho",
        "",
        f"Đã chạy cả ba thuật toán trên cùng {len(rows)} đoạn WAV sạch, mỗi đoạn dài {SECONDS} giây. "
        f"800 mục tương ứng {len(set(recordings.values()))} bản thu khác nhau theo SHA-256. "
        f"{len(rows) - len(known)} đoạn bổ sung lấy từ các bản thu ngoài kho. "
        "Vị trí trích được chọn bằng hạt giống cố định. Tất cả lượt đều đi qua API so sánh nội bộ với ngưỡng đang cấu hình.",
        "",
        "## Ma trận phát hiện bài trong kho",
        "",
        "TP là lượt có bài trong kho và thuật toán trả tên bất kỳ. FN là lượt trong kho bị bỏ sót. "
        "FP là lượt ngoài kho bị gán tên. TN là lượt ngoài kho được từ chối. Bảng tiếp theo kiểm tra tên thực sự trả về.",
        "",
        "| Phương pháp | TP | FN | FP | TN |",
        "|---|---:|---:|---:|---:|",
    ]
    names = dict(zip(METHODS, ("Landmark", "MFCC + DTW", "CLAP")))
    for method, m in result["methods"].items():
        lines.append(f"| {names[method]} | {m['TP']} | {m['FN']} | {m['FP']} | {m['TN']} |")
    for method, m in result["methods"].items():
        lines.extend(
            [
                "",
                f"### {names[method]}",
                "",
                "| Dự đoán | Thực tế trong kho (800) | Thực tế ngoài kho (10) |",
                "|---|---:|---:|",
                f"| Positive · trả tên | TP = {m['TP']} | FP = {m['FP']} |",
                f"| Negative · từ chối | FN = {m['FN']} | TN = {m['TN']} |",
            ]
        )
    lines.extend(
        [
            "",
            "## Nhận đúng bản thu và thời gian xử lý",
            "",
            "| Phương pháp | Đúng bản thu / 800 | Trả sai bản thu trong kho | Precision | Recall | Điểm cân bằng | Trung vị | P95 |",
            "|---|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for method, m in result["methods"].items():
        lines.append(
            f"| {names[method]} | {m['correct_recording']} | {m['wrong_recording']} | "
            f"{m['recording_precision']:.1%} | {m['recording_recall']:.1%} | {m['balanced_score']:.1%} | "
            f"{m['median_seconds']:.2f} s | {m['p95_seconds']:.2f} s |"
        )
    lines.extend(
        [
            "",
            "Precision tính trên mọi lượt thuật toán trả tên. Recall tính trên 800 lượt trong kho. "
            "Điểm cân bằng là trung bình của Recall đúng bản thu và tỷ lệ từ chối đúng bài ngoài kho. "
            "Hai mã kho có âm thanh giống hệt nhau được tính là cùng bản thu. Số lượt đúng chính xác mã kho có trong summary.json.",
            "",
            f"Tổng thời gian API có trung vị {result['request_p50']:.2f} giây, "
            f"P95 {result['request_p95']:.2f} giây và tối đa {result['request_max']:.2f} giây. "
            f"{result['requests_over_30']}/{len(rows)} lượt API vượt 30 giây. "
            f"Khi cộng 8 giây thu, có {result['with_recording_over_30']}/{len(rows)} lượt vượt mốc này. "
            f"Lượt đầu mất {result['first_request']:.2f} giây. P95 các lượt sau là {result['warm_request_p95']:.2f} giây. "
            "Phép đo chưa tính độ trễ trình duyệt và mạng.",
            "",
            "Mỗi mục chỉ có một đoạn thử. Đoạn trích trực tiếp đo khả năng nhận đúng bản thu gốc. "
            "Phát điện thoại qua loa và thu lại bằng micro cần một phép đo riêng. "
            "Kho có cả những bài đã dùng để hiệu chỉnh ngưỡng trước đây. "
            "Mười bản ngoài kho cho độ phân giải 10 điểm phần trăm mỗi lần báo nhầm.",
        ]
    )
    lines.extend(
        [
            "",
            "## Nhận đúng bản thu theo thể loại",
            "",
            "| Thể loại | Mục đã thử | Landmark | MFCC + DTW | CLAP |",
            "|---|---:|---:|---:|---:|",
        ]
    )
    for genre in sorted({t["genre"] for t in known}):
        subset = [r for r in rows if r["expected"] and r["genre"] == genre]
        counts = [
            sum(recordings.get(r[m]) == recordings[r["expected"]] for r in subset) for m in METHODS
        ]
        lines.append(f"| {genre} | {len(subset)} | " + " | ".join(map(str, counts)) + " |")
    (OUTPUT / "ket-qua.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report-only", action="store_true")
    args = parser.parse_args()
    settings = get_settings()
    known = read_json(CATALOG)["tracks"]
    outside = read_json(OUTSIDE)["tracks"]
    references = load_reference_tracks(settings.recognition_local_bundle)
    assert len(known) == len({t["id"] for t in known}) == 800
    assert [(t["id"], t["sha256"]) for t in known] == [(t["id"], t["sha256"]) for t in references]
    cases = [(t["id"], t, CATALOG.parent) for t in known] + [
        ("", t, OUTSIDE.parent) for t in outside
    ]
    random.Random(302).shuffle(cases)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    raw = OUTPUT / "trials.csv"
    rows = []
    if raw.exists():
        with raw.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
    if args.report_only:
        write_report(rows, known, cases)
        return
    completed = {r["source"] for r in rows}
    app = create_app()
    app.dependency_overrides[get_auth_context] = lambda: None
    logging.getLogger("httpx").setLevel(logging.WARNING)
    fields = [
        "source",
        "expected",
        "title",
        "genre",
        "offset",
        "query_sha256",
        "request_s",
        *METHODS,
        *(m + "_s" for m in METHODS),
    ]
    with TestClient(app) as client, raw.open("a", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fields)
        if not rows:
            writer.writeheader()
        for expected, track, root in cases:
            source = str((root / track["file"]).relative_to(ROOT))
            if source in completed:
                continue
            audio, offset = clip(root / track["file"], "full800-v1-" + source)
            start = perf_counter()
            response = client.post(
                "/api/identify/local/compare?include_embedding=true",
                files={"file": ("query.wav", audio, "audio/wav")},
            )
            elapsed = perf_counter() - start
            response.raise_for_status()
            results = response.json()["results"]
            assert tuple(r["method"] for r in results) == METHODS
            row = dict(
                source=source,
                expected=expected,
                title=track["title"],
                genre=track["genre"],
                offset=round(offset, 4),
                query_sha256=sha256(audio).hexdigest(),
                request_s=round(elapsed, 3),
            )
            for r in results:
                row[r["method"]] = r["track_id"] or ""
                row[r["method"] + "_s"] = r["elapsed_ms"] / 1000
            writer.writerow(row)
            stream.flush()
            rows.append(row)
            print(f"{len(rows)}/{len(cases)} in {elapsed:.2f}s", flush=True)
    assert len(rows) == len(cases) == len({r["source"] for r in rows})
    write_report(rows, known, cases)


if __name__ == "__main__":
    main()
