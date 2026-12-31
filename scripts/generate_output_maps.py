#!/usr/bin/env python3
"""
Generate map artifacts from data/geojson/ for the Texas Infrastructure Archive.

Reads 1839_austin_trails.geojson, colorado_river_dams.geojson, colorado_river_modern.geojson,
el_camino_real_de_los_tejas.geojson, the four cattle trails cattle_drive_markers.geojson and joe_family_wagon_route.geojson in data/geojson/, and the 1839 map warped by georeference_sandusky.py (all read-only), and writes static (PNG/SVG) and interactive (HTML) map artifacts to
outputs/maps/. Needs no network.

Notes on the "modern reference" layer:
  This environment has no live basemap-tile access, so the static PNG/SVG maps do not carry
  a photographic/street basemap. Instead they draw the river and lakes of today from public
  survey data (scripts/fetch_river.py), and a small set of hand-placed modern reference
  corridors and landmarks (a few arterial roads, the Capitol) as a schematic overlay, in the same "planning-grade / approximate" spirit the repo already uses for its own
  digitized trail lines (see data/geojson/1839_austin_trails.geojson properties). These
  reference coordinates are general-knowledge landmark locations, not surveyed data, and are
  labeled as approximate everywhere they appear.

  The interactive HTML maps (via folium/Leaflet) DO reference a live USGS National Map tile layer.
  That tile layer loads in the viewer's own browser over the viewer's own network connection
  when the HTML file is opened -- it is not fetched at generation time.
"""

import html
import json
import os
import sys

import geopandas as gpd
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.lines import Line2D
from shapely.geometry import LineString, Point, box
import folium

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generate_joe_locations_map import add_wagon_route

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(REPO, "data", "geojson")
OUT_DIR = os.path.join(REPO, "outputs", "maps")
os.makedirs(OUT_DIR, exist_ok=True)

TRAILS_PATH = os.path.join(DATA_DIR, "1839_austin_trails.geojson")
DAMS_PATH = os.path.join(DATA_DIR, "colorado_river_dams.geojson")
WATER_PATH = os.path.join(DATA_DIR, "colorado_river_modern.geojson")
CAMINO_PATH = os.path.join(DATA_DIR, "el_camino_real_de_los_tejas.geojson")
CHISHOLM_PATH = os.path.join(DATA_DIR, "chisholm_trail.geojson")
MARKERS_PATH = os.path.join(DATA_DIR, "cattle_drive_markers.geojson")

# The 1839 sheet on today's coordinates, from scripts/georeference_sandusky.py.
SHEET = "18390000_austin_sandusky_city-and-vicinity"
SHEET_IMAGE = os.path.join(REPO, "outputs", "georeferenced", f"{SHEET}_overlay.webp")
SHEET_POINTS = os.path.join(REPO, "outputs", "gcp", f"{SHEET}_gcp.json")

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
UTM14N = "EPSG:32614"  # meters, appropriate for Austin, TX -- used only for accurate scale bars

# What the maps show, as west, south, east, north. The water goes on past the edge.
FRAME = (-97.965, 30.15, -97.64, 30.445)
DAMS_FRAME = (-98.56, 30.19, -97.64, 30.965)  # Lake Buchanan to Austin
CAMINO_FRAME = (-97.99, 29.83, -97.63, 30.31)  # Austin to San Marcos

CATTLE_FRAME = (-105.2, 26.0, -90.4, 42.5)  # all four cattle trails, whole

CAMINO_COLOR = "#c2188f"
CAMINO_LABEL = "El Camino Real de los Tejas (National Park Service route)"
CHISHOLM_COLOR = "#e87500"  # dashed, since the line is so rough
CHISHOLM_LABEL = "Chisholm Trail (approximate, National Park Service study)"

# The cattle trails' own map, west to east: file, name, color, then the legend's years and destination.
# Years and destinations: the Park Service's study (pages 43 to 50 and 182 of its PDF) and, for the Shawnee
# Trail's markets, https://www.okhistory.org/publications/enc/entry?entry=SH015
CATTLE_TRAILS = [
    ("goodnight_loving_trail.geojson", "Goodnight-Loving Trail", "#1a7f37", "from 1866",
     "Fort Sumner, New Mexico, then Colorado and Wyoming"),
    ("great_western_trail.geojson", "Great Western Trail", "#5b2a9d", "from 1874", "Dodge City, Kansas, and Ogallala, Nebraska"),
    ("chisholm_trail.geojson", "Chisholm Trail", CHISHOLM_COLOR, "about 1867 to 1884", "Abilene and other Kansas railheads"),
    ("shawnee_trail.geojson", "Shawnee Trail", "#1557b0", "from the mid-1850s; drives resumed 1865 to 1866",
     "Sedalia, St. Louis and Kansas City, Missouri"),
]
ROUGHEST = ("Goodnight-Loving Trail", "Shawnee Trail")  # drawn dashed

