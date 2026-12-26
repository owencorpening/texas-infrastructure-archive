#!/usr/bin/env python3
"""
Generate map artifacts from data/geojson/ for the Texas Infrastructure Archive.

Reads data/geojson/1839_austin_trails.geojson and data/geojson/colorado_river_dams.geojson
(read-only) and writes static (PNG/SVG) and interactive (HTML) map artifacts to outputs/maps/.

Notes on the "modern reference" layer:
  This environment has no live basemap-tile access, so the static PNG/SVG maps do not carry
  a photographic/street basemap. Instead they draw a small set of hand-placed modern reference
  corridors and landmarks (river/lake course, a few arterial roads, the Capitol) as a schematic
  overlay, in the same "planning-grade / approximate" spirit the repo already uses for its own
  digitized trail lines (see data/geojson/1839_austin_trails.geojson properties). These
  reference coordinates are general-knowledge landmark locations, not surveyed data, and are
  labeled as approximate everywhere they appear.

  The interactive HTML maps (via folium/Leaflet) DO reference a live OpenStreetMap tile layer.
  That tile layer loads in the viewer's own browser over the viewer's own network connection
  when the HTML file is opened -- it is not fetched at generation time.
"""

import json
import os

import geopandas as gpd
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.lines import Line2D
from shapely.geometry import LineString, Point
import folium

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(REPO, "data", "geojson")
OUT_DIR = os.path.join(REPO, "outputs", "maps")
os.makedirs(OUT_DIR, exist_ok=True)

TRAILS_PATH = os.path.join(DATA_DIR, "1839_austin_trails.geojson")
DAMS_PATH = os.path.join(DATA_DIR, "colorado_river_dams.geojson")

WGS84 = "EPSG:4326"
UTM14N = "EPSG:32614"  # meters, appropriate for Austin, TX -- used only for accurate scale bars

GENERATED_NOTE = (
    "Generated from data/geojson/ (read-only source). Modern reference corridors are "
    "schematic / approximate, not surveyed. See outputs/maps/index.md for methodology."
)

# ---------------------------------------------------------------------------
# Hand-placed modern reference layer (schematic, WGS84 lon/lat).
# These are general-knowledge landmark/corridor locations used only for visual
# orientation against the 1839 features, not survey-grade alignments.
# ---------------------------------------------------------------------------

CAPITOL = Point(-97.7404, 30.2747)

MODERN_RIVER = LineString([
    (-97.9056, 30.3886),  # Mansfield Dam / Lake Travis outlet
    (-97.8600, 30.3600),
    (-97.8200, 30.3300),
    (-97.7806, 30.2975),  # Tom Miller Dam site
    (-97.7660, 30.2760),
    (-97.7558, 30.2695),  # Shoal Creek confluence (georeferencing_guide.md GCP)
    (-97.7375, 30.2658),  # Waller Creek confluence (georeferencing_guide.md GCP)
    (-97.7150, 30.2600),
    (-97.6800, 30.2450),
])

LAKE_TRAVIS = LineString([
    (-97.9500, 30.4300),
    (-97.9200, 30.4100),
    (-97.9056, 30.3886),
])

MODERN_ROADS = {
    "MoPac (Loop 1)": LineString([(-97.7940, 30.4000), (-97.7900, 30.3400), (-97.7870, 30.2800), (-97.8020, 30.2200)]),
    "IH-35": LineString([(-97.7220, 30.4000), (-97.7400, 30.3200), (-97.7420, 30.2740), (-97.7300, 30.2100)]),
    "Riverside Dr / Burleson Rd": LineString([(-97.7431, 30.2672), (-97.7268, 30.2454), (-97.7039, 30.2155), (-97.6800, 30.1600)]),
    "Manor Rd / US 290": LineString([(-97.7200, 30.2850), (-97.7065, 30.2965), (-97.6890, 30.3085), (-97.6500, 30.3350)]),
}

LANDMARKS = {
    "Capitol Square": CAPITOL,
    "Barton Springs": Point(-97.7721, 30.2642),
}

ERA_COLORS = {
    "Republic of Texas": "#8a5a2b",
}

