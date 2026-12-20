"""Exposure binning, scoring, section merging, naming, and classification."""
from dataclasses import dataclass
from typing import Any

import pyproj
from shapely.geometry import LineString, mapping
from shapely.ops import substring

from planner.services.corridor import ExtractedOSMData


@dataclass
class BinScore:
    index: int
    start_m: float
    end_m: float
    geom_utm: LineString
    counts: dict[str, int]
    feature_ids: dict[str, set[int]]
    score: float
    is_habitation: bool


@dataclass
class MergedSection:
    section_code: str
    name: str
    start_m: float
    end_m: float
    length_m: float
    section_class: str
    exposure_score: float
    features: dict[str, int]
    reference_speed_kmh: int
    geometry_utm: LineString
    geometry_geojson: dict[str, Any]
    data_quality_flags: list[str]


def compute_bins(
    centreline_utm: LineString,
    features_utm: dict[str, list[dict[str, Any]]],
    config: dict[str, Any],
) -> list[BinScore]:
    """Divide the corridor into fixed-size bins and compute weighted exposure scores."""
    bin_size = float(config["bin_size_m"])
    proximities = config["proximities_m"]
    weights = config["exposure_weights"]
    threshold = float(config["habitation_threshold"])

    feature_key_map = {
        "building": "buildings",
        "bus_stop": "bus_stops",
        "school": "schools",
        "market_shop": "markets_shops",
        "crossing": "crossings",
        "junction": "junctions",
        "service_road": "service_roads",
    }

    total_len = float(centreline_utm.length)
    bins: list[BinScore] = []
    idx = 0
    start_m = 0.0
    while start_m < total_len:
        end_m = min(start_m + bin_size, total_len)
        if end_m - start_m < 1e-3:
            break
        bin_geom = substring(centreline_utm, start_m, end_m)
        if bin_geom.geom_type != "LineString":
            start_m = end_m
            continue

        counts: dict[str, int] = {}
        feature_ids: dict[str, set[int]] = {}
        score = 0.0

        for cfg_key, feat_list_key in feature_key_map.items():
            prox = float(proximities[cfg_key])
            w = float(weights[cfg_key])
            matched_ids: set[int] = set()
            for item in features_utm.get(feat_list_key, []):
                if bin_geom.distance(item["geom"]) <= prox:
                    matched_ids.add(item["osm_id"])
            counts[feat_list_key] = len(matched_ids)
            feature_ids[feat_list_key] = matched_ids
            score += len(matched_ids) * w

        bins.append(
            BinScore(
                index=idx,
                start_m=start_m,
                end_m=end_m,
                geom_utm=bin_geom,
                counts=counts,
                feature_ids=feature_ids,
                score=round(score, 3),
                is_habitation=(score >= threshold),
            )
        )
        idx += 1
        start_m = end_m

    return bins


def merge_habitation_bins(
    bins: list[BinScore],
    gap_tolerance_m: float,
    min_length_m: float,
) -> list[list[BinScore]]:
    """
    Merge consecutive habitation bins when the gap between them is <= gap_tolerance_m,
    and filter out merged stretches shorter than min_length_m.
    """
    hab_bins = [b for b in bins if b.is_habitation]
    if not hab_bins:
        return []

    groups: list[list[BinScore]] = [[hab_bins[0]]]
    for b in hab_bins[1:]:
        prev_end = groups[-1][-1].end_m
        gap = b.start_m - prev_end
        if gap <= gap_tolerance_m + 1e-6:
            # Include any intermediate non-habitation bins? No, keep track of span start..end
            groups[-1].append(b)
        else:
            groups.append([b])

    valid_groups = [
        g for g in groups if (g[-1].end_m - g[0].start_m) >= (min_length_m - 1e-6)
    ]
    return valid_groups


def classify_section(feature_counts: dict[str, int]) -> str | None:
    """
    Classify section:
    - pedestrian-exposed: buildings > 0 AND at least one of (bus_stops, schools, markets_shops, crossings) > 0
    - junction-only: otherwise, if junctions > 0
    - None if unsupported (never classify unsupported sections as pedestrian-exposed).
    """
    has_buildings = feature_counts.get("buildings", 0) > 0
    has_ped_magnet = (
        feature_counts.get("bus_stops", 0)
        + feature_counts.get("schools", 0)
        + feature_counts.get("markets_shops", 0)
        + feature_counts.get("crossings", 0)
    ) > 0

    if has_buildings and has_ped_magnet:
        return "pedestrian-exposed"
    if feature_counts.get("junctions", 0) > 0:
        return "junction-only"
    return None


