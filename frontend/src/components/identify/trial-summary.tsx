import type { MicrophoneTrial } from "@/lib/microphone-evaluation";
import { summarizeMicrophone } from "@/lib/microphone-evaluation";
import { methodLabels } from "./shared";

export function TrialSummary({
  trials,
  onDownload,
}: {
  trials: MicrophoneTrial[];
  onDownload: () => void;
}) {
  return (
    <div className="space-y-2 rounded-xl border border-ink-700 p-3">
      <p className="font-semibold">Kết quả phiên đo · {trials.length} đoạn micro đã có đáp án</p>
      {(["landmark", "mfcc_dtw", "audio_embedding"] as const).map((name) => {
        const s = summarizeMicrophone(trials, name);
        if (!s.total) return null;
        return (
          <p key={name}>
            <strong>{methodLabels[name]}</strong>
            {" · "}Đúng {s.correct}/{s.total} ({Math.round((1000 * s.correct) / s.total) / 10}%)
            {s.known > 0 && ` · Nhận đúng trong kho ${s.correctKnown}/${s.known}`}
            {s.unknown > 0 && ` · Nhận nhầm ngoài kho ${s.falseAccepts}/${s.unknown}`}
            {` · Xử lý trung bình ${s.meanProcessingMs} ms`}
          </p>
        );
      })}
      <button
        type="button"
        onClick={onDownload}
        className="rounded-lg border border-ink-600 px-3 py-2"
      >
        Tải kết quả phiên đo (.json)
      </button>
      <p className="text-xs text-mist-400">
        Tải kết quả trước khi rời trang để giữ số liệu của phiên này.
      </p>
    </div>
  );
}
