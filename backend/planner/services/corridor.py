"""Corridor loading, UTM projection, chainage calculation, and OSM feature extraction."""
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pyproj
from django.conf import settings
from shapely.geometry import LineString, Point, mapping
from shapely.ops import linemerge


@dataclass
class ExtractedOSMData:
    corridor_name: str
    corridor_ref: str
    utm_epsg: int
    length_m: float
    source_osm_ids: list[int]
    centreline_utm: LineString
    centreline_wgs84: LineString
    dual_carriageway_note: str
    features_utm: dict[str, list[dict[str, Any]]]
    osm_attribution: str = "(c) OpenStreetMap contributors, ODbL"


def utm_epsg_for_lon_lat(lon: float, lat: float) -> int:
    """Compute the appropriate WGS84 UTM EPSG code for a given longitude/latitude."""
    zone = int(math.floor((lon + 180.0) / 6.0) + 1)
    return (32600 + zone) if lat >= 0 else (32700 + zone)


def load_osm_cache(cache_path: Path | None = None) -> dict[str, Any]:
    """Load cached Overpass/OSM JSON from disk."""
    path = cache_path or (settings.CACHE_DIR / "corridor_osm.json")
    if not path.exists():
        raise FileNotFoundError(f"Cached OSM dataset not found at {path}")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _node_lookup(elements: list[dict[str, Any]]) -> dict[int, tuple[float, float, dict[str, str]]]:
    nodes: dict[int, tuple[float, float, dict[str, str]]] = {}
    for el in elements:
        if el.get("type") == "node" and "lat" in el and "lon" in el:
            nodes[el["id"]] = (float(el["lon"]), float(el["lat"]), el.get("tags", {}))
    return nodes


def _way_coords(
    el: dict[str, Any], nodes: dict[int, tuple[float, float, dict[str, str]]]
) -> list[tuple[float, float]]:
    if "geometry" in el and isinstance(el["geometry"], list):
        return [(float(pt["lon"]), float(pt["lat"])) for pt in el["geometry"] if "lon" in pt and "lat" in pt]
    coords: list[tuple[float, float]] = []
    for nid in el.get("nodes", []):
        if nid in nodes:
            lon, lat, _ = nodes[nid]
            coords.append((lon, lat))
    return coords


def _stitch_coherent_centreline(
    candidate_ways: list[dict[str, Any]],
    nodes: dict[int, tuple[float, float, dict[str, str]]],
) -> tuple[LineString, list[int], str]:
    """
    Build a coherent continuous centreline from candidate OSM highway ways.
    Handles dual-carriageway simplification by grouping/filtering oneway carriageways
    and selecting the longest continuous connected component (never stitching
    disconnected segments into a single fake continuous line).
    """
    if not candidate_ways:
        raise ValueError("No matching highway ways found in OSM dataset.")

    # Check for dual carriageway (oneway=yes ways)
    oneway_ways = [w for w in candidate_ways if w.get("tags", {}).get("oneway") == "yes"]
    non_oneway_ways = [w for w in candidate_ways if w.get("tags", {}).get("oneway") != "yes"]

    dual_note = ""
    selected_ways = candidate_ways
    if len(oneway_ways) > len(candidate_ways) * 0.4:
        # Simplified dual-carriageway handling: group into connected components,
        # which naturally separates opposite-direction oneway carriageways, and
        # pick the longest continuous carriageway component.
        dual_note = (
            "Dual-carriageway simplification applied: OSM represents divided highway "
            "directions as separate oneway=yes ways. Selected the longest continuous "
            "carriageway component as the planning centreline; opposite carriageway ways "
            "were not merged across gaps."
        )
        # Prefer oneway ways + non-oneway bridges/links only if connected
        selected_ways = oneway_ways if len(oneway_ways) >= 2 else candidate_ways

    # Build LineStrings for each way
    way_lines: list[tuple[int, LineString]] = []
    for w in selected_ways:
        coords = _way_coords(w, nodes)
        if len(coords) >= 2:
            way_lines.append((w["id"], LineString(coords)))

    if not way_lines and non_oneway_ways:
        for w in non_oneway_ways:
            coords = _way_coords(w, nodes)
            if len(coords) >= 2:
                way_lines.append((w["id"], LineString(coords)))

    if not way_lines:
        raise ValueError("Candidate highway ways have insufficient coordinates.")

    # Merge touching segments using shapely.ops.linemerge
    merged = linemerge([line for _, line in way_lines])
    if merged.geom_type == "LineString":
        components = [merged]
    elif merged.geom_type == "MultiLineString":
        components = list(merged.geoms)
    else:
        components = [way_lines[0][1]]

    # Pick the longest continuous LineString component
    best_line = max(components, key=lambda g: g.length)

    # Record which OSM way IDs contribute to this continuous component
    best_ids = [
        wid for wid, wline in way_lines
        if best_line.distance(wline) < 1e-5 and best_line.buffer(1e-5).contains(wline)
    ]
    if not best_ids:
        best_ids = [wid for wid, _ in way_lines]

    return best_line, best_ids, dual_note


