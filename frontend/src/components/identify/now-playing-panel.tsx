"use client";

import { useState } from "react";
import { Headphones, LoaderCircle } from "lucide-react";
import { fetchSpotifyNowPlaying, type SpotifyNowPlayingResponse } from "@/lib/api";
import { getValidSpotifyAccessToken } from "@/lib/spotify-oauth";
import { useSpotifyPlayer } from "@/components/spotify-player-provider";
import { requireSupabase } from "@/lib/supabase";
import { panel } from "./shared";

export function NowPlayingPanel() {
  const { authorized, connectSpotify } = useSpotifyPlayer();
  const [nowPlaying, setNowPlaying] = useState<SpotifyNowPlayingResponse | null>(null);
  const [nowPlayingBusy, setNowPlayingBusy] = useState(false);
  const [nowPlayingError, setNowPlayingError] = useState("");

  async function checkNowPlaying() {
    setNowPlayingBusy(true);
    setNowPlayingError("");
    try {
      const session = await requireSupabase().auth.getSession();
      const userToken = session.data.session?.access_token;
      const spotifyToken = await getValidSpotifyAccessToken();
      if (!userToken) throw new Error("Hãy đăng nhập vào Music Discovery.");
      if (!spotifyToken) throw new Error("Hãy kết nối lại tài khoản Spotify.");
      setNowPlaying(await fetchSpotifyNowPlaying(userToken, spotifyToken));
    } catch (e) {
      setNowPlayingError(e instanceof Error ? e.message : "Không lấy được trạng thái Spotify.");
    } finally {
      setNowPlayingBusy(false);
    }
  }

  return (
    <section className={panel}>
      <h2 className="flex items-center gap-2 text-xl font-bold">
        <Headphones size={20} className="text-lime-400" />
        Spotify Now Playing
      </h2>
      <p className="mt-2 text-sm text-mist-300">
        Đọc metadata bài đang phát từ Spotify API, không phải nhận diện dựa trên âm thanh. Cần tài
        khoản Spotify đã cấp quyền.
      </p>
      <button
        type="button"
        disabled={nowPlayingBusy}
        onClick={() => (authorized ? void checkNowPlaying() : connectSpotify("/identify"))}
        className="mt-4 inline-flex items-center gap-2 rounded-lg border border-lime-500 px-4 py-2 text-sm text-lime-300 disabled:opacity-50"
      >
        {nowPlayingBusy ? (
          <LoaderCircle className="animate-spin" size={16} />
        ) : (
          <Headphones size={16} />
        )}
        {authorized ? "Kiểm tra bài đang phát" : "Kết nối Spotify"}
      </button>
      {nowPlayingError && (
        <p role="alert" className="mt-2 text-sm text-red-300">
          {nowPlayingError}
        </p>
      )}
      {nowPlaying?.status === "not_playing" && (
        <p className="mt-3 text-sm text-mist-300">Spotify không báo có bài hát đang phát.</p>
      )}
      {nowPlaying?.track && (
        <div className="mt-4 flex items-center gap-3 rounded-xl border border-ink-700 p-3">
          {nowPlaying.track.image_url && (
            <img
              src={nowPlaying.track.image_url}
              alt=""
              className="size-14 rounded-lg object-cover"
            />
          )}
          <div className="min-w-0 flex-1">
            <p className="truncate font-semibold">{nowPlaying.track.name}</p>
            <p className="truncate text-sm text-mist-300">{nowPlaying.track.artists.join(", ")}</p>
          </div>
          {nowPlaying.track.spotify_url && (
            <a
              href={nowPlaying.track.spotify_url}
              target="_blank"
              rel="noreferrer"
              className="text-sm text-lime-400"
            >
              Spotify
            </a>
          )}
        </div>
      )}
    </section>
  );
}
