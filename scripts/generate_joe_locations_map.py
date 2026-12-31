#!/usr/bin/env python3
"""
Generate a statewide map of Joe's Texas locations of interest, from
data/geojson/joe_texas_locations.geojson and joe_family_wagon_route.geojson
(read-only), for Owen's genealogy / oral-history project.

Writes static (PNG/SVG) and interactive (HTML) artifacts to outputs/maps/.

Notes:
  Like scripts/generate_output_maps.py, this environment has no live basemap-tile
  access, so the static PNG/SVG map draws a schematic Texas state outline (hand-placed
  boundary vertices from general geographic knowledge, not a surveyed/authoritative
  boundary file) rather than a photographic basemap. It's for orientation only.

  The interactive HTML map (via folium/Leaflet) DOES reference a live USGS National Map
  tile layer, which loads in the viewer's own browser when the file is opened.
"""

import json
import os

import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.lines import Line2D
from shapely.geometry import Polygon
import folium

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(REPO, "data", "geojson")
OUT_DIR = os.path.join(REPO, "outputs", "maps")
os.makedirs(OUT_DIR, exist_ok=True)

JOE_PATH = os.path.join(DATA_DIR, "joe_texas_locations.geojson")
ROUTE_PATH = os.path.join(DATA_DIR, "joe_family_wagon_route.geojson")
ROUTE_COLOR = "#2b2b2b"
ROUTE_LABEL = "Wagon trip to Fredericksburg (approximate)"

# Background of the interactive maps. Not OpenStreetMap's own tiles: its tile policy requires a
# Referer, which a page opened from disk doesn't send, so every tile came back as "Access blocked".
# The National Map is in the public domain, needs no key, and asks only for this credit:
# https://www.usgs.gov/faqs/what-are-terms-uselicensing-map-services-and-data-national-map
BACKGROUND = {
    "tiles": "https://basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer/tile/{z}/{y}/{x}",
    "name": "USGS Topo (today)",
    "attr": 'Map services and data available from <a href="https://www.usgs.gov/programs/national-geospatial-program">'
            'U.S. Geological Survey, National Geospatial Program</a>',
    "max_native_zoom": 16,  # it has no closer tiles; past this the browser enlarges them
    "max_zoom": 18,
}

WGS84 = "EPSG:4326"
UTM14N = "EPSG:32614"

CATEGORY_COLORS = {
    "origin": "#8a5a2b",           # family-origin / roots locations
    "extended-family": "#2f6f4f",  # siblings / extended family
    "work": "#2c5f8a",             # work locations
    "trip": ROUTE_COLOR,           # stops on the wagon trip
}
CATEGORY_LABELS = {
    "origin": "Family origin",
    "extended-family": "Extended family",
    "work": "Work",
    "trip": "Wagon trip stop",
}

# Schematic Texas state outline (hand-placed vertices, WGS84 lon/lat).
# General-knowledge approximation for orientation only -- not a surveyed boundary.
TEXAS_OUTLINE = Polygon([
    (-103.05, 36.50), (-100.00, 36.50), (-100.00, 34.56), (-99.90, 34.40),
    (-98.50, 34.00), (-97.15, 33.85), (-96.50, 33.70), (-95.30, 33.85),
    (-94.30, 33.65), (-94.05, 32.00), (-93.80, 31.20), (-93.75, 30.30),
    (-93.85, 29.75), (-95.35, 28.95), (-96.80, 28.35), (-97.15, 27.85),
    (-97.40, 27.50), (-97.35, 26.10), (-99.50, 27.50), (-100.50, 28.70),
    (-102.30, 29.75), (-103.50, 29.30), (-104.90, 29.80), (-106.50, 31.75),
    (-106.62, 31.90), (-103.05, 31.98), (-103.05, 36.50),
])


def load_locations():
    gdf = gpd.read_file(JOE_PATH)
    if gdf.crs is None:
        gdf = gdf.set_crs(WGS84)
    # Points are drawn category by category, so one in no known category would
    # silently be left off the map.
    unknown = gdf[~gdf["category"].isin(list(CATEGORY_COLORS))]
    if len(unknown):
        raise SystemExit(f"no colour for the category of: {', '.join(unknown['name'])}. Add it to CATEGORY_COLORS.")
    return gdf


# Seven of the twelve locations cluster tightly around Austin/Bastrop County -- too close
# together to label on a statewide map. They get a zoomed inset instead.
AUSTIN_CLUSTER = {
    "Garfield, TX", "Govalle (Austin), TX", "Boggy Creek Farms area (Austin), TX",
    "Burleson Road (Austin), TX", "Bergstrom Air Force Base (Austin), TX", "Rosanky, TX",
    "Oak Hill (Austin), TX",
}
INSET_BOUNDS_WGS84 = (-97.95, 29.80, -97.15, 30.35)  # lon_min, lat_min, lon_max, lat_max (padded)


