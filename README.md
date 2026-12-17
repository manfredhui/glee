# Glee Song Search

Search every song performed across all 6 seasons of Glee by title, performer, or original artist.

Run locally:

```
uv run streamlit run app.py
```

## Listening on YouTube Music

Each song links to the Glee Cast recording and the original recording on YouTube Music. The links come from `ytmusic_links.yaml`, built by searching YouTube Music for every song; a link only appears when a result's title matches the song (and, for the Glee version, the artist is Glee Cast). To rebuild it:

```
uv run python fetch_ytmusic.py            # only looks up songs not yet cached
uv run python fetch_ytmusic.py --refresh  # looks up everything again
```

If a link points to the wrong recording, fix it in `ytmusic_overrides.yaml` (instructions are at the top of that file). The script never touches that file, and the app picks up edits when you refresh the page.

## Data and license

Song data in `glee_songs.yaml` comes from Wikipedia's "List of songs in Glee" pages and is available under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Each entry links to its source page.

The code is released under the MIT License (see `LICENSE`).

This is an unofficial fan project, not affiliated with Fox or the makers of Glee. "Glee" is a trademark of its owner.
