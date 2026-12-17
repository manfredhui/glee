import os
from urllib.parse import parse_qs, urlparse

import pandas as pd
import streamlit as st
import yaml

DATA_PATH = "glee_songs.yaml"
LINKS_PATH = "ytmusic_links.yaml"
OVERRIDES_PATH = "ytmusic_overrides.yaml"
YTM_URL = "https://music.youtube.com/watch?v="

st.set_page_config(page_title="Glee Song Search", page_icon="🎤", layout="wide")


def read_yaml(path: str, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or default
    except FileNotFoundError:
        return default


def to_url(value) -> str | None:
    """Accept a bare video ID or a full YouTube / YouTube Music link."""
    if not value:
        return None
    value = str(value).strip()
    if "://" not in value:
        return f"{YTM_URL}{value}"
    query = parse_qs(urlparse(value).query)
    if "v" in query:  # drop share tracking like &si=...
        return f"{YTM_URL}{query['v'][0]}"
    return value


def mtime(path: str) -> float:
    return os.path.getmtime(path) if os.path.exists(path) else 0.0


@st.cache_data
def load_songs(path: str, mtimes: tuple) -> pd.DataFrame:
    songs = read_yaml(path, [])
    df = pd.DataFrame(songs)
    df["performers_display"] = df["performers"].apply(lambda p: ", ".join(p) if isinstance(p, list) else "")

    # YouTube Music matches built by fetch_ytmusic.py, with hand-made fixes from
    # ytmusic_overrides.yaml on top. No match -> no link.
    links = read_yaml(LINKS_PATH, {})
    overrides = read_yaml(OVERRIDES_PATH, {})
    keys = df["title"] + "|" + df["original"].fillna("")
    episode_keys = keys + "|" + df["episode"].fillna("")
    performance_keys = episode_keys + "|" + df["performed_by_raw"].fillna("")

    def url(key: str, episode_key: str, performance_key: str, which: str):
        # Most specific override wins (one performance, then one episode, then
        # the whole song). An override wins even when null, which hides the link.
        for k in (performance_key, episode_key, key):
            override = overrides.get(k) or {}
            if which in override:
                return to_url(override[which])
        return to_url((links.get(key) or {}).get(which))

    for which in ("glee", "original"):
        df[f"{which}_url"] = [
            url(k, ek, pk, which) for k, ek, pk in zip(keys, episode_keys, performance_keys)
        ]
    return df


# Passing the files' modification times reloads the data whenever one is edited.
df = load_songs(DATA_PATH, tuple(mtime(p) for p in (DATA_PATH, LINKS_PATH, OVERRIDES_PATH)))

st.title("🎤 Glee Song Search")
st.caption(f"{len(df)} songs performed across all 6 seasons — search by performer, original artist, or title.")

col1, col2 = st.columns([3, 1])
with col1:
    query = st.text_input(
        "Search",
        placeholder="Search by song title, performer, or original artist…",
        label_visibility="collapsed",
    )
with col2:
    seasons = st.multiselect(
        "Season",
        options=sorted(df["season"].unique()),
        label_visibility="collapsed",
        placeholder="All seasons",
    )

only_playable = st.toggle("Only songs with the Glee version on YouTube Music")

filtered = df

if only_playable:
    filtered = filtered[filtered["glee_url"].notna()]

if seasons:
    filtered = filtered[filtered["season"].isin(seasons)]

if query:
    q = query.strip().lower()
    mask = (
        filtered["title"].str.lower().str.contains(q, na=False)
        | filtered["original"].str.lower().str.contains(q, na=False)
        | filtered["performers_display"].str.lower().str.contains(q, na=False)
    )
    filtered = filtered[mask]

st.write(f"**{len(filtered)}** result{'s' if len(filtered) != 1 else ''}")

display_df = filtered.rename(
    columns={
        "title": "Song",
        "original": "Original Artist",
        "performers_display": "Performed By",
        "season": "Season",
        "episode": "Episode",
        "glee_url": "Glee Version",
        "original_url": "Original",
    }
)[["Song", "Glee Version", "Original Artist", "Original", "Performed By", "Season", "Episode"]].reset_index(drop=True)

st.dataframe(
    display_df,
    width="stretch",
    height=650,
    column_config={
        "Glee Version": st.column_config.LinkColumn(
            help="Listen to the Glee Cast recording on YouTube Music", display_text="▶ Listen"
        ),
        "Original": st.column_config.LinkColumn(
            help="Listen to the original recording on YouTube Music", display_text="▶ Listen"
        ),
    },
)

st.caption(
    "Song data from [Wikipedia](https://en.wikipedia.org/wiki/Lists_of_songs_in_Glee), "
    "licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). "
    "Unofficial fan project, not affiliated with Fox or the makers of Glee."
)
