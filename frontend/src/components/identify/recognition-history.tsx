import type { listRecognitionHistory } from "@/lib/api";
import { methodLabels, panel } from "./shared";

export function RecognitionHistory({
  history,
  notice,
}: {
  history: Awaited<ReturnType<typeof listRecognitionHistory>>;
  notice: string;
}) {
  return (
    <section className={panel}>
      <h2 id="lich-su-nhan-dien" className="scroll-mt-24 text-xl font-bold">
        Lịch sử nhận diện
      </h2>
      {notice && (
        <p role="status" className="mt-2 text-sm text-mist-300">
          {notice}
        </p>
      )}
      <p className="mt-2 text-xs text-mist-300">
        Chỉ lưu metadata kết quả nhận diện; không lưu lại file âm thanh.
      </p>
      {history.length === 0 ? (
        <p className="mt-3 text-sm text-mist-300">Chưa có lịch sử.</p>
      ) : (
        <ul className="mt-3 space-y-2">
          {history.slice(0, 15).map((row) => (
            <li key={row.id} className="rounded-lg border border-ink-700 p-3 text-sm">
              <span className="font-medium">{row.results[0]?.title ?? "Chưa nhận diện được"}</span>
              <span className="ml-2 text-xs text-mist-400">
                {new Date(row.created_at).toLocaleString("vi-VN")}
              </span>
              {row.methods?.map((item) => (
                <div key={item.method} className="mt-1 text-xs text-mist-300">
                  {methodLabels[item.method]} ·{" "}
                  {item.track && item.method === "audio_embedding" && (row.methods?.length ?? 0) > 1
                    ? "Ứng viên tương tự: "
                    : ""}
                  {item.track?.title ?? "Chưa tìm thấy bài phù hợp"}
                </div>
              ))}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
