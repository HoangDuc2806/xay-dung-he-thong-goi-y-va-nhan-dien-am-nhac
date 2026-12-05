import { searchSpotifyTracks, type SpotifyTrack } from "./api";
import type { FavoriteItem } from "./library-api";

// Saved favorites store Spotify credits as a comma-separated display string.
const normalize = (name: string) => name.trim().toLocaleLowerCase();
export function spotifySuggestionSeed(favorites: FavoriteItem[]) {
  return favorites.filter(item => item.provider === "spotify" && item.artist_name?.trim())
    .sort((a, b) => b.created_at.localeCompare(a.created_at))[0];
}

export async function spotifySuggestions(seed: FavoriteItem, excluded: Set<string>, signal?: AbortSignal) {
  const credit = (seed.artist_name ?? "").trim();
  const artists = credit.split(", ").map(normalize);
  const primaryArtist = credit.split(", ")[0]?.trim();
  if (!primaryArtist) return [];
  const query = `artist:"${primaryArtist.replace(/"/g, "").slice(0, 180)}"`;
  const found = new Map<string, SpotifyTrack>();
  const titles = new Set([normalize(seed.track_name ?? "")]);
  let offset: number | null = 0;
  for (let page = 0; page < 3 && offset !== null && found.size < 10; page++) {
    const response = await searchSpotifyTracks(query, signal, offset);
    for (const track of response.items) {
      const title = normalize(track.name);
      if (excluded.has(track.id) || titles.has(title) || !track.artists.some(
        artist => artists.includes(normalize(artist)) || normalize(artist) === normalize(credit))) continue;
      found.set(track.id, track);
      titles.add(title);
      if (found.size === 10) break;
    }
    offset = response.next_offset !== null && response.next_offset > offset ? response.next_offset : null;
  }
  return [...found.values()];
}
