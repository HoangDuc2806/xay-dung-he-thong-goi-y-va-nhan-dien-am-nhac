export const panel = "rounded-2xl border border-ink-700 bg-ink-900 p-5 sm:p-6";

export const methodLabels = {
  landmark: "Landmark",
  mfcc_dtw: "MFCC + DTW",
  audio_embedding: "Audio Embedding AI · CLAP",
} as const;

export function formatBytes(bytes: number) {
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function formatDuration(seconds: number) {
  return `${String(Math.floor(seconds / 60)).padStart(2, "0")}:${String(seconds % 60).padStart(2, "0")}`;
}
