"use client";

import { useMemo, useState } from "react";
import type { LocalRecognitionTrack } from "@/lib/api";
import { formatDuration } from "./shared";

const REFERENCE_PAGE_SIZE = 12;

function normalizeReferenceQuery(value: string) {
  return value
    .toLowerCase()
    .normalize("NFD")
    .replace(/\p{Diacritic}/gu, "")
    .replace(/đ/g, "d")
    .trim();
}

function referenceAudioLabel(track: LocalRecognitionTrack) {
  if (track.reference_coverage === "full_recording") {
    return `Cả bản thu · ${formatDuration(Math.floor(track.duration_seconds))}`;
  }
  const from = track.source_excerpt_start_seconds;
  return typeof from === "number"
    ? `${formatDuration(Math.floor(from))}–${formatDuration(Math.floor(from + track.duration_seconds))} trong bản nguồn`
    : `Đoạn ${Math.floor(track.duration_seconds)} giây`;
}

export function ReferenceCatalog({ tracks }: { tracks: LocalRecognitionTrack[] }) {
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(0);
  const matching = useMemo(() => {
    const query = normalizeReferenceQuery(search);
    return query
      ? tracks.filter((track) =>
          normalizeReferenceQuery(`${track.title} ${track.artist ?? ""}`).includes(query),
        )
      : tracks;
  }, [search, tracks]);
  const pageCount = Math.ceil(matching.length / REFERENCE_PAGE_SIZE);
  const currentPage = Math.min(page, Math.max(0, pageCount - 1));
  const start = currentPage * REFERENCE_PAGE_SIZE;
  const visible = matching.slice(start, start + REFERENCE_PAGE_SIZE);

  if (!tracks.length) return null;

  return (
    <details className="mt-3 rounded-lg border border-ink-700 bg-ink-950/40">
      <summary className="cursor-pointer px-3 py-2 font-medium text-lime-300">
        Xem danh sách tham chiếu · {tracks.length} bản thu
      </summary>
      <div className="space-y-3 border-t border-ink-700 px-3 py-3">
        <label className="block text-xs text-mist-300">
          Tìm theo tên bài hoặc nghệ sĩ
          <input
            type="search"
            value={search}
            onChange={(event) => {
              setSearch(event.target.value);
              setPage(0);
            }}
            className="mt-1 block w-full rounded-lg border border-ink-600 bg-ink-950 px-3 py-2 text-sm text-white sm:max-w-lg"
          />
        </label>
        {visible.length ? (
          <ul className="grid gap-x-5 sm:grid-cols-2">
            {visible.map((track) => (
              <li key={track.id} className="min-w-0 border-b border-ink-700/60 py-2">
                <p className="break-words font-medium">{track.title}</p>
                <div className="mt-1 flex flex-wrap gap-x-2 text-xs text-mist-400">
                  {track.artist && <span>{track.artist}</span>}
                  <span>{referenceAudioLabel(track)}</span>
                  {track.source_url && (
                    <a
                      href={track.source_url}
                      target="_blank"
                      rel="noreferrer"
                      aria-label={`Trang nguồn của ${track.title}`}
                      className="text-lime-300 underline"
                    >
                      Trang nguồn
                    </a>
                  )}
                </div>
              </li>
            ))}
          </ul>
        ) : (
          <p role="status" className="text-mist-300">
            Không thấy bản thu khớp với nội dung tìm.
          </p>
        )}
        {pageCount > 1 && (
          <div className="flex flex-wrap items-center gap-2 text-xs">
            <span className="mr-auto text-mist-300">
              {start + 1}–{start + visible.length} / {matching.length}
            </span>
            <button
              type="button"
              onClick={() => setPage(currentPage - 1)}
              disabled={currentPage === 0}
              className="rounded-lg border border-ink-600 px-3 py-1.5 disabled:opacity-40"
            >
              Trước
            </button>
            <button
              type="button"
              onClick={() => setPage(currentPage + 1)}
              disabled={currentPage >= pageCount - 1}
              className="rounded-lg border border-ink-600 px-3 py-1.5 disabled:opacity-40"
            >
              Tiếp
            </button>
          </div>
        )}
      </div>
    </details>
  );
}
