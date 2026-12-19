"use client";

import { useQuery } from "@tanstack/react-query";
import { useFavorites, useHistory } from "@/lib/library-hooks";
import {
  catalogSpotifySuggestions,
  type SpotifySuggestion,
} from "@/lib/catalog-spotify-suggestions";
import { spotifySuggestionSeed, spotifySuggestions } from "@/lib/spotify-suggestions";
import { usePlayTrack } from "@/lib/use-play-track";
import { TrackActions } from "./track-actions";

export function SpotifySuggestions({ onHome = false }: { onHome?: boolean }) {
  const { uid, query: favorites } = useFavorites();
  const history = useHistory();
  const seed = spotifySuggestionSeed(favorites.data ?? []);
  const excluded = [
    ...new Set(
      [...(favorites.data ?? []), ...(history.data ?? [])]
        .filter((item) => item.provider === "spotify")
        .map((item) => item.track_id),
    ),
  ].sort();
  const feed = useQuery({
    queryKey: [
      "spotify-suggestions",
      uid,
      seed?.track_id,
      seed?.artist_name,
      seed?.album_name,
      excluded,
    ],
    queryFn: async ({ signal }): Promise<{ items: SpotifySuggestion[]; contentBased: boolean }> => {
      // Content-based ranking on the project catalog first; Spotify only displays/plays the results.
      const ranked = await catalogSpotifySuggestions(seed!, new Set(excluded), signal).catch(
        () => [],
      );
      if (ranked.length) return { items: ranked, contentBased: true };
      const byArtist = await spotifySuggestions(seed!, new Set(excluded), signal);
      return {
        items: byArtist.map((track) => ({
          track,
          reason: "Cùng nghệ sĩ, cộng tác viên hoặc album với bài bạn thích",
        })),
        contentBased: false,
      };
    },
    enabled: Boolean(uid && seed) && !history.isLoading,
    staleTime: 600_000,
    retry: false,
    refetchOnWindowFocus: false,
  });
  const { play, error } = usePlayTrack();
  if (onHome && !seed) return null;
  return (
    <section className="surface space-y-3 p-5" aria-label="Gợi ý từ Spotify">
      <h2 className="text-lg font-semibold">
        {seed ? `Vì bạn thích ${seed.track_name || seed.artist_name}` : "Gợi ý từ Spotify"}
      </h2>
      {favorites.isError ? (
        <button onClick={() => void favorites.refetch()}>Tải lại bài yêu thích</button>
      ) : !seed ? (
        <p className="text-sm text-mist-300">
          {favorites.isLoading
            ? "Đang tải bài yêu thích…"
            : "Bấm trái tim trên một bài Spotify ở Trang chủ để nhận gợi ý."}
        </p>
      ) : feed.isError ? (
        <div role="alert">
          {feed.error.message}{" "}
          <button className="underline" onClick={() => void feed.refetch()}>
            Thử lại
          </button>
        </div>
      ) : feed.isPending ? (
        <p role="status">Đang tìm bài trên Spotify…</p>
      ) : !feed.data.items.length ? (
        <p>Chưa tìm thấy bài khác của nghệ sĩ này trên Spotify.</p>
      ) : (
        <>
          <p className="text-sm text-mist-300">
            {feed.data.contentBased
              ? "Gợi ý content-based: xếp theo độ tương đồng về nghệ sĩ, thể loại, mood và thẻ nhạc."
              : "Bài này chưa có trong kho gợi ý nên các bài được xếp theo nghệ sĩ, cộng tác viên và album trùng."}
          </p>
          <ul className="grid gap-2 md:grid-cols-2">
            {feed.data.items.map(({ track, reason }) => (
              <li key={track.id} className="flex items-center gap-2 rounded-xl bg-ink-950 p-2">
                <button
                  className="flex min-w-0 flex-1 items-center gap-3 text-left"
                  onClick={() => void play(track)}
                  aria-label={`Phát ${track.name}`}
                >
                  {track.album_image_url && (
                    <img src={track.album_image_url} alt="" className="size-10 rounded" />
                  )}
                  <span className="min-w-0">
                    <strong className="block truncate">{track.name}</strong>
                    <span className="block truncate text-xs text-mist-300">
                      {track.artists.join(", ")}
                    </span>
                    <span className="block truncate text-xs text-emerald-300">{reason}</span>
                  </span>
                </button>
                <a href={track.spotify_url} target="_blank" rel="noreferrer" className="text-xs">
                  Spotify ↗
                </a>
                <TrackActions track={track} />
              </li>
            ))}
          </ul>
        </>
      )}
      {error && <p role="alert">{error}</p>}
    </section>
  );
}
