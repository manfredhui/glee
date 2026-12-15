import pandas as pd
import streamlit as st
import yaml

DATA_PATH = "glee_songs.yaml"

st.set_page_config(page_title="Glee Song Search", page_icon="🎤", layout="wide")


@st.cache_data
def load_songs(path: str) -> pd.DataFrame:
    with open(path, "r", encoding="utf-8") as f:
        songs = yaml.safe_load(f)
    df = pd.DataFrame(songs)
    df["performers_display"] = df["performers"].apply(lambda p: ", ".join(p) if isinstance(p, list) else "")
    return df


df = load_songs(DATA_PATH)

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

filtered = df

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
    }
)[["Song", "Original Artist", "Performed By", "Season", "Episode"]].reset_index(drop=True)

st.dataframe(display_df, use_container_width=True, height=650)

st.caption(
    "Song data from [Wikipedia](https://en.wikipedia.org/wiki/Lists_of_songs_in_Glee), "
    "licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). "
    "Unofficial fan project, not affiliated with Fox or the makers of Glee."
)
