import Link from "next/link";
import type { LocalComparisonResponse, LocalRecognitionTrack } from "@/lib/api";
import { methodLabels } from "./shared";

export function ComparisonResults({
  comparison,
  onlyClap,
  expectedTrack,
  onExpectedTrackChange,
  localCatalog,
}: {
  comparison: LocalComparisonResponse & { totalMs: number; scored: boolean };
  onlyClap: boolean;
  expectedTrack: string;
  onExpectedTrackChange: (value: string) => void;
  localCatalog: LocalRecognitionTrack[];
}) {
  return (
    <div className="space-y-3">
      <p className="text-sm text-mist-300">
        Cùng bản ghi {comparison.duration_seconds} giây · hoàn tất sau {comparison.totalMs} ms
      </p>
      {onlyClap && (
        <div className="rounded-xl border border-amber-700 bg-amber-400/5 p-3 text-sm text-amber-200">
          <p className="font-semibold">Chưa xác nhận được tên bài</p>
          <p className="mt-1">
            Landmark và MFCC + DTW đều chưa khớp. CLAP tìm được một bản có âm thanh tương tự.
          </p>
        </div>
      )}
      <label className="block text-sm">
        Bài đã phát để đối chiếu
        <select
          disabled={comparison.scored}
          value={expectedTrack}
          onChange={(event) => onExpectedTrackChange(event.target.value)}
          className="mt-1 block w-full rounded-xl border border-ink-600 bg-ink-950 p-3"
        >
          <option value="">Chọn nhãn nếu muốn kiểm tra đúng sai</option>
          <option value="outside">Bài ngoài kho</option>
          {localCatalog.map((track) => (
            <option value={track.id} key={track.id}>
              {track.title} — {track.artist}
            </option>
          ))}
        </select>
      </label>
      <ul className="space-y-2">
        {comparison.results.map((row) => {
          const correct = row.track_id === (expectedTrack === "outside" ? null : expectedTrack);
          return (
            <li key={row.method} className="rounded-xl border border-ink-700 p-3">
              <p className="font-semibold">{methodLabels[row.method]}</p>
              {row.method === "audio_embedding" && row.track && (
                <p className="mt-1 text-xs text-amber-300">Ứng viên tương tự theo CLAP</p>
              )}
              <p className="mt-1 text-sm text-mist-300">
                {row.track
                  ? `${row.track.title} — ${row.track.artists.join(", ")}`
                  : "Chưa tìm thấy bài phù hợp"}
              </p>
              <p className="mt-1 text-xs text-mist-400">
                {row.elapsed_ms} ms xử lý
                {expectedTrack ? ` · ${correct ? "Đúng" : "Sai"}` : ""}
              </p>
              {row.track?.reference_track_id && (
                <Link
                  href={`/search?q=${encodeURIComponent(row.track.title)}`}
                  className="mt-2 inline-block text-sm text-lime-300 hover:underline"
                >
                  Tìm bài này trên Spotify
                </Link>
              )}
            </li>
          );
        })}
      </ul>
    </div>
  );
}
