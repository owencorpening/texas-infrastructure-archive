#!/usr/bin/env python3
"""
Write outputs/maps/houston_historic_roads.html: old Houston roads over today's map, with the 1967 survey sheets on top.

    .venv/bin/python scripts/generate_houston_map.py

Needs folium. The sheets come from scripts/make_houston_sheets.py, the roads from scripts/make_houston_roads.py.
"""

import html
import json
import os

import folium

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROADS_PATH = os.path.join(REPO, "data", "geojson", "houston_historic_roads.geojson")
SHEETS = os.path.join(REPO, "outputs", "georeferenced", "19670000_houston-1967_overlay.webp")
OUT = os.path.join(REPO, "outputs", "maps", "houston_historic_roads.html")
SHEETS_BOUNDS = [(29.75, -95.5), (29.875, -95.25)]
FRAME = [(29.70, -95.52), (29.81, -95.29)]
COLORS = {
    "San Felipe Road": "#b3001b", "Washington Avenue": "#0b4fb3", "Hempstead Road": "#0a8a9c", "Westheimer Road": "#7a1fa2",
    "Katy Road": "#1b7a2f", "Telephone Road": "#c25a00", "Post Oak Boulevard": "#6b4a1e", "Old Spanish Trail": "#444444",
}


def background():
    from generate_output_maps import BACKGROUND  # the same background as the other maps
    return BACKGROUND


def popup(known):
    def link(address, text):
        return f'<a href="{html.escape(address)}" target="_blank" rel="noopener">{html.escape(text)}</a>'
    return "<br>".join([
        f"<b>{html.escape(known['road'])}</b> ({html.escape(known['name'].split(': ', 1)[1])})",
        html.escape(known["origin"]),
        f"Source: {link(known['source_url'], known['source'])}",
        f"<b>First appears:</b> {html.escape(known['first_year'])}. {html.escape(known['first_year_basis'])}.",
        f"<b>Line:</b> {html.escape(known['alignment'])}. {link(known['line_source_url'], known['line_source'])}.",
        f"<i>{html.escape(known['confidence'])}.</i>"])


def main():
    with open(ROADS_PATH, encoding="utf-8") as f:
        features = json.load(f)["features"]
    m = folium.Map(location=[29.76, -95.41], zoom_start=12, tiles=None, zoom_snap=0.5)
    folium.TileLayer(**background()).add_to(m)
    folium.map.CustomPane("old-map", z_index=350).add_to(m)
    folium.raster_layers.ImageOverlay(
        image=SHEETS, bounds=SHEETS_BOUNDS, opacity=0.55, pane="old-map", pixelated=False,
        name="1967 survey map (see-through)", attribution="1967 map: U.S. Geological Survey").add_to(m)
    for road, color in COLORS.items():
        layer = folium.FeatureGroup(name=road)
        for feature in features:
            if feature["properties"]["road"] != road:
                continue
            dashes = None if feature["properties"]["alignment"].startswith("Traced") else "9 7"
            for style in ({"color": "white", "weight": 9, "opacity": 0.85}, {"color": color, "weight": 5, "dashArray": dashes}):
                folium.GeoJson(feature["geometry"], style_function=lambda _, style=style: style,
                               popup=folium.Popup(popup(feature["properties"]), max_width=340, max_height=300)).add_to(layer)
        layer.add_to(m)
    m.fit_bounds(FRAME)
    folium.LayerControl(collapsed=True).add_to(m)
    rows = "".join(f'''
      <div style="margin-top: 4px; padding-left: 34px; position: relative;">
        <span style="position: absolute; left: 0; top: 7px; width: 26px; border-top: 4px solid {color};"></span>{road}</div>'''
                   for road, color in COLORS.items())
    m.get_root().html.add_child(folium.Element(f'''
    <details open id="legend" style="position: fixed; bottom: 26px; left: 10px; z-index: 9999; max-width: min(290px, calc(100vw - 48px));
                background: white; padding: 10px 14px; border-radius: 6px;
                box-shadow: 0 1px 4px rgba(0,0,0,0.3); font: 12px/1.4 sans-serif;">
      <summary style="font-size: 15px; font-weight: bold; cursor: pointer;">Houston's Old Roads</summary>{rows}
      <div style="margin-top: 8px; color: #555;">Solid lines are traced from maps of 1915 and 1922; dashed ones follow today's street.
        Old Spanish Trail is here because of its name: it never was a Spanish trail. The 1967 map stops at 29.75° north,
        so it leaves out Westheimer and Uptown. Click a road for its story.</div>
    </details>
    <script>if (innerWidth < 600) document.getElementById("legend").open = false;</script>'''))
    m.save(OUT)


if __name__ == "__main__":
    main()