DAM_ERA_COLORS = {
    1893: "#b23a48",  # Austin Dam (1893-1900) -- failed
    1940: "#2f6f4f",  # Tom Miller Dam
    1941: "#2c5f8a",  # Mansfield Dam
}


def load(path):
    gdf = gpd.read_file(path)
    if gdf.crs is None:
        gdf = gdf.set_crs(WGS84)
    return gdf


def modern_reference_gdf():
    rows = [{"name": "Colorado River / Lady Bird Lake (schematic)", "kind": "river", "geometry": MODERN_RIVER}]
    rows.append({"name": "Lake Travis (schematic)", "kind": "lake", "geometry": LAKE_TRAVIS})
    for name, geom in MODERN_ROADS.items():
        rows.append({"name": name, "kind": "road", "geometry": geom})
    return gpd.GeoDataFrame(rows, crs=WGS84)


def landmarks_gdf():
    rows = [{"name": name, "geometry": geom} for name, geom in LANDMARKS.items()]
    return gpd.GeoDataFrame(rows, crs=WGS84)


def add_scalebar_and_north(ax, gdf_utm, loc=(0.05, 0.06)):
    xmin, ymin, xmax, ymax = gdf_utm.total_bounds
    span = xmax - xmin
    # pick a round-ish scale length in meters
    for candidate in [500, 1000, 2000, 5000, 10000]:
        if candidate > span * 0.35:
            length = candidate
            break
    else:
        length = 10000
    x0 = xmin + loc[0] * span
    y0 = ymin + loc[1] * (gdf_utm.total_bounds[3] - gdf_utm.total_bounds[1])
    ax.plot([x0, x0 + length], [y0, y0], color="black", lw=2, solid_capstyle="butt")
    ax.text(x0 + length / 2, y0 + span * 0.01, f"{length/1000:g} km", ha="center", va="bottom", fontsize=8)
    # north arrow
    nx = xmax - loc[0] * span
    ny = ymax - loc[1] * (gdf_utm.total_bounds[3] - gdf_utm.total_bounds[1]) * 3
    ax.annotate("N", xy=(nx, ny), xytext=(nx, ny - span * 0.06),
                arrowprops=dict(facecolor="black", width=3, headwidth=9, headlength=8),
                ha="center", va="center", fontsize=10, fontweight="bold")


def style_axes(fig, ax, title, subtitle):
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.set_facecolor("#f4f1ea")
    # Title/subtitle are placed in FIGURE coordinates (not axes) so they never
    # collide with each other regardless of how subplots_adjust reshapes the axes.
    fig.text(0.025, 0.965, title, fontsize=16, fontweight="bold", ha="left", va="top")
    fig.text(0.025, 0.928, subtitle, fontsize=9.5, color="#555555", ha="left", va="top")


def footer(fig, text):
    fig.text(0.01, 0.012, text, fontsize=6.5, color="#777777", wrap=True)


def dam_label(row):
    year = row["construction_year"]
    if pd.notna(row.get("collapse_year")):
        # row["name"] already carries the construction-collapse year range, e.g.
        # "Austin Dam (1893-1900)" -- don't repeat the bare year underneath it.
        return f"{row['name']}\n(failed {int(row['collapse_year'])})"
    return f"{row['name']}\n{year}"


# ---------------------------------------------------------------------------
# Map 1: 1839 trail alignments over schematic modern reference layer
# ---------------------------------------------------------------------------

