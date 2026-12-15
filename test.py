import os
import io
import re
import time
import requests
import pandas as pd
import yaml

SEASON_URLS = [
    "https://en.wikipedia.org/wiki/List_of_songs_in_Glee_season_1",
    "https://en.wikipedia.org/wiki/List_of_songs_in_Glee_season_2",
    "https://en.wikipedia.org/wiki/List_of_songs_in_Glee_season_3",
    "https://en.wikipedia.org/wiki/List_of_songs_in_Glee_season_4",
    "https://en.wikipedia.org/wiki/List_of_songs_in_Glee_season_5",
    "https://en.wikipedia.org/wiki/List_of_songs_in_Glee_season_6",
]

HEADERS = {
    # Put something responsible here (project name + contact is best practice)
    "User-Agent": f"glee-yaml-generator/0.1 (contact: {os.environ.get('SCRAPER_CONTACT', 'unset')})",
    "Accept-Language": "en",
}

def clean_text(x: str) -> str:
    if x is None:
        return ""
    x = str(x)
    x = re.sub(r"\[[^\]]+\]", "", x)
    x = re.sub(r"\s+", " ", x).strip()
    return x

def split_performers(performed_by: str) -> list[str]:
    s = clean_text(performed_by)
    s = s.replace(" featuring ", " feat. ")
    s = re.sub(r"\s+with\s+", ", ", s, flags=re.I)
    s = re.sub(r"\s+and\s+", ", ", s, flags=re.I)
    parts = [p.strip(" –-") for p in s.split(",") if p.strip()]
    seen, out = set(), []
    for p in parts:
        if p not in seen:
            seen.add(p)
            out.append(p)
    return out

def fetch_html(url: str) -> str:
    r = requests.get(url, headers=HEADERS, timeout=30)
    if r.status_code != 200:
        raise RuntimeError(f"HTTP {r.status_code} fetching {url}")
    return r.text

def scrape_season(url: str, season_num: int) -> list[dict]:
    html = fetch_html(url)
    tables = pd.read_html(io.StringIO(html))

    songs = []
    for t in tables:
        cols = [clean_text(c).lower() for c in t.columns]
        if "performed by" in cols and ("title" in cols or "song" in cols):
            colmap = {str(c).lower(): c for c in t.columns}
            title_col = colmap.get("title") or colmap.get("song")
            orig_col = colmap.get("version covered") or colmap.get("original artist") or colmap.get("artist")
            perf_col = colmap.get("performed by")
            ep_col = colmap.get("episode")

            for _, row in t.iterrows():
                title = clean_text(row.get(title_col))
                if not title:
                    continue
                original = clean_text(row.get(orig_col)) if orig_col else ""
                performed_by = clean_text(row.get(perf_col))
                episode = clean_text(row.get(ep_col)) if ep_col else ""

                songs.append({
                    "title": title.strip('"'),
                    "original": original,
                    "season": season_num,
                    "episode": episode,
                    "performers": split_performers(performed_by),
                    "performed_by_raw": performed_by,
                    "source": url,
                })
            break

    return songs

def main():
    all_songs = []
    for i, url in enumerate(SEASON_URLS, start=1):
        all_songs.extend(scrape_season(url, i))
        time.sleep(1.0)  # be polite to Wikimedia

    with open("glee_songs.yaml", "w", encoding="utf-8") as f:
        yaml.safe_dump(all_songs, f, sort_keys=False, allow_unicode=True)

    print(f"Wrote {len(all_songs)} entries to glee_songs.yaml")

if __name__ == "__main__":
    main()