# Manual nudges for labels that would otherwise collide in the tight Austin-area inset.
LABEL_OFFSETS = {
    "Bergstrom Air Force Base (Austin), TX": (10, 10),
    "Burleson Road (Austin), TX": (-95, -8),
    "Garfield, TX": (10, -16),
    "Oak Hill (Austin), TX": (-30, -18),
}


def _plot_points(ax, sub_utm, label=True, markersize=110, fontsize=7.5):
    for cat, color in CATEGORY_COLORS.items():
        cat_sub = sub_utm[sub_utm["category"] == cat]
        if cat_sub.empty:
            continue
        cat_sub.plot(ax=ax, color=color, markersize=markersize, edgecolor="white", linewidth=1.4, zorder=4)
        if label:
            for _, row in cat_sub.iterrows():
                offset = LABEL_OFFSETS.get(row["name"], (7, 7))
                ax.annotate(row["name"], xy=(row.geometry.x, row.geometry.y), fontsize=fontsize,
                            fontweight="bold", color=color, xytext=offset, textcoords="offset points",
                            path_effects=[pe.withStroke(linewidth=3, foreground="white")], zorder=5)


def build_static():
    locs = load_locations()
    locs_utm = locs.to_crs(UTM14N)
    outline_utm = gpd.GeoDataFrame(geometry=[TEXAS_OUTLINE], crs=WGS84).to_crs(UTM14N)
    inset_box_utm = gpd.GeoDataFrame(
        geometry=[Polygon([
            (INSET_BOUNDS_WGS84[0], INSET_BOUNDS_WGS84[1]), (INSET_BOUNDS_WGS84[2], INSET_BOUNDS_WGS84[1]),
            (INSET_BOUNDS_WGS84[2], INSET_BOUNDS_WGS84[3]), (INSET_BOUNDS_WGS84[0], INSET_BOUNDS_WGS84[3]),
        ])], crs=WGS84,
    ).to_crs(UTM14N)

    route_utm = gpd.read_file(ROUTE_PATH).to_crs(UTM14N)

    is_cluster = locs_utm["name"].isin(AUSTIN_CLUSTER)
    main_pts = locs_utm[~is_cluster]
    cluster_pts = locs_utm[is_cluster]

    # Side-by-side layout: statewide map on the left, zoomed Austin-area detail on the
    # right, so the inset never sits on top of the region it's zooming into.
    fig = plt.figure(figsize=(15, 9), dpi=200)
    ax = fig.add_axes([0.03, 0.08, 0.53, 0.80])
    inset_ax = fig.add_axes([0.60, 0.08, 0.37, 0.80])

    ax.set_facecolor("#f4f1ea")
    outline_utm.plot(ax=ax, facecolor="#eae6da", edgecolor="#999999", linewidth=1.2, zorder=1)
    inset_box_utm.boundary.plot(ax=ax, color="#444444", linewidth=1.2, linestyle="--", zorder=3)

    for panel in (ax, inset_ax):
        route_utm.plot(ax=panel, color=ROUTE_COLOR, linewidth=1.8, linestyle="--", zorder=3)
    _plot_points(ax, main_pts, label=True)
    _plot_points(ax, cluster_pts, label=False, markersize=55)
    bx0, by0, bx1, by1 = inset_box_utm.total_bounds
    ax.annotate("Austin area\n(detail →)", xy=(bx1, (by0 + by1) / 2), fontsize=8, fontweight="bold",
                color="#444444", ha="left", va="center", xytext=(8, 0), textcoords="offset points",
                path_effects=[pe.withStroke(linewidth=3, foreground="white")], zorder=5)

    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.set_title("Statewide", fontsize=9.5, loc="left", color="#555555")

    # Inset: zoomed Austin-area cluster
    inset_ax.set_facecolor("#f4f1ea")
    outline_utm.plot(ax=inset_ax, facecolor="#eae6da", edgecolor="#999999", linewidth=1, zorder=1)
    _plot_points(inset_ax, cluster_pts, label=True, markersize=100, fontsize=8)
    xmin, ymin, xmax, ymax = inset_box_utm.total_bounds
    inset_ax.set_xlim(xmin, xmax)
    inset_ax.set_ylim(ymin, ymax)
    inset_ax.set_xticks([])
    inset_ax.set_yticks([])
    for spine in inset_ax.spines.values():
        spine.set_edgecolor("#444444")
        spine.set_linewidth(1.2)
    inset_ax.set_title("Austin area (detail)", fontsize=10, loc="left", color="#444444")

    for panel in (ax, inset_ax):  # GeoPandas names the axes, which mean nothing here
        panel.set_xlabel("")
        panel.set_ylabel("")

    fig.text(0.025, 0.965, "Joe's Texas — Locations of Interest", fontsize=17,
              fontweight="bold", ha="left", va="top")
    fig.text(0.025, 0.925, "Family origin, extended-family, and work locations, and a family wagon trip, from Owen's genealogy/oral-history project",
              fontsize=10, color="#555555", ha="left", va="top")

    legend_elems = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor=c, markersize=10, label=CATEGORY_LABELS[cat])
        for cat, c in CATEGORY_COLORS.items()
    ] + [Line2D([0], [0], color=ROUTE_COLOR, linewidth=1.8, linestyle="--", label=ROUTE_LABEL)]
    ax.legend(handles=legend_elems, loc="lower left", fontsize=9, frameon=True, framealpha=0.9)

    fig.text(0.01, 0.012,
             "Source: data/geojson/joe_texas_locations.geojson and joe_family_wagon_route.geojson (oral history, Owen's genealogy interviews with Joe). "
             "Wagon route traced on U.S. Geological Survey maps of 1894 to 1910; approximate. "
             "State outline is a schematic approximation, not a surveyed boundary.",
             fontsize=6.5, color="#777777", wrap=True)

    fig.savefig(os.path.join(OUT_DIR, "joe_texas_locations.png"), dpi=200, facecolor="white")
    fig.savefig(os.path.join(OUT_DIR, "joe_texas_locations.svg"), facecolor="white")
    plt.close(fig)


