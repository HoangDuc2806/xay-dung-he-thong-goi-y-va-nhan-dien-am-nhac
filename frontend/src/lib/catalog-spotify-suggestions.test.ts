import { expect, it } from "vitest";
import type { SpotifyTrack } from "./api";
import type { CatalogTrack } from "./recommendation-api";
import { matchSpotifyTrack, reasonText } from "./catalog-spotify-suggestions";

const catalog = {
  title: "Nếu Ngày Ấy",
  artist: "SOOBIN",
  reasons: ["Cùng thể loại: Ballad"],
} as CatalogTrack;
const spotify = (id: string, name: string, artists: string[]) =>
  ({ id, name, artists }) as SpotifyTrack;

it("matches the exact song by title and artist, not just any search hit", () => {
  const results = [
    spotify("x", "Nếu Ngày Ấy (Cover)", ["Other"]),
    spotify("ok", "Nếu ngày ấy", ["SOOBIN"]),
  ];
  expect(matchSpotifyTrack(catalog, results)?.id).toBe("ok");
  expect(matchSpotifyTrack(catalog, [spotify("y", "Different", ["SOOBIN"])])).toBeUndefined();
});

it("shows the catalog reason or a generic content-based one", () => {
  expect(reasonText(catalog)).toBe("Cùng thể loại: Ballad");
  expect(reasonText({ ...catalog, reasons: [] })).toContain("Tương đồng");
});
