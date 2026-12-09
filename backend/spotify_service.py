"""Spotify & Calming Music Service for Friday AI Voice Assistant.

Resolves Spotify tracks and playlists with smart query ranking, curated relaxation
and focus catalogs, track rotation, and stateful tracking of currently playing music.
"""
import os
import re
import logging
from typing import Dict, Any, Optional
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
        log.warning("Failed to initialize Spotify client: %s", e)

# Curated High-Fidelity Relaxation & Focus Catalog
CALM_RELAXATION_CATALOG = [
    {
        "id": "6kkwzBUtN51dcX9YEk5k2R",
        "title": "Weightless",
        "artist": "Marconi Union",
        "genre": "Ambient Sound Therapy / Proven Stress Relief",
        "mood": "calm_stress_relief",
        "embed_url": "https://open.spotify.com/embed/track/6kkwzBUtN51dcX9YEk5k2R?utm_source=generator&autoplay=1",
        "spotify_url": "https://open.spotify.com/track/6kkwzBUtN51dcX9YEk5k2R"
    },
    {
        "id": "6y14eL8vHQuaAMx0xoc1qA",
        "title": "River Flows in You",
        "artist": "Yiruma",
        "genre": "Peaceful Piano Solo",
        "mood": "peaceful_piano",
        "embed_url": "https://open.spotify.com/embed/track/6y14eL8vHQuaAMx0xoc1qA?utm_source=generator&autoplay=1",
        "spotify_url": "https://open.spotify.com/track/6y14eL8vHQuaAMx0xoc1qA"
    },
    {
        "id": "1BncfTToHYwxyOxC9vUQ9X",
        "title": "Experience",
        "artist": "Ludovico Einaudi",
        "genre": "Neoclassical / Emotional Grounding",
        "mood": "emotional_focus",
        "embed_url": "https://open.spotify.com/embed/track/1BncfTToHYwxyOxC9vUQ9X?utm_source=generator&autoplay=1",
        "spotify_url": "https://open.spotify.com/track/1BncfTToHYwxyOxC9vUQ9X"
    },
    {
        "id": "6N7gsq9tsvFnZ93cvmsMVZ",
        "title": "Clair de Lune",
        "artist": "Claude Debussy (Martin Jones)",
        "genre": "Classical Calming Masterpiece",
        "mood": "calm_stress_relief",
        "embed_url": "https://open.spotify.com/embed/track/6N7gsq9tsvFnZ93cvmsMVZ?utm_source=generator&autoplay=1",
        "spotify_url": "https://open.spotify.com/track/6N7gsq9tsvFnZ93cvmsMVZ"
    },
    {
        "id": "0hNdu5xjlPp0qn7hWqG1gB",
        "title": "Sunset Lover",
        "artist": "Petit Biscuit",
        "genre": "Chill Melodic Electronic",
        "mood": "chill_relax",
        "embed_url": "https://open.spotify.com/embed/track/0hNdu5xjlPp0qn7hWqG1gB?utm_source=generator&autoplay=1",
        "spotify_url": "https://open.spotify.com/track/0hNdu5xjlPp0qn7hWqG1gB"
    },
    {
        "id": "2dpaYNEQsvot49lbsyevRY",
        "title": "Nenjukkul Peidhidum (Instrumental Acoustic)",
        "artist": "Harris Jayaraj (Acoustic Guitar Tribute)",
        "genre": "Tamil Acoustic Guitar Melody",
        "mood": "tamil_acoustic",
        "embed_url": "https://open.spotify.com/embed/track/2dpaYNEQsvot49lbsyevRY?utm_source=generator&autoplay=1",
        "spotify_url": "https://open.spotify.com/track/2dpaYNEQsvot49lbsyevRY"
    },
    {
        "id": "0Xm3PXjA4kXu2GxBhkLk61",
        "title": "Acoustic Breeze",
        "artist": "Benjamin Tissot",
        "genre": "Warm Acoustic Guitar & Whistle",
        "mood": "acoustic_guitar",
        "embed_url": "https://open.spotify.com/embed/track/0Xm3PXjA4kXu2GxBhkLk61?utm_source=generator&autoplay=1",
        "spotify_url": "https://open.spotify.com/track/0Xm3PXjA4kXu2GxBhkLk61"
    },
    {
        "id": "4VqPOruhp5EdPBeR92t6lQ",
        "title": "Comptine d'un autre été, l'après-midi",
        "artist": "Yann Tiersen",
        "genre": "Peaceful French Accordion & Piano",
        "mood": "peaceful_piano",
        "embed_url": "https://open.spotify.com/embed/track/4VqPOruhp5EdPBeR92t6lQ?utm_source=generator&autoplay=1",
        "spotify_url": "https://open.spotify.com/track/4VqPOruhp5EdPBeR92t6lQ"
    }
]

