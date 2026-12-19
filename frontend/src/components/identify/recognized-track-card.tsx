import Link from "next/link";
import { AudioLines, ExternalLink } from "lucide-react";
import type { RecognizedTrack } from "@/lib/api";

export function RecognizedTrackCard({ track }: { track: RecognizedTrack }) {
  return (
    <article className="rounded-xl border border-ink-700 bg-ink-950 p-4">
      <div className="flex items-start gap-3">
        <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-ink-800 text-lime-400">
          <AudioLines size={23} />
        </div>
        <div className="min-w-0 flex-1">
          <h3 className="font-semibold leading-snug">{track.title}</h3>
          <p className="mt-1 text-sm text-mist-300">
            {track.artists.length ? track.artists.join(", ") : "Chưa có thông tin nghệ sĩ"}
          </p>
          <p className="mt-1 text-xs text-mist-400">
            Nguồn:{" "}
            {track.recognition_method === "audd"
              ? "AudD (dịch vụ nhận diện)"
              : track.recognition_method === "audio_embedding"
                ? "Audio Embedding AI · CLAP (mô hình nội bộ)"
                : track.recognition_method === "mfcc_dtw"
                  ? "MFCC + DTW (thuật toán nội bộ)"
                  : track.recognition_method === "mdvn_landmark"
                    ? "MDVN Landmark (thuật toán nội bộ)"
                    : "Chromaprint + AcoustID"}
          </p>
          {(track.album || track.year) && (
            <p className="mt-1 text-xs text-mist-400">
              {[track.album, track.year].filter(Boolean).join(" · ")}
            </p>
          )}
        </div>
        {track.score !== null && (
          <span className="shrink-0 rounded-full bg-ink-800 px-2.5 py-1 text-xs tabular-nums text-lime-300">
            {track.recognition_method === "audio_embedding" ? "Tương đồng" : "Điểm"}{" "}
            {track.score.toFixed(4)}
          </span>
        )}
      </div>
      {track.score !== null && track.recognition_method !== "audio_embedding" && (
        <div className="mt-4 h-1.5 overflow-hidden rounded-full bg-ink-800">
          <div
            className="h-full rounded-full bg-lime-400"
            style={{ width: `${Math.round(track.score * 100)}%` }}
          />
        </div>
      )}
      <div className="mt-3 flex flex-wrap gap-3 text-xs">
        {track.spotify_url && (
          <a
            href={track.spotify_url}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1 rounded-lg border border-lime-500 px-3 py-2 text-lime-300"
          >
            Mở đúng bài trên Spotify <ExternalLink size={12} />
          </a>
        )}
        <Link
          href={`/search?q=${encodeURIComponent(`${track.title} ${track.artists.join(" ")}`)}`}
          className="inline-flex items-center gap-1 rounded-lg bg-lime-400 px-3 py-2 font-semibold text-ink-950 hover:bg-lime-300"
        >
          Tìm bài này trên Spotify <ExternalLink size={12} />
        </Link>
        {track.musicbrainz_url && (
          <a
            href={track.musicbrainz_url}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1 rounded-lg border border-ink-700 px-3 py-2 text-lime-300 hover:underline"
          >
            MusicBrainz <ExternalLink size={12} />
          </a>
        )}
        {track.acoustid_url && (
          <a
            href={track.acoustid_url}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1 rounded-lg border border-ink-700 px-3 py-2 text-mist-300 hover:text-lime-300 hover:underline"
          >
            AcoustID <ExternalLink size={12} />
          </a>
        )}
      </div>
    </article>
  );
}