def build_trails_map():
    trails = load(TRAILS_PATH)
    modern = modern_reference_gdf()
    marks = landmarks_gdf()

    trails_utm = trails.to_crs(UTM14N)
    modern_utm = modern.to_crs(UTM14N)
    marks_utm = marks.to_crs(UTM14N)

    fig, ax = plt.subplots(figsize=(9, 9), dpi=200)

    river = modern_utm[modern_utm["kind"] == "river"]
    lake = modern_utm[modern_utm["kind"] == "lake"]
    roads = modern_utm[modern_utm["kind"] == "road"]

    river.plot(ax=ax, color="#7fb3d5", linewidth=6, alpha=0.55, zorder=1, capstyle="round")
    lake.plot(ax=ax, color="#7fb3d5", linewidth=10, alpha=0.4, zorder=1, capstyle="round")
    roads.plot(ax=ax, color="#b0b0b0", linewidth=1.6, linestyle=(0, (5, 2)), zorder=2)

    for _, row in roads.iterrows():
        pt = row.geometry.interpolate(0.12, normalized=True)
        ax.text(pt.x, pt.y, row["name"], fontsize=6.5, color="#777777", zorder=3, style="italic",
                path_effects=[pe.withStroke(linewidth=2.5, foreground="#f4f1ea")])

    trails_utm.plot(ax=ax, color=ERA_COLORS["Republic of Texas"], linewidth=3.2, zorder=4,
                     path_effects=[pe.withStroke(linewidth=5.5, foreground="white")])

    for _, row in trails_utm.iterrows():
        mid = row.geometry.interpolate(0.75, normalized=True)
        ax.annotate(row["name"], xy=(mid.x, mid.y), fontsize=8.5, fontweight="bold",
                    color=ERA_COLORS["Republic of Texas"], zorder=5,
                    xytext=(10, 10), textcoords="offset points",
                    path_effects=[pe.withStroke(linewidth=3, foreground="white")])

    marks_utm.plot(ax=ax, color="#333333", markersize=28, zorder=6)
    for _, row in marks_utm.iterrows():
        ax.annotate(row["name"], xy=(row.geometry.x, row.geometry.y), fontsize=7.5,
                    xytext=(6, -10), textcoords="offset points", color="#333333", zorder=6,
                    path_effects=[pe.withStroke(linewidth=2.5, foreground="white")])

    style_axes(fig, ax, "1839 Republic-Era Trails, Austin & Vicinity",
               "Digitized alignments from the W. H. Sandusky map (1839) over a schematic modern reference layer")

    legend_elems = [
        Line2D([0], [0], color=ERA_COLORS["Republic of Texas"], lw=3, label="1839 trail alignment (digitized, planning-grade)"),
        Line2D([0], [0], color="#b0b0b0", lw=1.6, linestyle=(0, (5, 2)), label="Modern road corridor (schematic, approximate)"),
        Line2D([0], [0], color="#7fb3d5", lw=6, alpha=0.55, label="Colorado River / lakes (schematic course)"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor="#333333", markersize=7, label="Landmark"),
    ]
    ax.legend(handles=legend_elems, loc="lower left", fontsize=7.5, frameon=True, framealpha=0.9)

    add_scalebar_and_north(ax, gpd.GeoDataFrame(geometry=list(trails_utm.geometry) + list(marks_utm.geometry), crs=UTM14N))
    footer(fig, "Source: data/geojson/1839_austin_trails.geojson (map_source: City of Austin and Vicinity, 1839, W. H. Sandusky). " + GENERATED_NOTE)

    fig.subplots_adjust(left=0.03, right=0.97, top=0.83, bottom=0.06)
    fig.savefig(os.path.join(OUT_DIR, "1839_austin_trails_overlay.png"), dpi=200, facecolor="white")
    fig.savefig(os.path.join(OUT_DIR, "1839_austin_trails_overlay.svg"), facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------------------
# Map 2: Colorado River dams, construction-era timeline
# ---------------------------------------------------------------------------

def build_dams_map():
    dams = load(DAMS_PATH)
    dams_utm = dams.to_crs(UTM14N)
    river_utm = gpd.GeoDataFrame(geometry=[MODERN_RIVER], crs=WGS84).to_crs(UTM14N)
    lake_utm = gpd.GeoDataFrame(geometry=[LAKE_TRAVIS], crs=WGS84).to_crs(UTM14N)

    # Nudge the two co-located points (Austin Dam 1893, Tom Miller Dam 1940 -- same river
    # crossing) apart for legibility; Mansfield Dam sits far enough upstream to need none.
    offsets = {"Austin Dam (1893-1900)": (-700, 900), "Tom Miller Dam": (900, -900)}

    fig, ax = plt.subplots(figsize=(9, 9), dpi=200)
    river_utm.plot(ax=ax, color="#7fb3d5", linewidth=7, alpha=0.55, zorder=1, capstyle="round")
    lake_utm.plot(ax=ax, color="#7fb3d5", linewidth=12, alpha=0.4, zorder=1, capstyle="round")
    ax.text(*list(lake_utm.geometry.iloc[0].coords)[0], "Lake Travis", fontsize=8, color="#3d7ea6", zorder=2)

    for _, row in dams_utm.iterrows():
        year = row["construction_year"]
        color = DAM_ERA_COLORS.get(year, "#555555")
        x, y = row.geometry.x, row.geometry.y
        dx, dy = offsets.get(row["name"], (0, 0))
        lx, ly = x + dx, y + dy
        if dx or dy:
            ax.plot([x, lx], [y, ly], color=color, lw=0.8, linestyle=":", zorder=3)
        ax.scatter([x], [y], s=170, color=color, edgecolor="white", linewidth=1.5, zorder=4)
        ax.annotate(dam_label(row), xy=(lx, ly), fontsize=8, fontweight="bold", color=color, ha="center",
                    xytext=(0, 14), textcoords="offset points",
                    path_effects=[pe.withStroke(linewidth=3, foreground="white")])

    style_axes(fig, ax, "Colorado River Dams, Austin Area",
               "Construction-era timeline of water infrastructure on the Colorado River")

    legend_elems = [
        plt.Line2D([0], [0], marker="o", color="none", markerfacecolor=c, markersize=10, label=f"{yr}")
        for yr, c in DAM_ERA_COLORS.items()
    ]
    ax.legend(handles=legend_elems, title="Construction year", loc="lower left", fontsize=8, title_fontsize=8.5, frameon=True, framealpha=0.9)

    # timeline inset (placed within the map's empty upper-right area, well clear of the title band)
    tl_ax = fig.add_axes([0.60, 0.68, 0.35, 0.08])
    dams_sorted = dams.sort_values("construction_year").reset_index(drop=True)
    tl_ax.hlines(0, 1885, 1948, color="#999999", lw=1.5, zorder=1)
    for i, (_, row) in enumerate(dams_sorted.iterrows()):
        y = row["construction_year"]
        up = (i % 2 == 0)
        tl_ax.scatter([y], [0], s=55, color=DAM_ERA_COLORS.get(y, "#555555"), zorder=2, edgecolor="white")
        tl_ax.annotate(str(y), (y, 0), xytext=(0, 9 if up else -13), textcoords="offset points",
                        ha="center", fontsize=6.5, va="bottom" if up else "top")
    for cy in sorted({int(y) for y in dams.get("collapse_year", pd.Series(dtype=float)).dropna()}):
        tl_ax.scatter([cy], [0], s=35, marker="x", color="#b23a48", zorder=2)
        tl_ax.annotate(f"{cy} failure", (cy, 0), xytext=(-2, -13), textcoords="offset points",
                        ha="right", fontsize=6, color="#b23a48", va="top")
    tl_ax.set_xlim(1885, 1948)
    tl_ax.set_ylim(-1.6, 1.6)
    tl_ax.axis("off")
    tl_ax.set_title("Timeline", fontsize=7.5, loc="left", pad=2)

    add_scalebar_and_north(ax, dams_utm)
    footer(fig, "Source: data/geojson/colorado_river_dams.geojson. " + GENERATED_NOTE)

    fig.subplots_adjust(left=0.03, right=0.97, top=0.83, bottom=0.06)
    fig.savefig(os.path.join(OUT_DIR, "colorado_river_dams_timeline.png"), dpi=200, facecolor="white")
    fig.savefig(os.path.join(OUT_DIR, "colorado_river_dams_timeline.svg"), facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------------------
# Map 3: Combined overview (trails + dams)
# ---------------------------------------------------------------------------

def build_overview_map():
    trails = load(TRAILS_PATH).to_crs(UTM14N)
    dams = load(DAMS_PATH).to_crs(UTM14N)
    modern = modern_reference_gdf().to_crs(UTM14N)
    marks = landmarks_gdf().to_crs(UTM14N)

    fig, ax = plt.subplots(figsize=(9.5, 9.5), dpi=200)

    river = modern[modern["kind"] == "river"]
    lake = modern[modern["kind"] == "lake"]
    roads = modern[modern["kind"] == "road"]

    river.plot(ax=ax, color="#7fb3d5", linewidth=6, alpha=0.5, zorder=1, capstyle="round")
    lake.plot(ax=ax, color="#7fb3d5", linewidth=10, alpha=0.35, zorder=1, capstyle="round")
    roads.plot(ax=ax, color="#c2c2c2", linewidth=1.3, linestyle=(0, (5, 2)), zorder=2)
    for _, row in roads.iterrows():
        pt = row.geometry.interpolate(0.12, normalized=True)
        ax.text(pt.x, pt.y, row["name"], fontsize=6, color="#888888", zorder=3, style="italic",
                path_effects=[pe.withStroke(linewidth=2.5, foreground="#f4f1ea")])

    trails.plot(ax=ax, color=ERA_COLORS["Republic of Texas"], linewidth=3, zorder=4,
                path_effects=[pe.withStroke(linewidth=5, foreground="white")])
    for _, row in trails.iterrows():
        mid = row.geometry.interpolate(0.75, normalized=True)
        ax.annotate(row["name"], xy=(mid.x, mid.y), fontsize=7.5, fontweight="bold",
                    color=ERA_COLORS["Republic of Texas"], xytext=(10, 10), textcoords="offset points",
                    path_effects=[pe.withStroke(linewidth=3, foreground="white")], zorder=5)

    offsets = {"Austin Dam (1893-1900)": (-1400, 1700), "Tom Miller Dam": (1600, -1700)}
    for _, row in dams.iterrows():
        year = row["construction_year"]
        color = DAM_ERA_COLORS.get(year, "#555555")
        x, y = row.geometry.x, row.geometry.y
        dx, dy = offsets.get(row["name"], (0, 0))
        lx, ly = x + dx, y + dy
        if dx or dy:
            ax.plot([x, lx], [y, ly], color=color, lw=0.8, linestyle=":", zorder=3)
        ax.scatter([x], [y], s=140, marker="s", color=color, edgecolor="white", linewidth=1.3, zorder=6)
        ax.annotate(dam_label(row), xy=(lx, ly), fontsize=7, fontweight="bold", color=color,
                    ha="center", xytext=(0, 12), textcoords="offset points",
                    path_effects=[pe.withStroke(linewidth=3, foreground="white")], zorder=6)

    marks.plot(ax=ax, color="#333333", markersize=22, zorder=6)
    for _, row in marks.iterrows():
        ax.annotate(row["name"], xy=(row.geometry.x, row.geometry.y), fontsize=7,
                    xytext=(6, -10), textcoords="offset points", color="#333333",
                    path_effects=[pe.withStroke(linewidth=2.5, foreground="white")], zorder=6)

    style_axes(fig, ax, "Austin-Area Historical Infrastructure Overview",
               "1839 Republic-era trails and Colorado River dams (1893–1941) in shared context")

    legend_elems = [
        Line2D([0], [0], color=ERA_COLORS["Republic of Texas"], lw=3, label="1839 trail alignment"),
        Line2D([0], [0], marker="s", color="none", markerfacecolor="#555555", markersize=9, label="Dam (color = construction year, see below)"),
        Line2D([0], [0], color="#c2c2c2", lw=1.3, linestyle=(0, (5, 2)), label="Modern road corridor (schematic)"),
        Line2D([0], [0], color="#7fb3d5", lw=6, alpha=0.5, label="Colorado River / lakes (schematic)"),
    ]
    # A second ax.legend() replaces the first, so the first is added back by hand.
    main_legend = ax.legend(handles=legend_elems, loc="lower left", fontsize=7.5, frameon=True, framealpha=0.9)

    dam_legend = [plt.Line2D([0], [0], marker="s", color="none", markerfacecolor=c, markersize=8, label=f"{yr}")
                  for yr, c in DAM_ERA_COLORS.items()]
    ax.legend(handles=dam_legend, title="Dam year", loc="lower right", fontsize=7, title_fontsize=7.5, frameon=True, framealpha=0.9)
    ax.add_artist(main_legend)

    add_scalebar_and_north(ax, gpd.GeoDataFrame(geometry=list(trails.geometry) + list(dams.geometry), crs=UTM14N))
    footer(fig, "Sources: data/geojson/1839_austin_trails.geojson, data/geojson/colorado_river_dams.geojson. " + GENERATED_NOTE)

    fig.subplots_adjust(left=0.03, right=0.97, top=0.83, bottom=0.06)
    fig.savefig(os.path.join(OUT_DIR, "austin_infrastructure_overview.png"), dpi=200, facecolor="white")
    fig.savefig(os.path.join(OUT_DIR, "austin_infrastructure_overview.svg"), facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------------------
# Interactive HTML (folium/Leaflet). Live OSM tiles load in the viewer's
# own browser when the file is opened -- not fetched at generation time.
# ---------------------------------------------------------------------------

def trail_popup(props):
    lines = [f"<b>{props.get('name','')}</b>", f"Era: {props.get('era','')}"]
    if props.get("map_source"):
        lines.append(f"Map source: {props['map_source']}")
    if props.get("historical_alignment"):
        lines.append(f"Modern alignment: {props['historical_alignment']}")
    if props.get("historical_context"):
        lines.append(f"Context: {props['historical_context']}")
    if props.get("notes"):
        lines.append(f"<i>{props['notes']}</i>")
    return "<br>".join(lines)


def dam_popup(props):
    lines = [f"<b>{props.get('name','')}</b>", f"Construction year: {props.get('construction_year','')}"]
    if props.get("collapse_year"):
        lines.append(f"Collapse year: {props['collapse_year']}")
    if props.get("operator"):
        lines.append(f"Operator: {props['operator']}")
    if props.get("impoundment"):
        lines.append(f"Impoundment: {props['impoundment']}")
    if props.get("notes"):
        lines.append(f"<i>{props['notes']}</i>")
    return "<br>".join(lines)


def build_interactive(mode):
    with open(TRAILS_PATH) as f:
        trails_gj = json.load(f)
    with open(DAMS_PATH) as f:
        dams_gj = json.load(f)

    m = folium.Map(location=[30.30, -97.80], zoom_start=11, tiles="OpenStreetMap",
                    attr="© OpenStreetMap contributors")

    if mode in ("trails", "overview"):
        trail_layer = folium.FeatureGroup(name="1839 trail alignments (Republic era)")
        for feat in trails_gj["features"]:
            coords = [(lat, lon) for lon, lat in feat["geometry"]["coordinates"]]
            folium.PolyLine(coords, color="#8a5a2b", weight=4, opacity=0.9,
                             popup=folium.Popup(trail_popup(feat["properties"]), max_width=320)).add_to(trail_layer)
        trail_layer.add_to(m)

    if mode in ("dams", "overview"):
        dam_layer = folium.FeatureGroup(name="Colorado River dams")
        for feat in dams_gj["features"]:
            lon, lat = feat["geometry"]["coordinates"]
            year = feat["properties"].get("construction_year")
            color = DAM_ERA_COLORS.get(year, "#555555")
            folium.CircleMarker(location=(lat, lon), radius=9, color="white", weight=1.5,
                                 fill=True, fill_color=color, fill_opacity=0.95,
                                 popup=folium.Popup(dam_popup(feat["properties"]), max_width=320)).add_to(dam_layer)
        dam_layer.add_to(m)

    folium.LayerControl(collapsed=False).add_to(m)

    title_map = {
        "trails": "1839 Republic-Era Trails, Austin & Vicinity",
        "dams": "Colorado River Dams, Austin Area — Construction Timeline",
        "overview": "Austin-Area Historical Infrastructure Overview",
    }
    title_html = f'''
    <div style="position: fixed; top: 10px; left: 60px; z-index: 9999;
                background: white; padding: 8px 14px; border-radius: 6px;
                box-shadow: 0 1px 4px rgba(0,0,0,0.3); font-family: sans-serif;">
      <b>{title_map[mode]}</b><br>
      <span style="font-size: 11px; color: #666;">Texas Infrastructure Archive — data/geojson/</span>
    </div>
    '''
    m.get_root().html.add_child(folium.Element(title_html))

    out_name = {
        "trails": "1839_austin_trails_overlay.html",
        "dams": "colorado_river_dams_timeline.html",
        "overview": "austin_infrastructure_overview.html",
    }[mode]
    m.save(os.path.join(OUT_DIR, out_name))


if __name__ == "__main__":
    build_trails_map()
    build_dams_map()
    build_overview_map()
    build_interactive("trails")
    build_interactive("dams")
    build_interactive("overview")
    print("Done. Files written to", OUT_DIR)