FALLBACK_PLAYLISTS = {
    "dream pop": {"id": "37i9dQZF1DX6bLhgA2o6xM", "title": "Dream Pop Essentials"},
    "lofi": {"id": "37i9dQZF1DX8Ueb2C1yko1", "title": "Lo-Fi Beats for Focus & Coding"},
    "chill": {"id": "37i9dQZF1DX4WYpdgoIcn6", "title": "Chill Hits"},
    "calm": {"id": "37i9dQZF1DX3Ogo9pFvBkY", "title": "Peaceful Piano & Stress Relief"},
    "relax": {"id": "37i9dQZF1DWZqd5JICZI0u", "title": "Peaceful Acoustic & Gentle Melodies"},
    "tension": {"id": "37i9dQZF1DX3Ogo9pFvBkY", "title": "Deep Calming & Stress Relief Piano"},
    "pop": {"id": "37i9dQZF1DXcBWIGoYBM5M", "title": "Today's Top Hits"},
    "synthwave": {"id": "37i9dQZF1DXdLEN7aqioXM", "title": "Synthwave Retro Beats"},
    "rock": {"id": "37i9dQZF1DWXRGoXh2d6Wv", "title": "Rock Classics"},
    "hip hop": {"id": "37i9dQZF1DX0XUsuxWHRQd", "title": "Hip Hop Central"},
    "jazz": {"id": "37i9dQZF1DXbITWG1ZJKYt", "title": "Coffee Table Jazz"},
}

# Stateful memory of active song
CURRENT_PLAYING_INFO: Dict[str, Any] = {
    "title": "None",
    "artist": "None",
    "genre": "None",
    "type": "none",
    "embed_url": "",
    "spotify_url": "",
    "active": False
}

_relaxation_rotation_idx = 0


def get_currently_playing_info() -> Dict[str, Any]:
    """Retrieve full metadata for the currently active track or playlist."""
    return dict(CURRENT_PLAYING_INFO)


def _get_next_calm_track(query: str = "") -> Dict[str, Any]:
    """Rotate through diverse calming tracks so Friday never repeats the same track consecutively."""
    global _relaxation_rotation_idx
    q = (query or "").lower()

    filtered = CALM_RELAXATION_CATALOG
    if "piano" in q:
        filtered = [t for t in CALM_RELAXATION_CATALOG if "piano" in t["genre"].lower()]
    elif "guitar" in q or "acoustic" in q:
        filtered = [t for t in CALM_RELAXATION_CATALOG if "guitar" in t["genre"].lower() or "acoustic" in t["genre"].lower()]
    elif "tamil" in q or "rahman" in q:
        filtered = [t for t in CALM_RELAXATION_CATALOG if "tamil" in t["genre"].lower()]

    if not filtered:
        filtered = CALM_RELAXATION_CATALOG

    track = filtered[_relaxation_rotation_idx % len(filtered)]
    _relaxation_rotation_idx = (_relaxation_rotation_idx + 1) % len(filtered)
    return track