WATER_COLOR = "#a9cbe0"
WATER_LABEL = "Colorado River and lakes today (modern course)"
WATER_NOTE = (
    "River and lakes: today's course, from TxGIO and USGS data (public domain). "
    "The river of 1839 ran differently in places, and the lakes came with later dams. "
)

# ---------------------------------------------------------------------------
# Hand-placed modern reference layer (schematic, WGS84 lon/lat).
# These are general-knowledge landmark/corridor locations used only for visual
# orientation against the 1839 features, not survey-grade alignments.
# ---------------------------------------------------------------------------

CAPITOL = Point(-97.7404, 30.2747)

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

# Where a road's name goes on the still maps: how far along the road, the offset in points, and the alignment.
# Roads not listed get the first one.
ROAD_LABEL = (0.75, (10, 10), "left")
ROAD_LABELS = {
    "Unlabeled road east": (1.0, (66, 7), "right"),
    "Unlabeled road southwest": (0.75, (-5, -27), "center"),
}

ERA_COLORS = {
    "Republic of Texas": "#8a5a2b",
}

DAM_ERA_COLORS = {
    1893: "#b23a48",  # Austin Dam (1893-1900) -- failed
    1938: "#b5651d",  # Buchanan Dam and Inks Dam
    1940: "#2f6f4f",  # Tom Miller Dam
    1942: "#2c5f8a",  # Mansfield Dam
    1951: "#6b4c9a",  # Alvin Wirtz Dam and Max Starcke Dam
    1960: "#0f8b8d",  # Longhorn Dam
}


def load(path):
    gdf = gpd.read_file(path)
    if gdf.crs is None:
        gdf = gdf.set_crs(WGS84)
    return gdf


def draw_water(ax, frame):
    """The river as a line and the lakes as shapes, and the map cut to the frame."""
    west, south, east, north = frame
    water = load(WATER_PATH)
    water = water.clip(box(west - 0.01, south - 0.01, east + 0.01, north + 0.01)).to_crs(UTM14N)
    lines = water.geom_type.isin(["LineString", "MultiLineString"])
    # Drawn opaque in one color: the river also runs through the lakes.
    if lines.any():
        water[lines].plot(ax=ax, color=WATER_COLOR, linewidth=3, zorder=1, capstyle="round")
    if (~lines).any():
        water[~lines].plot(ax=ax, color=WATER_COLOR, edgecolor=WATER_COLOR, linewidth=1.2, zorder=1)
    west, south, east, north = gpd.GeoSeries([box(*frame)], crs=WGS84).to_crs(UTM14N).total_bounds
    ax.set_xlim(west, east)
    ax.set_ylim(south, north)


def modern_roads_gdf():
    rows = [{"name": name, "geometry": geom} for name, geom in MODERN_ROADS.items()]
    return gpd.GeoDataFrame(rows, crs=WGS84)


def landmarks_gdf():
    rows = [{"name": name, "geometry": geom} for name, geom in LANDMARKS.items()]
    return gpd.GeoDataFrame(rows, crs=WGS84)


def add_scalebar_and_north(ax, top=0.97, left=0.61, length=5000):
    """Call this once the map has its frame. Both spots are clear of the water, the roads and the legends.
    The length is in meters."""
    west, east = ax.get_xlim()
    south, north = ax.get_ylim()
    x0, y0 = west + left * (east - west), south + 0.07 * (north - south)
    ax.plot([x0, x0 + length], [y0, y0], color="black", lw=2, solid_capstyle="butt")
    ax.text(x0 + length / 2, y0 + 0.006 * (north - south), f"{length/1000:g} km", ha="center", va="bottom", fontsize=8)
    ax.annotate("N", xy=(0.95, top), xytext=(0.95, top - 0.07), xycoords="axes fraction",
                arrowprops=dict(facecolor="black", width=3, headwidth=9, headlength=8),
                ha="center", va="center", fontsize=10, fontweight="bold")


