import { searchSpotifyTracks, type SpotifyTrack } from "./api";
import type { FavoriteItem } from "./library-api";

// Saved favorites store Spotify credits as a comma-separated display string.
const normalize = (name: string) => name.trim().toLocaleLowerCase();
export function spotifySuggestionSeed(favorites: FavoriteItem[]) {
  return favorites
    .filter((item) => item.provider === "spotify" && item.artist_name?.trim())
    .sort((a, b) => b.created_at.localeCompare(a.created_at))[0];
}

export async function spotifySuggestions(
  seed: FavoriteItem,
  excluded: Set<string>,
  signal?: AbortSignal,
) {
  const credit = (seed.artist_name ?? "").trim();
  const [primaryArtist, ...collaborators] = credit.split(", ");
  if (!primaryArtist) return [];
  const primary = normalize(primaryArtist);
  const seedAlbum = normalize(seed.album_name ?? "");
  const query = `artist:"${primaryArtist.replace(/"/g, "").slice(0, 180)}"`;
  const found = new Map<string, { track: SpotifyTrack; score: number }>();
  const titles = new Set([normalize(seed.track_name ?? "")]);
  let offset: number | null = 0;
  for (let page = 0; page < 3 && offset !== null; page++) {
    const response = await searchSpotifyTracks(query, signal, offset);
    for (const track of response.items) {
      if (excluded.has(track.id) || track.id === seed.track_id || titles.has(normalize(track.name)))
        continue;
      const artists = track.artists.map(normalize);
      const samePrimary = artists.includes(primary) || artists.includes(normalize(credit));
      const sharedCollaborators = collaborators.filter((name) =>
        artists.includes(normalize(name)),
      ).length;
      if (!samePrimary && !sharedCollaborators) continue;
      const sameAlbum = seedAlbum !== "" && seedAlbum === normalize(track.album_name ?? "");
      const score = (samePrimary ? 3 : 0) + sharedCollaborators + (sameAlbum ? 2 : 0);
      found.set(track.id, { track, score });
    }
    offset =
      response.next_offset !== null && response.next_offset > offset ? response.next_offset : null;
  }
  const suggestions = [];
  for (const { track } of [...found.values()].sort((a, b) => b.score - a.score)) {
    const title = normalize(track.name);
    if (titles.has(title)) continue;
    suggestions.push(track);
    titles.add(title);
    if (suggestions.length === 10) break;
  }
  return suggestions;
}
