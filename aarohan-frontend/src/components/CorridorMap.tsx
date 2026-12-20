import L from 'leaflet';
import { useEffect, useRef } from 'react';
import type { AlertZone, CorridorSummary, RoadSection } from '../types/api';

interface CorridorMapProps {
  corridor: CorridorSummary;
  sections: RoadSection[];
  zones?: AlertZone[];
  selectedSectionId?: number | null;
  onSelectSection?: (sectionId: number) => void;
  showZones?: boolean;
  directionFilter?: 'all' | 'forward' | 'reverse';
  variant?: 'overview' | 'explore';
}

function toLatLngs(coords: [number, number][]): [number, number][] {
  return coords.map(([lon, lat]) => [lat, lon]);
}

export function CorridorMap({
  corridor,
  sections,
  zones = [],
  selectedSectionId = null,
  onSelectSection,
  showZones = false,
  directionFilter = 'all',
  variant = 'overview',
}: CorridorMapProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<L.Map | null>(null);
  const layerGroupRef = useRef<L.LayerGroup | null>(null);
  const onSelectRef = useRef(onSelectSection);
  useEffect(() => {
    onSelectRef.current = onSelectSection;
  }, [onSelectSection]);

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;

    const map = L.map(containerRef.current, {
      zoomControl: true,
      attributionControl: true,
    });

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution:
        '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors, ODbL',
      maxZoom: 19,
    }).addTo(map);

    const group = L.layerGroup().addTo(map);
    mapRef.current = map;
    layerGroupRef.current = group;

    return () => {
      map.remove();
      mapRef.current = null;
      layerGroupRef.current = null;
    };
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    const group = layerGroupRef.current;
    if (!map || !group) return;

    group.clearLayers();

    const centreCoords = toLatLngs(corridor.centreline_geojson.coordinates);
    if (centreCoords.length > 0) {
      const centreLine = L.polyline(centreCoords, {
        color: '#1F2421',
        weight: 4,
        opacity: 0.72,
      }).addTo(group);
      map.fitBounds(centreLine.getBounds(), { padding: [28, 28] });
    }

    if (showZones) {
      const filteredZones = zones.filter(
        (z) => directionFilter === 'all' || z.direction === directionFilter,
      );

      for (const zone of filteredZones) {
        if (zone.geofence_polygon?.coordinates?.[0]) {
          L.polygon(toLatLngs(zone.geofence_polygon.coordinates[0]), {
            color: zone.direction === 'forward' ? '#1B4332' : '#4A7C9B',
            weight: 1.5,
            fillColor: zone.direction === 'forward' ? '#1B4332' : '#4A7C9B',
            fillOpacity: 0.14,
          })
            .bindPopup(
              `<strong>${zone.section_id} · ${zone.direction}bound</strong><br/>Lead-in: ${Math.round(
                zone.lead_in_distance_m,
              )} m`,
            )
            .addTo(group);
        }

        if (zone.lead_in_location?.coordinates) {
          const [lon, lat] = zone.lead_in_location.coordinates;
          L.circleMarker([lat, lon], {
            radius: 5.5,
            color: '#1F2421',
            weight: 1.5,
            fillColor: zone.direction === 'forward' ? '#1B4332' : '#4A7C9B',
            fillOpacity: 0.95,
          })
            .bindPopup(
              `<strong>Lead-in (${zone.direction})</strong><br/>${zone.section_name}`,
            )
            .addTo(group);
        }
      }
    }

    for (const sec of sections) {
      const secCoords = toLatLngs(sec.geometry.coordinates);
      const isSelected = selectedSectionId === sec.id;
      const color = sec.class === 'pedestrian-exposed' ? '#C85A44' : '#C9971C';

      const line = L.polyline(secCoords, {
        color,
        weight: isSelected ? 10 : 6.5,
        opacity: isSelected ? 1 : 0.88,
      }).addTo(group);

      line.on('click', () => {
        onSelectRef.current?.(sec.id);
      });

      line.bindTooltip(`#${sec.priority_rank} ${sec.section_code} · ${sec.name}`, {
        sticky: true,
      });
    }
  }, [corridor, sections, zones, selectedSectionId, showZones, directionFilter]);

  return (
    <div className="map-shell">
      <div
        ref={containerRef}
        className={variant === 'overview' ? 'map-canvas-overview' : 'map-canvas-explore'}
        aria-label="Interactive corridor road safety map"
      />
      <div className="map-bar">
        <div className="legend-row">
          <span className="legend-item">
            <span className="swatch-line" style={{ backgroundColor: '#1F2421' }} />
            Corridor centreline
          </span>
          <span className="legend-item">
            <span className="swatch-line" style={{ backgroundColor: '#C9971C' }} />
            Junction-only section
          </span>
          {sections.some((s) => s.class === 'pedestrian-exposed') && (
            <span className="legend-item">
              <span className="swatch-line" style={{ backgroundColor: '#C85A44' }} />
              Pedestrian-exposed section
            </span>
          )}
          {showZones && (
            <span className="legend-item">
              <span className="swatch-dot" style={{ backgroundColor: '#1B4332' }} />
              Lead-in zone
            </span>
          )}
        </div>
        <span>Click any highlighted section to inspect</span>
      </div>
    </div>
  );
}
