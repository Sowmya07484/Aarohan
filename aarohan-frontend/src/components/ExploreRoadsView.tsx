import { useMemo, useState } from 'react';
import type { AlertZone, CorridorSummary, RoadSection } from '../types/api';
import { CorridorMap } from './CorridorMap';

interface ExploreRoadsViewProps {
  corridor: CorridorSummary | null;
  sections: RoadSection[];
  zones: AlertZone[];
  selectedSectionId: number | null;
  onSelectSection: (sectionId: number) => void;
}

const FEATURE_LABELS: [string, string][] = [
  ['buildings', 'Buildings'],
  ['schools', 'Schools'],
  ['bus_stops', 'Bus stops'],
  ['markets_shops', 'Markets / shops'],
  ['crossings', 'Crossings'],
  ['junctions', 'Junctions'],
  ['service_roads', 'Service roads'],
];

export function ExploreRoadsView({
  corridor,
  sections,
  zones,
  selectedSectionId,
  onSelectSection,
}: ExploreRoadsViewProps) {
  const [showZones, setShowZones] = useState(true);
  const [directionFilter, setDirectionFilter] = useState<'all' | 'forward' | 'reverse'>('all');

  const selectedSection = useMemo(
    () => sections.find((s) => s.id === selectedSectionId) ?? sections[0] ?? null,
    [sections, selectedSectionId],
  );

  if (!corridor) {
    return <div className="empty-state">No corridor selected.</div>;
  }

  return (
    <div>
      <div className="page-intro">
        <div>
          <h1 className="page-title">Explore Roads</h1>
          <p className="page-lead">
            Select any highlighted corridor stretch to inspect its exposure score and mapped OSM evidence.
          </p>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          <label style={{ display: 'inline-flex', alignItems: 'center', gap: 6, fontSize: 13 }}>
            <input
              type="checkbox"
              checked={showZones}
              onChange={(e) => setShowZones(e.target.checked)}
            />
            <span>Alert geofences</span>
          </label>

          {showZones && (
            <select
              aria-label="Filter alert zone direction"
              className="select-clean"
              value={directionFilter}
              onChange={(e) => setDirectionFilter(e.target.value as 'all' | 'forward' | 'reverse')}
            >
              <option value="all">Both directions</option>
              <option value="forward">Forwardbound</option>
              <option value="reverse">Reversebound</option>
            </select>
          )}
        </div>
      </div>

      <div className="explore-grid">
        <CorridorMap
          corridor={corridor}
          sections={sections}
          zones={zones}
          selectedSectionId={selectedSection?.id ?? null}
          onSelectSection={onSelectSection}
          showZones={showZones}
          directionFilter={directionFilter}
          variant="explore"
        />

        <aside className="detail-panel" aria-label="Section details">
          {selectedSection ? (
            <>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8 }}>
                <span className="rank-num tabular">Rank #{selectedSection.priority_rank}</span>
                <span
                  className={`tag ${
                    selectedSection.class === 'pedestrian-exposed' ? 'tag-coral' : 'tag-mustard'
                  }`}
                >
                  {selectedSection.class}
                </span>
              </div>

              <h2 style={{ fontSize: '1.2rem', marginTop: 8 }}>
                {selectedSection.section_code} · {selectedSection.name}
              </h2>

              <dl className="detail-kv">
                <div>
                  <dt>Chainage</dt>
                  <dd className="tabular">
                    {Math.round(selectedSection.start_m)}–{Math.round(selectedSection.end_m)} m
                  </dd>
                </div>
                <div>
                  <dt>Length</dt>
                  <dd className="tabular">{Math.round(selectedSection.length_m)} m</dd>
                </div>
                <div>
                  <dt>Exposure</dt>
                  <dd className="tabular">{selectedSection.exposure_score.toFixed(1)}</dd>
                </div>
                <div>
                  <dt>Priority Score</dt>
                  <dd className="tabular">{selectedSection.priority_score.toFixed(2)}</dd>
                </div>
              </dl>

              <div>
                <div style={{ fontSize: 12, fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--charcoal-muted)' }}>
                  Mapped OSM Evidence
                </div>
                <div className="evidence-chips">
                  {FEATURE_LABELS.map(([key, label]) => (
                    <span key={key} className="evidence-chip tabular">
                      {label}: <strong>{selectedSection.features[key] ?? 0}</strong>
                    </span>
                  ))}
                </div>
                <p style={{ fontSize: 12, color: 'var(--charcoal-muted)', marginTop: 12 }}>
                  Absence in OpenStreetMap indicates unmapped or absent tags, not proof that features do not exist on the ground.
                </p>
              </div>
            </>
          ) : (
            <p style={{ color: 'var(--charcoal-muted)' }}>No sections available.</p>
          )}
        </aside>
      </div>
    </div>
  );
}
