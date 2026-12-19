import type { MusicPreferences, RecommendationsResponse } from "./recommendation-api";

const LABELS: Record<string, string> = {
  vi: "Tiếng Việt",
  en: "Tiếng Anh",
  ko: "Tiếng Hàn",
  ja: "Tiếng Nhật",
  other: "Khác",
  chill: "Chill",
  happy: "Vui vẻ",
  sad: "Buồn",
  romantic: "Lãng mạn",
  energetic: "Năng lượng",
  party: "Tiệc tùng",
  focus: "Tập trung",
  relax: "Thư giãn",
};
export const preferenceLabel = (value: string) => LABELS[value] ?? value;
export const emptyPreferences = (): MusicPreferences => ({
  genres: [],
  moods: [],
  languages: [],
  artists: [],
  blocked_artists: [],
  discovery_level: 50,
});

export function emptyRecommendationMessage(data: RecommendationsResponse): {
  title: string;
  description: string;
} {
  if (data.status === "empty_catalog" || data.catalog_size === 0) {
    return {
      title: "Kho gợi ý chưa có bài hát",
      description: "Bạn vẫn có thể tìm và nghe nhạc trên Spotify trong lúc kho gợi ý được bổ sung.",
    };
  }
  return {
    title: "Chưa có bài phù hợp với lựa chọn của bạn",
    description: `Kho gợi ý${data.catalog_size ? ` hiện có ${data.catalog_size} bài` : ""}, nhưng chưa có kết quả phù hợp sau khi áp dụng sở thích và phản hồi. Bạn có thể xem các bài hiện có hoặc tìm trực tiếp trên Spotify.`,
  };
}

export function preferenceSearchQuery(artists: string[]): string {
  return artists.join(" ") || "nhạc Việt";
}