def style_axes(fig, ax, title, subtitle):
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_xlabel("")
    ax.set_ylabel("")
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
# Map 1: 1839 trail alignments over a modern reference layer
# ---------------------------------------------------------------------------

def build_trails_map():
    trails = load(TRAILS_PATH)
    roads = modern_roads_gdf().to_crs(UTM14N)
    marks = landmarks_gdf()

    trails_utm = trails.to_crs(UTM14N)
    marks_utm = marks.to_crs(UTM14N)

    fig, ax = plt.subplots(figsize=(9, 9), dpi=200)

    draw_water(ax, FRAME)
    roads.plot(ax=ax, color="#b0b0b0", linewidth=1.6, linestyle=(0, (5, 2)), zorder=2)

    for _, row in roads.iterrows():
        pt = row.geometry.interpolate(0.12, normalized=True)
        ax.text(pt.x, pt.y, row["name"], fontsize=6.5, color="#777777", zorder=3, style="italic",
                path_effects=[pe.withStroke(linewidth=2.5, foreground="#f4f1ea")])

    trails_utm.plot(ax=ax, color=ERA_COLORS["Republic of Texas"], linewidth=3.2, zorder=4,
                     path_effects=[pe.withStroke(linewidth=5.5, foreground="white")])

    for _, row in trails_utm.iterrows():
        along, offset, side = ROAD_LABELS.get(row["name"], ROAD_LABEL)
        mid = row.geometry.interpolate(along, normalized=True)
        ax.annotate(row["name"], xy=(mid.x, mid.y), fontsize=8.5, fontweight="bold",
                    color=ERA_COLORS["Republic of Texas"], zorder=5,
                    xytext=offset, textcoords="offset points", ha=side,
                    path_effects=[pe.withStroke(linewidth=3, foreground="white")])

    marks_utm.plot(ax=ax, color="#333333", markersize=28, zorder=6)
    for _, row in marks_utm.iterrows():
        ax.annotate(row["name"], xy=(row.geometry.x, row.geometry.y), fontsize=7.5,
                    xytext=(6, -10), textcoords="offset points", color="#333333", zorder=6,
                    path_effects=[pe.withStroke(linewidth=2.5, foreground="white")])

    style_axes(fig, ax, "1839 Republic-Era Trails, Austin & Vicinity",
               "Digitized alignments from the W. H. Sandusky map (1839) over the river of today and approximate modern roads")

    legend_elems = [
        Line2D([0], [0], color=ERA_COLORS["Republic of Texas"], lw=3, label="1839 trail alignment (digitized, planning-grade)"),
        Line2D([0], [0], color="#b0b0b0", lw=1.6, linestyle=(0, (5, 2)), label="Modern road corridor (schematic, approximate)"),
        Line2D([0], [0], color=WATER_COLOR, lw=6, label=WATER_LABEL),
        Line2D([0], [0], marker="o", color="none", markerfacecolor="#333333", markersize=7, label="Landmark"),
    ]
    ax.legend(handles=legend_elems, loc="lower left", fontsize=7.5, frameon=True, framealpha=0.9)

    add_scalebar_and_north(ax)
    footer(fig, "Source: data/geojson/1839_austin_trails.geojson (map_source: City of Austin and Vicinity, 1839, W. H. Sandusky). "
           + WATER_NOTE + "Roads are approximate, not surveyed. See outputs/maps/index.md.")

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

    # Nudge the two co-located points (Austin Dam 1893, Tom Miller Dam 1940 -- built on its
    # remains) apart, and the other labels off the lakes and off each other, for legibility.
    offsets = {"Austin Dam (1893-1900)": (3500, 4500), "Tom Miller Dam": (-6500, -3000), "Longhorn Dam": (-1000, -2800),
               "Mansfield Dam": (7500, 1500), "Buchanan Dam": (-6500, -1500), "Inks Dam": (6500, -2500),
               "Alvin Wirtz Dam": (-4500, -4500), "Max Starcke Dam": (5000, 3000)}

    fig, ax = plt.subplots(figsize=(9, 9), dpi=200)
    draw_water(ax, DAMS_FRAME)
    places = {"Lake Buchanan": Point(-98.29, 30.87), "Inks Lake": Point(-98.335, 30.752), "Lake LBJ": Point(-98.46, 30.62),
              "Lake Marble Falls": Point(-98.29, 30.527), "Lake Travis": Point(-98.0, 30.53),
              "Lake Austin": Point(-97.935, 30.297), "Lady Bird Lake": Point(-97.70, 30.275)}
    for name, at in gpd.GeoSeries(places, crs=WGS84).to_crs(UTM14N).items():
        ax.text(at.x, at.y, name, fontsize=8, color="#3d7ea6", zorder=2, ha="center")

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
                    xytext=(0, 14 if dy >= 0 else -4), textcoords="offset points", va="bottom" if dy >= 0 else "top",
                    path_effects=[pe.withStroke(linewidth=3, foreground="white")])

    style_axes(fig, ax, "Colorado River Dams, Lake Buchanan to Austin",
               "Construction-era timeline of water infrastructure on the Colorado River")

    legend_elems = [
        plt.Line2D([0], [0], marker="o", color="none", markerfacecolor=c, markersize=10, label=f"{yr}")
        for yr, c in DAM_ERA_COLORS.items()
    ]
    ax.legend(handles=legend_elems, title="Construction year", loc="lower left", fontsize=8, title_fontsize=8.5, frameon=True, framealpha=0.9)

    # timeline inset (placed within the map's empty upper-right area, well clear of the title band)
    tl_ax = fig.add_axes([0.46, 0.70, 0.42, 0.08])
    tl_ax.hlines(0, 1885, 1965, color="#999999", lw=1.5, zorder=1)
    years = sorted({int(y) for y in dams["construction_year"]})
    for i, y in enumerate(years):
        close_before = i > 0 and y - years[i - 1] < 6
        close_after = i + 1 < len(years) and years[i + 1] - y < 6
        # Of years close together, the middle ones go below and the outer ones lean away.
        up = not (close_before and close_after)
        side = "center" if close_before == close_after else "left" if close_before else "right"
        tl_ax.scatter([y], [0], s=55, color=DAM_ERA_COLORS.get(y, "#555555"), zorder=2, edgecolor="white")
        tl_ax.annotate(str(y), (y, 0), xytext=(0, 9 if up else -9), textcoords="offset points",
                        ha=side, fontsize=6.5, va="bottom" if up else "top")
    for cy in sorted({int(y) for y in dams.get("collapse_year", pd.Series(dtype=float)).dropna()}):
        tl_ax.scatter([cy], [0], s=35, marker="x", color="#b23a48", zorder=2)
        tl_ax.annotate(f"{cy} failure", (cy, 0), xytext=(-2, -13), textcoords="offset points",
                        ha="right", fontsize=6, color="#b23a48", va="top")
    tl_ax.set_xlim(1885, 1965)
    tl_ax.set_ylim(-1.6, 1.6)
    tl_ax.axis("off")
    tl_ax.set_title("Timeline", fontsize=7.5, loc="left", pad=2)

    add_scalebar_and_north(ax, top=0.78, left=0.28, length=20000)  # below the timeline
    footer(fig, "Source: data/geojson/colorado_river_dams.geojson. " + WATER_NOTE + "See outputs/maps/index.md.")

    fig.subplots_adjust(left=0.03, right=0.97, top=0.83, bottom=0.06)
    fig.savefig(os.path.join(OUT_DIR, "colorado_river_dams_timeline.png"), dpi=200, facecolor="white")
    fig.savefig(os.path.join(OUT_DIR, "colorado_river_dams_timeline.svg"), facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------------------
# Map 3: Combined overview (trails + dams)
# ---------------------------------------------------------------------------

def build_overview_map():
    trails = load(TRAILS_PATH).to_crs(UTM14N)
    dams = load(DAMS_PATH)
    dams = dams[dams.within(box(*FRAME))].to_crs(UTM14N)  # those upstream are on the dams map
    roads = modern_roads_gdf().to_crs(UTM14N)
    marks = landmarks_gdf().to_crs(UTM14N)

    fig, ax = plt.subplots(figsize=(9.5, 9.5), dpi=200)

    draw_water(ax, FRAME)
    roads.plot(ax=ax, color="#c2c2c2", linewidth=1.3, linestyle=(0, (5, 2)), zorder=2)
    for _, row in roads.iterrows():
        pt = row.geometry.interpolate(0.12, normalized=True)
        ax.text(pt.x, pt.y, row["name"], fontsize=6, color="#888888", zorder=3, style="italic",
                path_effects=[pe.withStroke(linewidth=2.5, foreground="#f4f1ea")])

    trails.plot(ax=ax, color=ERA_COLORS["Republic of Texas"], linewidth=3, zorder=4,
                path_effects=[pe.withStroke(linewidth=5, foreground="white")])
    for _, row in trails.iterrows():
        along, offset, side = ROAD_LABELS.get(row["name"], ROAD_LABEL)
        mid = row.geometry.interpolate(along, normalized=True)
        ax.annotate(row["name"], xy=(mid.x, mid.y), fontsize=7.5, fontweight="bold",
                    color=ERA_COLORS["Republic of Texas"], xytext=offset, textcoords="offset points", ha=side,
                    path_effects=[pe.withStroke(linewidth=3, foreground="white")], zorder=5)

    for path, color, dashes in ((CAMINO_PATH, CAMINO_COLOR, "solid"), (CHISHOLM_PATH, CHISHOLM_COLOR, (0, (4, 1.5)))):
        route = load(path).clip(box(*FRAME)).to_crs(UTM14N)
        if not route.empty:
            route.plot(ax=ax, color=color, linewidth=2.2, linestyle=dashes, zorder=3.5,
                       path_effects=[pe.withStroke(linewidth=4, foreground="white")])

    offsets = {"Austin Dam (1893-1900)": (-1400, 1700), "Tom Miller Dam": (-3200, -1700), "Longhorn Dam": (2600, -1500)}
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
                    ha="center", xytext=(0, 12 if dy >= 0 else -4), textcoords="offset points", va="bottom" if dy >= 0 else "top",
                    path_effects=[pe.withStroke(linewidth=3, foreground="white")], zorder=6)

    marks.plot(ax=ax, color="#333333", markersize=22, zorder=6)
    for _, row in marks.iterrows():
        ax.annotate(row["name"], xy=(row.geometry.x, row.geometry.y), fontsize=7,
                    xytext=(6, -10), textcoords="offset points", color="#333333",
                    path_effects=[pe.withStroke(linewidth=2.5, foreground="white")], zorder=6)

    style_axes(fig, ax, "Austin-Area Historical Infrastructure Overview",
               f"1839 Republic-era trails, El Camino Real de los Tejas, the Chisholm Trail and Colorado River dams ({dams['construction_year'].min()}–{dams['construction_year'].max()}) in shared context")

    legend_elems = [
        Line2D([0], [0], color=ERA_COLORS["Republic of Texas"], lw=3, label="1839 trail alignment"),
        Line2D([0], [0], color=CAMINO_COLOR, lw=2.2, label=CAMINO_LABEL),
        Line2D([0], [0], color=CHISHOLM_COLOR, lw=2.2, linestyle=(0, (4, 1.5)), label=CHISHOLM_LABEL),
        Line2D([0], [0], marker="s", color="none", markerfacecolor="#555555", markersize=9, label="Dam (color = construction year, see below)"),
        Line2D([0], [0], color="#c2c2c2", lw=1.3, linestyle=(0, (5, 2)), label="Modern road corridor (schematic)"),
        Line2D([0], [0], color=WATER_COLOR, lw=6, label=WATER_LABEL),
    ]
    # A second ax.legend() replaces the first, so the first is added back by hand.
    main_legend = ax.legend(handles=legend_elems, loc="lower left", fontsize=7.5, frameon=True, framealpha=0.9)

    dam_legend = [plt.Line2D([0], [0], marker="s", color="none", markerfacecolor=c, markersize=8, label=f"{yr}")
                  for yr, c in DAM_ERA_COLORS.items() if yr in set(dams["construction_year"])]
    ax.legend(handles=dam_legend, title="Dam year", loc="lower right", fontsize=7, title_fontsize=7.5, frameon=True, framealpha=0.9)
    ax.add_artist(main_legend)

    add_scalebar_and_north(ax)
    footer(fig, "Sources: data/geojson/1839_austin_trails.geojson, colorado_river_dams.geojson, el_camino_real_de_los_tejas.geojson, "
           "chisholm_trail.geojson. " + WATER_NOTE + "Roads and trails are approximate, not surveyed. See outputs/maps/index.md.")

    fig.subplots_adjust(left=0.03, right=0.97, top=0.83, bottom=0.06)
    fig.savefig(os.path.join(OUT_DIR, "austin_infrastructure_overview.png"), dpi=200, facecolor="white")
    fig.savefig(os.path.join(OUT_DIR, "austin_infrastructure_overview.svg"), facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------------------
# Interactive HTML (folium/Leaflet). Live USGS tiles load in the viewer's
# own browser when the file is opened -- not fetched at generation time.
# ---------------------------------------------------------------------------

def trail_popup(props):
    lines = [f"<b>{props.get('name','')}</b>", f"Era: {props.get('era','')}"]
    if props.get("map_source"):
        lines.append(f"Map source: {props['map_source']}")
    if "map_label" in props:
        lines.append(f"Label on the map: {props['map_label'] or 'none'}")
    if props.get("confidence"):
        lines.append(f"Confidence: {props['confidence']}")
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
    if props.get("source"):
        lines.append(f"Position: <a href=\"{props['source_url']}\">{props['source']}</a>")
    return "<br>".join(lines)


def route_popup(props):
    return "<br>".join([
        f"<b>{props.get('name','')}</b>",
        props.get("trail", ""),
        f"<i>{props.get('notes','')}</i>",
        f"Route: <a href=\"{props.get('source_url','')}\">{props.get('source','')}</a>",
    ])


def add_route(m, path, name, color, dashes=None, show=True, shared=None):
    """A whole trail, on at first unless told otherwise. Lines are stored as (longitude, latitude), Leaflet wants them the other way.
    Pieces with `shared` in their name are drawn wide, so the other trail on the same line can lie on top."""
    layer = folium.FeatureGroup(name=name, show=show)
    with open(path) as f:
        features = json.load(f)["features"]
    for feat in features:
        shape = feat["geometry"]
        lines = [shape["coordinates"]] if shape["type"] == "LineString" else shape["coordinates"]
        wide = shared is not None and shared in feat["properties"].get("name", "")
        folium.PolyLine([[(lat, lon) for lon, lat in line] for line in lines], color=color, weight=10 if wide else 4, opacity=0.85,
                        dash_array=dashes, popup=folium.Popup(route_popup(feat["properties"]), max_width=320)).add_to(layer)
    layer.add_to(m)


def add_markers(m):
    """The cattle-drive markers, with their wording."""
    layer = folium.FeatureGroup(name="Cattle-drive markers")
    with open(MARKERS_PATH) as f:
        features = json.load(f)["features"]
    for feat in features:
        props = feat["properties"]
        lon, lat = feat["geometry"]["coordinates"]
        popup = "<br>".join([
            f"<b>{props.get('name','')}</b> ({props.get('feature_type','')})",
            props.get("location", ""),
            *(html.escape(part) for part in props.get("inscription", [])),
            f"<i>{props.get('notes','')}</i>",
            f"Position and wording: <a href=\"{props.get('source_url','')}\">{props.get('source','')}</a>",
        ])
        folium.CircleMarker(location=(lat, lon), radius=8, color=CHISHOLM_COLOR, weight=3, fill=True, fill_color="white",
                            fill_opacity=1, popup=folium.Popup(popup, max_width=340, max_height=300)).add_to(layer)
    layer.add_to(m)


def add_old_map(m):
    """The 1839 sheet as a see-through layer, off until it is ticked. The picture is stored in the page."""
    with open(SHEET_POINTS) as f:
        bounds = json.load(f)["overlay_bounds"]
    # Between the background and the lines, so the roads stay on top and can be clicked.
    folium.map.CustomPane("old-map", z_index=350).add_to(m)
    folium.raster_layers.ImageOverlay(
        image=SHEET_IMAGE, bounds=bounds, opacity=0.65, pane="old-map", show=False, pixelated=False,
        name="1839 Sandusky map (see-through)",
        attribution="1839 map: Austin History Center, Austin Public Library, C00038").add_to(m)


def build_cattle_trails():
    """All four cattle trails, whole, with a legend."""
    m = folium.Map(location=[34.5, -98.0], zoom_start=5, tiles=None, zoom_snap=0.5)
    folium.TileLayer(**BACKGROUND).add_to(m)
    add_route(m, CAMINO_PATH, CAMINO_LABEL, CAMINO_COLOR, show=False)
    for file, name, color, years, destination in CATTLE_TRAILS:
        # Dashes for the two roughest. The others come in county pieces too short for dashes when zoomed out.
        add_route(m, os.path.join(DATA_DIR, file), name, color, "10 8" if name in ROUGHEST else None,
                  shared="shared with the Chisholm Trail")
    west, south, east, north = CATTLE_FRAME
    m.fit_bounds([(south, west), (north, east)])
    folium.LayerControl(collapsed=False).add_to(m)
    rows = "".join(f'''
      <div style="margin-top: 7px; padding-left: 34px; position: relative;">
        <span style="position: absolute; left: 0; top: 7px; width: 26px; border-top: 4px {"dashed" if name in ROUGHEST else "solid"} {color};"></span>
        <b>{name}</b>, {years}<br>To {destination}
      </div>''' for _, name, color, years, destination in CATTLE_TRAILS)
    m.get_root().html.add_child(folium.Element(f'''
    <details open id="legend" style="position: fixed; bottom: 26px; left: 10px; z-index: 9999; max-width: min(330px, calc(100vw - 48px));
                background: white; padding: 10px 14px; border-radius: 6px;
                box-shadow: 0 1px 4px rgba(0,0,0,0.3); font: 12px/1.4 sans-serif;">
      <summary style="font-size: 15px; font-weight: bold; cursor: pointer;">Texas Cattle Trails</summary>{rows}
      <div style="margin-top: 8px; color: #555;">All lines are approximate; the dashed ones are the roughest. South of San Antonio the
        Great Western and the Chisholm share a line. Click a line for its source.</div>
    </details>
    <script>if (innerWidth < 600) document.getElementById("legend").open = false;</script>'''))
    m.save(os.path.join(OUT_DIR, "texas_cattle_trails.html"))


def build_interactive(mode):
    with open(TRAILS_PATH) as f:
        trails_gj = json.load(f)
    with open(DAMS_PATH) as f:
        dams_gj = json.load(f)

    m = folium.Map(location=[30.30, -97.80], zoom_start=11, tiles=None)
    folium.TileLayer(**BACKGROUND).add_to(m)
    if mode == "overview":
        add_old_map(m)
    if mode in ("overview", "camino"):
        add_route(m, CAMINO_PATH, CAMINO_LABEL, CAMINO_COLOR)
        add_route(m, CHISHOLM_PATH, CHISHOLM_LABEL, CHISHOLM_COLOR, "10 6")
        add_markers(m)

    # On the two trails' own map the other layers are off until they are ticked.
    others = mode != "camino"
    if mode in ("trails", "overview", "camino"):
        trail_layer = folium.FeatureGroup(name="1839 trail alignments (Republic era)", show=others)
        for feat in trails_gj["features"]:
            coords = [(lat, lon) for lon, lat in feat["geometry"]["coordinates"]]
            folium.PolyLine(coords, color="#8a5a2b", weight=4, opacity=0.9,
                             popup=folium.Popup(trail_popup(feat["properties"]), max_width=320)).add_to(trail_layer)
        trail_layer.add_to(m)

    if mode in ("dams", "overview", "camino"):
        dam_layer = folium.FeatureGroup(name="Colorado River dams", show=others)
        for feat in dams_gj["features"]:
            lon, lat = feat["geometry"]["coordinates"]
            year = feat["properties"].get("construction_year")
            color = DAM_ERA_COLORS.get(year, "#555555")
            folium.CircleMarker(location=(lat, lon), radius=9, color="white", weight=1.5,
                                 fill=True, fill_color=color, fill_opacity=0.95,
                                 popup=folium.Popup(dam_popup(feat["properties"]), max_width=320)).add_to(dam_layer)
        dam_layer.add_to(m)

    if mode == "camino":
        add_wagon_route(m, show=False)

    if mode in ("dams", "camino"):
        west, south, east, north = DAMS_FRAME if mode == "dams" else CAMINO_FRAME
        m.fit_bounds([(south, west), (north, east)])

    folium.LayerControl(collapsed=False).add_to(m)

    title_map = {
        "trails": "1839 Republic-Era Trails, Austin & Vicinity",
        "dams": "Colorado River Dams, Lake Buchanan to Austin — Construction Timeline",
        "overview": "Austin-Area Historical Infrastructure Overview",
        "camino": "El Camino Real and the Chisholm Trail, Austin to San Marcos",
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
        "camino": "el_camino_real_central_texas.html",
    }[mode]
    m.save(os.path.join(OUT_DIR, out_name))


if __name__ == "__main__":
    build_trails_map()
    build_dams_map()
    build_overview_map()
    build_interactive("trails")
    build_interactive("dams")
    build_interactive("overview")
    build_interactive("camino")
    build_cattle_trails()
    print("Done. Files written to", OUT_DIR)
