import { expect, it, vi } from "vitest";
import { searchSpotifyTracks, type SpotifyTrack } from "./api";
import type { FavoriteItem } from "./library-api";
import { spotifySuggestionSeed, spotifySuggestions } from "./spotify-suggestions";

vi.mock("./api", () => ({ searchSpotifyTracks: vi.fn() }));
const seed = { provider: "spotify", track_id: "liked", artist_name: "SOOBIN", track_name: "Nếu Ngày Ấy", created_at: "2026-01-01" } as FavoriteItem;
const track = (id: string, name: string, artist = "SOOBIN") => ({ id, name, artists: [artist] } as SpotifyTrack);

it("uses the most recent Spotify favorite with artist metadata", () => {
  expect(spotifySuggestionSeed([seed, { ...seed, created_at: "2025" }, { ...seed, provider: "licensed", created_at: "2027" }])).toBe(seed);
});

it("queries Spotify and removes liked, heard, unrelated and duplicate songs across pages", async () => {
  const page = { provider: "spotify" as const, query: "", market: "VN", limit: 10, offset: 0, total: null };
  vi.mocked(searchSpotifyTracks).mockResolvedValueOnce({ ...page, items: [
    track("liked", "Nếu Ngày Ấy"), track("heard", "Yesterday"), track("other", "Else", "Other"), track("a", "New")], next_offset: 10 })
    .mockResolvedValueOnce({ ...page, items: [track("copy", "New"), track("b", "Next")], next_offset: null });
  const matches = await spotifySuggestions(seed, new Set(["liked", "heard"]));
  expect(matches.map(t => t.id)).toEqual(["a", "b"]);
  expect(searchSpotifyTracks).toHaveBeenCalledWith('artist:"SOOBIN"', undefined, 0);
});
