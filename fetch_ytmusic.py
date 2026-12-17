"""Look up each song on YouTube Music and save the matches to ytmusic_links.yaml.

For every song in glee_songs.yaml this searches YouTube Music twice:
  - the Glee Cast recording ("glee")
  - the original artist's recording ("original")
A result only counts if its title matches the song title, and (for the Glee
version) if "Glee Cast" is one of the artists. Songs with no match get null,
and the app hides the link for them.

Results are cached in ytmusic_links.yaml, so the script can be stopped and
re-run; only songs not yet looked up are searched. Pass --refresh to redo all.

    uv run python fetch_ytmusic.py
"""

import re
import sys
import time
import unicodedata

import yaml
from ytmusicapi import YTMusic

SONGS_PATH = "glee_songs.yaml"
LINKS_PATH = "ytmusic_links.yaml"
DELAY = 0.3  # seconds between searches


def song_key(song: dict) -> str:
    return f"{song['title']}|{song.get('original') or ''}"


def normalize(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    s = s.lower()
    s = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", s)  # (Glee Cast Version), [Live] ...
    s = re.sub(r"\s+-\s+.*$", "", s)  # "Song - Remastered 2011"
    s = s.replace("&", "and")
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def title_matches(wanted: str, found: str) -> bool:
    a, b = normalize(wanted), normalize(found)
    if not a or not b:
        return False
    if a == b:
        return True
    # Mashups ("Halo / Walking on Sunshine"): compare without separators.
    return a.replace(" ", "") == b.replace(" ", "")


def find(yt: YTMusic, query: str, title: str, artist_check) -> str | None:
    for attempt in range(4):
        try:
            results = yt.search(query, filter="songs", limit=10)
            break
        except Exception as e:  # network hiccup, rate limit, parse error
            print(f"  ! search failed for {query!r} (attempt {attempt + 1}): {e}", file=sys.stderr)
            if attempt == 3:
                raise
            time.sleep(5 * 2**attempt)
    for r in results:
        artists = [a.get("name", "") for a in r.get("artists") or []]
        if r.get("videoId") and title_matches(title, r.get("title", "")) and artist_check(artists):
            return r["videoId"]
    return None


def is_glee(artists: list[str]) -> bool:
    return any("glee" in a.lower() for a in artists)


def original_check(artists: list[str]) -> bool:
    # The "original" column is sometimes a musical or film (e.g. "Oliver!")
    # rather than an artist, so accept any non-Glee artist; the search query
    # already includes the original name to rank the right recording first.
    return not is_glee(artists)


def lookup(yt: YTMusic, song: dict) -> dict:
    title = song["title"]
    original = song.get("original") or ""
    glee = find(yt, f"Glee Cast {title}", title, is_glee)
    time.sleep(DELAY)
    orig = find(yt, f"{title} {original}".strip(), title, original_check)
    time.sleep(DELAY)
    return {"glee": glee, "original": orig}


def main() -> None:
    refresh = "--refresh" in sys.argv
    with open(SONGS_PATH, encoding="utf-8") as f:
        songs = yaml.safe_load(f)
    try:
        with open(LINKS_PATH, encoding="utf-8") as f:
            links = yaml.safe_load(f) or {}
    except FileNotFoundError:
        links = {}
    if refresh:
        links = {}

    todo = []
    seen = set()
    for s in songs:
        k = song_key(s)
        if k not in links and k not in seen:
            seen.add(k)
            todo.append(s)
    print(f"{len(todo)} songs to look up ({len(links)} cached)")

    yt = YTMusic()
    try:
        for i, s in enumerate(todo, 1):
            links[song_key(s)] = lookup(yt, s)
            r = links[song_key(s)]
            print(f"[{i}/{len(todo)}] {s['title']}: glee={'✓' if r['glee'] else '✗'} original={'✓' if r['original'] else '✗'}")
            if i % 25 == 0:
                save(links)
    finally:
        save(links)

    found = sum(1 for v in links.values() if v["glee"])
    print(f"Glee Cast version found for {found}/{len(links)} songs")


def save(links: dict) -> None:
    with open(LINKS_PATH, "w", encoding="utf-8") as f:
        yaml.safe_dump(links, f, sort_keys=True, allow_unicode=True)


if __name__ == "__main__":
    main()
