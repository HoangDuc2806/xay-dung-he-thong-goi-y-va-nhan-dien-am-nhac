import { AlertCircle, CheckCircle2, RotateCcw } from "lucide-react";
import type { MusicRecognitionResponse } from "@/lib/api";
import { RecognizedTrackCard } from "./recognized-track-card";

export function MatchedResult({
  result,
  isClapSuggestion,
  canRecheck,
  onRecheck,
  onReset,
}: {
  result: MusicRecognitionResponse;
  isClapSuggestion: boolean;
  canRecheck: boolean;
  onRecheck: () => void;
  onReset: () => void;
}) {
  return (
    <div className="space-y-4">
      {isClapSuggestion ? (
        <div className="flex items-start gap-3 rounded-xl border border-amber-700 bg-amber-400/5 p-4">
          <AlertCircle size={21} className="mt-0.5 shrink-0 text-amber-400" />
          <div>
            <p className="font-semibold text-amber-300">CLAP gợi ý bài có âm thanh tương tự</p>
            <p className="mt-1 text-sm text-mist-300">
              Điểm chỉ đo độ giống âm thanh. Dùng Landmark để kiểm tra lại đoạn thu này.
            </p>
            <button
              type="button"
              disabled={!canRecheck}
              onClick={onRecheck}
              className="mt-3 rounded-lg border border-amber-600 px-3 py-2 text-sm text-amber-200 hover:bg-amber-400/10 disabled:opacity-50"
            >
              Kiểm tra lại bằng Landmark
            </button>
          </div>
        </div>
      ) : (
        <div className="flex items-start gap-3 rounded-xl border border-lime-600/30 bg-lime-400/5 p-4">
          <CheckCircle2 size={21} className="mt-0.5 shrink-0 text-lime-400" />
          <div>
            <p className="font-semibold text-lime-300">Đã tìm thấy kết quả phù hợp</p>
            <p className="mt-1 text-sm text-mist-300">{result.message}</p>
          </div>
        </div>
      )}
      {result.results.map((track, index) => (
        <RecognizedTrackCard
          key={track.musicbrainz_recording_id ?? track.acoustid_id ?? `${track.title}-${index}`}
          track={track}
        />
      ))}
      {result.results.some(
        (track) =>
          track.recognition_method === "mdvn_landmark" ||
          track.recognition_method === "mfcc_dtw" ||
          track.recognition_method === "audio_embedding",
      ) && (
        <p className="text-xs leading-relaxed text-mist-400">
          Điểm số không phải xác suất. Các phương pháp nội bộ mới được đánh giá trên tập nhạc mở nhỏ
          với nhiễu tạo bằng máy tính.
        </p>
      )}
      <button
        type="button"
        onClick={onReset}
        className="inline-flex items-center gap-2 rounded-xl border border-ink-700 px-4 py-2 text-sm hover:border-lime-500"
      >
        <RotateCcw size={15} /> Nhận diện đoạn khác
      </button>
    </div>
  );
}