def name_section(
    section_geom_utm: LineString,
    start_m: float,
    places_utm: list[dict[str, Any]],
    max_dist_m: float = 500.0,
) -> str:
    """Name section from nearest village/place node within max_dist_m, else Unnamed section km X.X."""
    best_name = None
    best_dist = max_dist_m + 1e-6
    for p in places_utm:
        d = float(section_geom_utm.distance(p["geom"]))
        if d <= max_dist_m and d < best_dist:
            best_dist = d
            best_name = p["name"]
    if best_name:
        return best_name
    return f"Unnamed section km {start_m / 1000.0:.1f}"


def identify_sections(
    extracted: ExtractedOSMData,
    config: dict[str, Any],
) -> tuple[list[BinScore], list[MergedSection]]:
    """Run full exposure binning, merging, classification, and naming pipeline."""
    bins = compute_bins(extracted.centreline_utm, extracted.features_utm, config)
    groups = merge_habitation_bins(
        bins,
        gap_tolerance_m=float(config["gap_merge_tolerance_m"]),
        min_length_m=float(config["min_section_length_m"]),
    )

    to_wgs84 = pyproj.Transformer.from_crs(
        f"EPSG:{extracted.utm_epsg}", "EPSG:4326", always_xy=True
    )
    ref_speeds = config["reference_speeds_kmh"]
    place_max_dist = float(config.get("place_name_max_distance_m", 500.0))

    sections: list[MergedSection] = []
    sec_num = 1

    for grp in groups:
        start_m = grp[0].start_m
        end_m = grp[-1].end_m
        length_m = end_m - start_m

        # Deduplicate OSM feature IDs across all bins in the merged section
        merged_ids: dict[str, set[int]] = {
            "buildings": set(),
            "bus_stops": set(),
            "schools": set(),
            "markets_shops": set(),
            "crossings": set(),
            "junctions": set(),
            "service_roads": set(),
        }
        for b in grp:
            for k, id_set in b.feature_ids.items():
                merged_ids[k].update(id_set)

        feature_counts = {k: len(v) for k, v in merged_ids.items()}
        feature_counts["habitation_bins"] = len(grp)

        sec_class = classify_section(feature_counts)
        if sec_class is None:
            # Do not classify unsupported sections as pedestrian-exposed
            continue

        sec_geom_utm = substring(extracted.centreline_utm, start_m, end_m)
        if sec_geom_utm.geom_type != "LineString":
            continue

        wgs84_coords = [to_wgs84.transform(x, y) for x, y in sec_geom_utm.coords]
        sec_geom_wgs84 = LineString(wgs84_coords)

        # Exposure score for the merged section: sum of bin scores (transparent & additive)
        # normalized or raw sum; we use sum of bin scores for transparency
        total_exposure = round(sum(b.score for b in grp), 3)

        sec_name = name_section(
            sec_geom_utm,
            start_m,
            extracted.features_utm.get("places", []),
            max_dist_m=place_max_dist,
        )

        ref_speed = int(
            ref_speeds["pedestrian_exposed"]
            if sec_class == "pedestrian-exposed"
            else ref_speeds["junction_only"]
        )

        flags: list[str] = []
        if feature_counts["buildings"] == 0:
            flags.append("missing_mapped_buildings")
        if sec_name.startswith("Unnamed section"):
            flags.append("no_osm_place_within_500m")
        if feature_counts["crossings"] == 0:
            flags.append("no_mapped_crossings_in_osm")

        sections.append(
            MergedSection(
                section_code=f"SEC-{sec_num:03d}",
                name=sec_name,
                start_m=round(start_m, 2),
                end_m=round(end_m, 2),
                length_m=round(length_m, 2),
                section_class=sec_class,
                exposure_score=total_exposure,
                features=feature_counts,
                reference_speed_kmh=ref_speed,
                geometry_utm=sec_geom_utm,
                geometry_geojson=mapping(sec_geom_wgs84),
                data_quality_flags=flags,
            )
        )
        sec_num += 1

    return bins, sections
