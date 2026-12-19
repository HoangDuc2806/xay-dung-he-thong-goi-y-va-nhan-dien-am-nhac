import { searchSpotifyTracks, type SpotifyTrack } from "./api";
import type { FavoriteItem } from "./library-api";
import {
  getSimilarTracks,
  searchRecommendationMetadata,
  type CatalogTrack,
} from "./recommendation-api";

export type SpotifySuggestion = { track: SpotifyTrack; reason: string };

const normalize = (value: string) => value.normalize("NFKC").trim().toLocaleLowerCase();

/** Pick the Spotify result that really is the catalog track (same title and a shared artist). */
export function matchSpotifyTrack(
  candidate: CatalogTrack,
  results: SpotifyTrack[],
): SpotifyTrack | undefined {
  const title = normalize(candidate.title);
  const artists = candidate.artist
    .split(/,|&| feat\.? /i)
    .map(normalize)
    .filter(Boolean);
  const sharesArtist = (track: SpotifyTrack) =>
    track.artists.some((name) => artists.includes(normalize(name)));
  return (
    results.find((track) => normalize(track.name) === title && sharesArtist(track)) ??
    results.find((track) => normalize(track.name).includes(title) && sharesArtist(track))
  );
}

export const reasonText = (candidate: CatalogTrack) =>
  candidate.reasons.length
    ? candidate.reasons.join(" · ")
    : "Tương đồng về nghệ sĩ, thể loại hoặc thẻ nhạc";

/**
 * Content-based ranking runs on the project's own catalog; Spotify is only used to show and play
 * the recommended songs. Returns [] when the seed is not in the catalog so callers can fall back.
 */
export async function catalogSpotifySuggestions(
  seed: FavoriteItem,
  excluded: Set<string>,
  signal?: AbortSignal,
  limit = 10,
): Promise<SpotifySuggestion[]> {
  const title = (seed.track_name ?? "").trim();
  const artist = (seed.artist_name ?? "").trim();
  if (!title || !artist) return [];
  const lookup = await searchRecommendationMetadata(title, artist);
  const catalogSeed = lookup.items[0];
  if (lookup.status !== "found" || !catalogSeed) return [];
  const similar = await getSimilarTracks(catalogSeed.id, "content_based");
  const found: SpotifySuggestion[] = [];
  const seen = new Set<string>([seed.track_id]);
  for (const candidate of similar.items) {
    if (found.length >= limit || signal?.aborted) break;
    const response = await searchSpotifyTracks(candidate.spotify_search_query, signal).catch(
      () => null,
    );
    const track = response && matchSpotifyTrack(candidate, response.items);
    if (!track || excluded.has(track.id) || seen.has(track.id)) continue;
    seen.add(track.id);
    found.push({ track, reason: reasonText(candidate) });
  }
  return found;
}
