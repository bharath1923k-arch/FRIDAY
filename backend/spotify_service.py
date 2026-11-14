"""Spotify service for searching and resolving Spotify tracks/playlists with smart query ranking."""
import os
import re
import logging
from typing import Dict, Any
from dotenv import load_dotenv

load_dotenv()

log = logging.getLogger("live-dj.spotify")

client_id = os.getenv("SPOTIFY_CLIENT_ID")
client_secret = os.getenv("SPOTIFY_CLIENT_SECRET")

sp = None
if client_id and client_secret:
    try:
        import spotipy
        from spotipy.oauth2 import SpotifyClientCredentials
        sp = spotipy.Spotify(auth_manager=SpotifyClientCredentials(client_id=client_id, client_secret=client_secret))
        log.info("Spotify API initialized with Client Credentials")
    except Exception as e:
        log.warning(f"Failed to initialize Spotify client: {e}")

FALLBACK_PLAYLISTS = {
    "dream pop": "37i9dQZF1DX6bLhgA2o6xM",
    "lofi": "37i9dQZF1DX8Ueb2C1yko1",
    "chill": "37i9dQZF1DX4WYpdgoIcn6",
    "pop": "37i9dQZF1DXcBWIGoYBM5M",
    "synthwave": "37i9dQZF1DXdLEN7aqioXM",
    "rock": "37i9dQZF1DWXRGoXh2d6Wv",
    "hip hop": "37i9dQZF1DX0XUsuxWHRQd",
    "jazz": "37i9dQZF1DXbITWG1ZJKYt",
}

def search_playlist(mood: str) -> Dict[str, Any]:
    mood_clean = (mood or "dream pop").strip().lower()
    if sp:
        try:
            res = sp.search(q=mood_clean, type="playlist", limit=1)
            playlists = res.get("playlists", {}).get("items", [])
            if playlists:
                pl = playlists[0]
                playlist_id = pl["id"]
                return {
                    "id": playlist_id,
                    "title": pl.get("name", f"{mood} Playlist"),
                    "type": "playlist",
                    "embed_url": f"https://open.spotify.com/embed/playlist/{playlist_id}?utm_source=generator&autoplay=1",
                    "spotify_url": pl.get("external_urls", {}).get("spotify", f"https://open.spotify.com/playlist/{playlist_id}"),
                    "uri": f"spotify:playlist:{playlist_id}"
                }
        except Exception as e:
            log.error(f"Error searching Spotify playlist: {e}")

    pl_id = FALLBACK_PLAYLISTS.get(mood_clean, "37i9dQZF1DX6bLhgA2o6xM")
    return {
        "id": pl_id,
        "title": f"{mood_clean.title()} Playlist",
        "type": "playlist",
        "embed_url": f"https://open.spotify.com/embed/playlist/{pl_id}?utm_source=generator&autoplay=1",
        "spotify_url": f"https://open.spotify.com/playlist/{pl_id}",
        "uri": f"spotify:playlist:{pl_id}"
    }

def search_track(title: str) -> Dict[str, Any]:
    raw_clean = (title or "").strip()
    if not raw_clean:
        return {
            "id": "",
            "title": "Spotify Track",
            "artist": "Spotify Artist",
            "type": "track",
            "embed_url": "https://open.spotify.com/embed/track/0Xm3PXjA4kXu2GxBhkLk61?utm_source=generator&autoplay=1",
            "spotify_url": "https://open.spotify.com",
            "uri": ""
        }

    if sp:
        try:
            query = raw_clean.lower().replace("song", "").replace("play", "").replace("from spotify", "").replace("on spotify", "").strip()
            words = [w for w in query.split() if w not in ["from", "the", "a", "an", "in", "of"]]
            variations = [query, " ".join(words), query.replace("kutty", "kutti"), " ".join(words).replace("kutty", "kutti")]
            
            best_item = None
            for var in variations:
                if not var.strip():
                    continue
                res = sp.search(q=var, type="track", limit=5)
                items = res.get("tracks", {}).get("items", [])
                if items:
                    for it in items:
                        name_lower = it.get("name", "").lower()
                        album_lower = it.get("album", {}).get("name", "").lower()
                        if any(w in name_lower or w in album_lower for w in words if len(w) > 2):
                            best_item = it
                            break
                    if not best_item:
                        best_item = items[0]
                    break
            
            if best_item:
                track_id = best_item["id"]
                artists = ", ".join([a["name"] for a in best_item.get("artists", [])])
                track_name = best_item.get("name", raw_clean)
                return {
                    "id": track_id,
                    "title": track_name,
                    "artist": artists,
                    "type": "track",
                    "embed_url": f"https://open.spotify.com/embed/track/{track_id}?utm_source=generator&autoplay=1",
                    "spotify_url": best_item.get("external_urls", {}).get("spotify", f"https://open.spotify.com/track/{track_id}"),
                    "uri": f"spotify:track:{track_id}"
                }
        except Exception as e:
            log.error(f"Error searching Spotify track '{raw_clean}': {e}")

    return {
        "id": "",
        "title": raw_clean,
        "artist": "Spotify Artist",
        "type": "track",
        "embed_url": f"https://open.spotify.com/embed/track/0Xm3PXjA4kXu2GxBhkLk61?utm_source=generator&autoplay=1",
        "spotify_url": f"https://open.spotify.com/search/{raw_clean}",
        "uri": ""
    }

def set_spotify_volume(pct: int):
    """Set active Spotify player volume."""
    if sp:
        try:
            sp.volume(max(0, min(100, int(pct))))
        except Exception as e:
            log.warning(f"Failed to set Spotify volume: {e}")