def extract_corridor_from_osm(
    osm_data: dict[str, Any],
    name: str | None = None,
    ref: str | None = None,
) -> ExtractedOSMData:
    """
    Parse OSM JSON, select coherent highway centreline, project to local UTM,
    compute chainage, and extract surrounding road-safety features.
    """
    elements = osm_data.get("elements", [])
    meta = osm_data.get("metadata", {})
    corridor_name = name or meta.get("corridor_name", "Demo Highway Corridor")
    corridor_ref = ref or meta.get("corridor_ref", "NH")

    nodes = _node_lookup(elements)
    ways = [el for el in elements if el.get("type") == "way"]

    # Find candidate main highway ways
    target_ref_norm = (corridor_ref or "").replace(" ", "").upper()
    main_highway_types = {"motorway", "trunk", "primary", "secondary"}

    candidate_ways = []
    for w in ways:
        tags = w.get("tags", {})
        hw = tags.get("highway", "")
        if hw not in main_highway_types:
            continue
        w_ref = tags.get("ref", "").replace(" ", "").upper()
        if target_ref_norm and target_ref_norm != "NH":
            if target_ref_norm in w_ref or w_ref == target_ref_norm:
                candidate_ways.append(w)
        else:
            candidate_ways.append(w)

    if not candidate_ways:
        # Fallback to any trunk/primary ways in the cached extract
        candidate_ways = [
            w for w in ways if w.get("tags", {}).get("highway") in {"trunk", "primary"}
        ]

    centreline_wgs84, source_osm_ids, dual_note = _stitch_coherent_centreline(candidate_ways, nodes)

    centroid = centreline_wgs84.centroid
    utm_epsg = utm_epsg_for_lon_lat(centroid.x, centroid.y)
    to_utm = pyproj.Transformer.from_crs("EPSG:4326", f"EPSG:{utm_epsg}", always_xy=True)

    utm_coords = [to_utm.transform(x, y) for x, y in centreline_wgs84.coords]
    centreline_utm = LineString(utm_coords)
    length_m = float(centreline_utm.length)

    # Identify node IDs belonging to the selected centreline ways for junction detection
    centreline_way_set = set(source_osm_ids)
    centreline_node_ids: set[int] = set()
    for w in ways:
        if w["id"] in centreline_way_set:
            centreline_node_ids.update(w.get("nodes", []))

    intersecting_hw_types = {
        "trunk", "primary", "secondary", "tertiary", "unclassified", "residential",
        "trunk_link", "primary_link", "secondary_link",
    }

    features_utm: dict[str, list[dict[str, Any]]] = {
        "buildings": [],
        "bus_stops": [],
        "schools": [],
        "markets_shops": [],
        "crossings": [],
        "junctions": [],
        "service_roads": [],
        "places": [],
    }

    seen_junction_nodes: set[int] = set()

    # Process nodes
    for nid, (lon, lat, tags) in nodes.items():
        if not tags and nid not in centreline_node_ids:
            continue
        x, y = to_utm.transform(lon, lat)
        pt = Point(x, y)

        hw = tags.get("highway", "")
        amenity = tags.get("amenity", "")
        pt_tag = tags.get("public_transport", "")
        place = tags.get("place", "")

        if "building" in tags:
            features_utm["buildings"].append({"osm_id": nid, "geom": pt, "tags": tags})
        if hw == "bus_stop" or pt_tag == "platform" or amenity == "bus_station":
            features_utm["bus_stops"].append({"osm_id": nid, "geom": pt, "tags": tags})
        if amenity in {"school", "college", "kindergarten"}:
            features_utm["schools"].append({"osm_id": nid, "geom": pt, "tags": tags})
        if "shop" in tags or amenity == "marketplace":
            features_utm["markets_shops"].append({"osm_id": nid, "geom": pt, "tags": tags})
        if hw == "crossing" or "crossing" in tags:
            features_utm["crossings"].append({"osm_id": nid, "geom": pt, "tags": tags})
        if hw in {"traffic_signals", "mini_roundabout"} or "junction" in tags:
            if nid not in seen_junction_nodes:
                seen_junction_nodes.add(nid)
                features_utm["junctions"].append({"osm_id": nid, "geom": pt, "tags": tags})
        if place in {"village", "hamlet", "town", "suburb", "locality"} and tags.get("name"):
            features_utm["places"].append({
                "osm_id": nid,
                "name": tags["name"],
                "place_type": place,
                "geom": pt,
                "tags": tags,
            })

    # Process ways
    for w in ways:
        wid = w["id"]
        tags = w.get("tags", {})
        coords = _way_coords(w, nodes)
        if len(coords) < 2:
            continue

        utm_pts = [to_utm.transform(lon, lat) for lon, lat in coords]
        geom = LineString(utm_pts)
        centroid_pt = geom.centroid

        hw = tags.get("highway", "")
        amenity = tags.get("amenity", "")

        if "building" in tags:
            features_utm["buildings"].append({"osm_id": wid, "geom": centroid_pt, "tags": tags})
        if amenity in {"school", "college", "kindergarten"}:
            features_utm["schools"].append({"osm_id": wid, "geom": centroid_pt, "tags": tags})
        if "shop" in tags or amenity == "marketplace":
            features_utm["markets_shops"].append({"osm_id": wid, "geom": centroid_pt, "tags": tags})
        if amenity == "bus_station":
            features_utm["bus_stops"].append({"osm_id": wid, "geom": centroid_pt, "tags": tags})
        if hw == "service" or "service" in tags:
            features_utm["service_roads"].append({"osm_id": wid, "geom": geom, "tags": tags})

        # Junction detection: intersecting non-centreline highway sharing a node with centreline
        if wid not in centreline_way_set and hw in intersecting_hw_types:
            shared = centreline_node_ids.intersection(w.get("nodes", []))
            for nid in shared:
                if nid not in seen_junction_nodes and nid in nodes:
                    seen_junction_nodes.add(nid)
                    lon, lat, ntags = nodes[nid]
                    jx, jy = to_utm.transform(lon, lat)
                    features_utm["junctions"].append({
                        "osm_id": nid,
                        "geom": Point(jx, jy),
                        "tags": {**ntags, "intersecting_highway": hw},
                    })

    return ExtractedOSMData(
        corridor_name=corridor_name,
        corridor_ref=corridor_ref,
        utm_epsg=utm_epsg,
        length_m=length_m,
        source_osm_ids=source_osm_ids,
        centreline_utm=centreline_utm,
        centreline_wgs84=centreline_wgs84,
        dual_carriageway_note=dual_note,
        features_utm=features_utm,
    )


def compute_chainage_for_point_utm(centreline_utm: LineString, pt_utm: Point) -> float:
    """Compute chainage in metres along the UTM centreline for a UTM point."""
    return float(centreline_utm.project(pt_utm))