def search_playlist(mood: str) -> Dict[str, Any]:
    """Find a Spotify playlist by mood or vibe."""
    mood_clean = (mood or "lofi").strip().lower()

    # Dynamic mood normalization
    target_key = "lofi"
    for k in FALLBACK_PLAYLISTS:
        if k in mood_clean:
            target_key = k
            break
    if any(w in mood_clean for w in ["tension", "calm", "relax", "stress", "peace", "அமைதி", "ரிலாக்ஸ்"]):
        target_key = "calm"

    if sp:
        try:
            res = sp.search(q=mood_clean, type="playlist", limit=1)
            playlists = res.get("playlists", {}).get("items", [])
            if playlists:
                pl = playlists[0]
                playlist_id = pl["id"]
                track_res = {
                    "id": playlist_id,
                    "title": pl.get("name", f"{mood.title()} Playlist"),
                    "artist": "Spotify Curated",
                    "type": "playlist",
                    "genre": mood_clean.title(),
                    "embed_url": f"https://open.spotify.com/embed/playlist/{playlist_id}?utm_source=generator&autoplay=1",
                    "spotify_url": pl.get("external_urls", {}).get("spotify", f"https://open.spotify.com/playlist/{playlist_id}"),
                    "uri": f"spotify:playlist:{playlist_id}",
                    "source": "spotify",
                    "active": True
                }
                CURRENT_PLAYING_INFO.update(track_res)
                return track_res
        except Exception as e:
            log.warning("Spotify playlist search unavailable (%s). Falling back for '%s'", e, mood_clean)

    # If the user asked for regional/custom playlists (Tamil, Telugu, Hindi, custom artist) and Spotify failed:
    if target_key not in FALLBACK_PLAYLISTS or any(k in mood_clean for k in ["tamil", "telugu", "hindi", "kuthu", "hits", "songs"]):
        from backend.web_controller import open_youtube_search
        import urllib.parse
        search_query = f"{mood_clean} playlist songs"
        try:
            open_youtube_search(search_query)
        except Exception:
            pass
        encoded = urllib.parse.quote(search_query)
        yt_url = f"https://www.youtube.com/results?search_query={encoded}"
        track_res = {
            "id": "youtube",
            "title": f"{mood_clean.title()} Playlist",
            "artist": "YouTube Music",
            "type": "playlist",
            "genre": mood_clean.title(),
            "embed_url": "",
            "spotify_url": yt_url,
            "uri": yt_url,
            "source": "youtube",
            "active": True
        }
        CURRENT_PLAYING_INFO.update(track_res)
        return track_res

    pl_info = FALLBACK_PLAYLISTS.get(target_key, FALLBACK_PLAYLISTS["calm"])
    pl_id = pl_info["id"]
    track_res = {
        "id": pl_id,
        "title": pl_info["title"],
        "artist": "Spotify Curated",
        "type": "playlist",
        "genre": target_key.title(),
        "embed_url": f"https://open.spotify.com/embed/playlist/{pl_id}?utm_source=generator&autoplay=1",
        "spotify_url": f"https://open.spotify.com/playlist/{pl_id}",
        "uri": f"spotify:playlist:{pl_id}",
        "active": True
    }
    CURRENT_PLAYING_INFO.update(track_res)
    return track_res