def popup_html(props):
    lines = [f"<b>{props.get('name', '')}</b>", f"Category: {CATEGORY_LABELS.get(props.get('category'), props.get('category', ''))}"]
    if props.get("note"):
        lines.append(props["note"])
    return "<br>".join(lines)


def route_popup(props):
    return "<br>".join([
        f"<b>{props.get('name', '')}</b>",
        props.get("story", ""),
        f"This part: about {props.get('miles', '')} miles. {props.get('trip_length', '')}",
        f"<i>{props.get('notes', '')} Confidence: {props.get('confidence', '')}</i>",
        f"Story: {props.get('source', '')}",
        f"Line: <a href=\"{props.get('line_source_url', '')}\">{props.get('line_source', '')}</a>",
    ])


def add_wagon_route(m, show=True):
    """The wagon trip as a layer. generate_output_maps.py uses it too."""
    layer = folium.FeatureGroup(name=ROUTE_LABEL, show=show)
    with open(ROUTE_PATH) as f:
        legs = json.load(f)["features"]
    for leg in legs:
        folium.PolyLine([(lat, lon) for lon, lat in leg["geometry"]["coordinates"]], color=ROUTE_COLOR, weight=4, opacity=0.85,
                        dash_array="10 6", popup=folium.Popup(route_popup(leg["properties"]), max_width=340, max_height=300)
                        ).add_to(layer)
    layer.add_to(m)


def build_interactive():
    with open(JOE_PATH) as f:
        gj = json.load(f)

    m = folium.Map(location=[31.0, -99.5], zoom_start=6, tiles=None)
    folium.TileLayer(**BACKGROUND).add_to(m)

    add_wagon_route(m)  # first, so the places lie on top
    for cat, color in CATEGORY_COLORS.items():
        layer = folium.FeatureGroup(name=CATEGORY_LABELS[cat])
        for feat in gj["features"]:
            if feat["properties"].get("category") != cat:
                continue
            lon, lat = feat["geometry"]["coordinates"]
            folium.CircleMarker(location=(lat, lon), radius=9, color="white", weight=1.5,
                                 fill=True, fill_color=color, fill_opacity=0.95,
                                 popup=folium.Popup(popup_html(feat["properties"]), max_width=320)).add_to(layer)
        layer.add_to(m)

    folium.LayerControl(collapsed=False).add_to(m)

    title_html = '''
    <div style="position: fixed; top: 10px; left: 60px; z-index: 9999;
                background: white; padding: 8px 14px; border-radius: 6px;
                box-shadow: 0 1px 4px rgba(0,0,0,0.3); font-family: sans-serif;">
      <b>Joe's Texas — Locations of Interest</b><br>
      <span style="font-size: 11px; color: #666;">Owen's genealogy/oral-history project — data/geojson/joe_texas_locations.geojson</span>
    </div>
    '''
    m.get_root().html.add_child(folium.Element(title_html))
    m.save(os.path.join(OUT_DIR, "joe_texas_locations.html"))


if __name__ == "__main__":
    build_static()
    build_interactive()
    print("Done. Files written to", OUT_DIR)