def search_track(title: str) -> Dict[str, Any]:
    """Find a specific track by name or mood.
    If a specific song is requested and Spotify is unavailable or blocked (HTTP 403),
    automatically falls back to YouTube / YouTube Music so the exact song is played.
    Cycles through curated relaxation tracks ONLY when general calm/peaceful music is requested.
    """
    raw_clean = (title or "").strip()
    lowered = raw_clean.lower()
    cleaned = re.sub(r"[^\w\s]", " ", lowered)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    # Detect calming / relaxation intent ONLY when explicitly requested as calm/peaceful/meditation,
    # or when asked for "different track" without a specific song title.
    calm_keywords = ["calm", "relax", "tension", "stress", "peace", "soothing", "meditation", "sleep", "அமைதி", "ரிலாக்ஸ்"]
    is_explicit_calm = any(w in cleaned for w in calm_keywords)
    is_different_request = any(w in cleaned for w in ["vera song", "different song", "another song", "வேற பாட்டு", "வேற சாங்", "next song"])

    # If user explicitly asked for calm/meditation, or asked for "different song":
    if is_explicit_calm or is_different_request:
        calm_track = _get_next_calm_track(cleaned)
        res = {
            "id": calm_track["id"],
            "title": calm_track["title"],
            "artist": calm_track["artist"],
            "type": "track",
            "genre": calm_track["genre"],
            "embed_url": calm_track["embed_url"],
            "spotify_url": calm_track["spotify_url"],
            "uri": f"spotify:track:{calm_track['id']}",
            "source": "curated_calm",
            "active": True
        }
        CURRENT_PLAYING_INFO.update(res)
        log.info("Loaded calm track: '%s' by %s (%s)", res["title"], res["artist"], res["genre"])
        return res

    # Resolve specific song aliases or extract the target title
    if "putta" in cleaned or "butta bomma" in cleaned:
        target_song = "Butta Bomma"
    elif "radhima" in cleaned or "rathamaarey" in cleaned or "rathama" in cleaned:
        target_song = "Rathamaarey"
    elif "rhythm of" in cleaned:
        target_song = "Rhythm of the Night"
    else:
        # Strip command verbs and wrappers from both ends
        s = re.sub(r"^(?:ask\s+youtube\s+to\s+play|can\s+you\s+ask\s+youtube\s+to\s+play|can\s+you\s+play\s+the|can\s+you\s+play|could\s+you\s+play|please\s+play|play\s+the|play\s+song|play|ask|podu|kottu|veyi)\s+", "", cleaned).strip()
        s = re.sub(r"^(?:youtube\s+la|youtube\s+il|in\s+youtube|on\s+youtube)\s+", "", s).strip()
        s = re.sub(r"\s+(?:on\s+youtube|in\s+youtube|from\s+youtube|youtube\s+la|youtube\s+il)$", "", s).strip()
        s = re.sub(r"\s+(?:song\s+kottu|paata\s+kottu|paata\s+veyi|song\s+podu|paatu\s+podu|song|track|paatu|paattu|paata|kottu|podu|veyi)$", "", s).strip()
        s = re.sub(r"^(?:song\s+kottu|paata\s+kottu|paatu\s+podu|paata\s+podu|song|track|paatu|paata)\s*", "", s).strip()
        target_song = s.strip()

    # If query was generic like "song kottu" or "paatu podu" with no title:
    if not target_song:
        calm_track = _get_next_calm_track(cleaned)
        res = {
            "id": calm_track["id"],
            "title": calm_track["title"],
            "artist": calm_track["artist"],
            "type": "track",
            "genre": calm_track["genre"],
            "embed_url": calm_track["embed_url"],
            "spotify_url": calm_track["spotify_url"],
            "uri": f"spotify:track:{calm_track['id']}",
            "source": "curated_calm",
            "active": True
        }
        CURRENT_PLAYING_INFO.update(res)
        log.info("Loaded calm track for generic music command: '%s' by %s (%s)", res["title"], res["artist"], res["genre"])
        return res

    # Try Spotify if available
    if sp:
        try:
            query = target_song.replace("from spotify", "").replace("on spotify", "").strip()
            words = [w for w in query.split() if w not in ["from", "the", "a", "an", "in", "of"]]
            variations = [query, " ".join(words)]
            
            best_item = None
            for var in variations:
                if not var.strip():
                    continue
                s_res = sp.search(q=var, type="track", limit=5)
                items = s_res.get("tracks", {}).get("items", [])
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
                track_name = best_item.get("name", target_song.title())
                res = {
                    "id": track_id,
                    "title": track_name,
                    "artist": artists,
                    "type": "track",
                    "genre": "Spotify Stream",
                    "embed_url": f"https://open.spotify.com/embed/track/{track_id}?utm_source=generator&autoplay=1",
                    "spotify_url": best_item.get("external_urls", {}).get("spotify", f"https://open.spotify.com/track/{track_id}"),
                    "uri": f"spotify:track:{track_id}",
                    "source": "spotify",
                    "active": True
                }
                CURRENT_PLAYING_INFO.update(res)
                return res
        except Exception as e:
            log.warning("Spotify search unavailable (%s). Falling back seamlessly to YouTube for '%s'", e, target_song)

    # Seamless YouTube / Web Music playback fallback for any requested song
    from backend.web_controller import open_youtube_search
    import urllib.parse

    search_query = f"{target_song} song" if "song" not in target_song.lower() else target_song
    try:
        open_youtube_search(search_query)
    except Exception as yt_err:
        log.warning("Could not launch YouTube search: %s", yt_err)

    encoded = urllib.parse.quote(search_query)
    yt_url = f"https://www.youtube.com/results?search_query={encoded}"
    res = {
        "id": "youtube",
        "title": target_song.title(),
        "artist": "YouTube Music",
        "type": "track",
        "genre": "YouTube Stream",
        "embed_url": "",
        "spotify_url": yt_url,
        "uri": yt_url,
        "source": "youtube",
        "active": True
    }
    CURRENT_PLAYING_INFO.update(res)
    log.info("Opened requested song '%s' on YouTube (active playback)", target_song)
    return res



def set_spotify_volume(pct: int):
    """Set active Spotify player volume."""
    if sp:
        try:
            sp.volume(max(0, min(100, int(pct))))
        except Exception as e:
            log.warning("Failed to set Spotify volume: %s", e)
