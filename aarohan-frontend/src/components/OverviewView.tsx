import { ChevronDown, RefreshCw } from 'lucide-react';
import type {
  CorridorSummary,
  HealthResponse,
  QualityReportResponse,
  RoadSection,
} from '../types/api';
import { CorridorMap } from './CorridorMap';

interface OverviewViewProps {
  health: HealthResponse | null;
  corridor: CorridorSummary | null;
  sections: RoadSection[];
  sectionsIndicator: string;
  quality: QualityReportResponse | null;
  buildingCorridor: boolean;
  onBuildCorridor: () => void;
  onInspectSection: (sectionId: number) => void;
}

function summarizeClasses(sections: RoadSection[]): string {
  if (sections.length === 0) return 'No sections';
  const counts = new Map<string, number>();
  for (const s of sections) {
    counts.set(s.class, (counts.get(s.class) ?? 0) + 1);
  }
  return Array.from(counts.entries())
    .map(([cls, count]) => `${count} ${cls}`)
    .join(' · ');
}

export function OverviewView({
  health,
  corridor,
  sections,
  sectionsIndicator,
  quality,
  buildingCorridor,
  onBuildCorridor,
  onInspectSection,
}: OverviewViewProps) {
  if (!corridor) {
    return (
      <div className="empty-state">
        <h1 style={{ fontSize: '1.4rem', marginBottom: 8 }}>No corridor loaded</h1>
        <p style={{ marginBottom: 16 }}>
          Extract the corridor centreline and risk sections from the cached OpenStreetMap dataset.
        </p>
        <button
          type="button"
          className="btn btn-primary"
          onClick={onBuildCorridor}
          disabled={buildingCorridor}
        >
          <RefreshCw size={14} aria-hidden="true" />
          <span>{buildingCorridor ? 'Building Corridor…' : 'Build Corridor from OSM'}</span>
        </button>
      </div>
    );
  }

  return (
    <div>
      <div className="page-intro">
        <div>
          <h1 className="page-title">{corridor.name}</h1>
          <p className="page-lead">
            Geospatial risk screening and advance alert-zone planning along {corridor.ref}.
          </p>
        </div>
      </div>

      {/* Primary Map Centrepiece */}
      <CorridorMap
        corridor={corridor}
        sections={sections}
        variant="overview"
        onSelectSection={onInspectSection}
      />

      {/* Three Compact Statistics */}
      <section className="stats-strip" aria-label="Corridor summary">
        <div>
          <div className="stat-label">Corridor Length</div>
          <div className="stat-value tabular">{corridor.length_km.toFixed(2)} km</div>
          <div className="stat-meta tabular">
            {Math.round(corridor.length_m).toLocaleString()} m · UTM EPSG:{corridor.utm_epsg}
          </div>
        </div>

        <div>
          <div className="stat-label">Identified Sections</div>
          <div className="stat-value tabular">{sections.length}</div>
          <div className="stat-meta">{summarizeClasses(sections)}</div>
        </div>

        <div>
          <div className="stat-label">Proposed Alert Zones</div>
          <div className="stat-value tabular">{corridor.alert_zones_count}</div>
          <div className="stat-meta">Forward &amp; reverse lead-in zones</div>
        </div>
      </section>

      {/* Compact Prioritised Section List */}
      <section aria-labelledby="priority-list-heading">
        <div
          style={{
            display: 'flex',
            alignItems: 'baseline',
            justifyContent: 'space-between',
            marginBottom: 12,
          }}
        >
          <h2 id="priority-list-heading" style={{ fontSize: '1.15rem' }}>
            Prioritised Sections
          </h2>
          <span style={{ fontSize: 12.5, color: 'var(--charcoal-muted)' }}>
            Select a stretch to inspect on the map
          </span>
        </div>

        {sections.length === 0 ? (
          <div className="empty-state">No sections identified for this corridor.</div>
        ) : (
          <div className="section-list">
            {sections.map((sec) => (
              <button
                key={sec.id}
                type="button"
                className="section-list-item"
                onClick={() => onInspectSection(sec.id)}
              >
                <span className="rank-num tabular">#{sec.priority_rank}</span>
                <span>
                  <strong style={{ fontWeight: 600 }}>
                    {sec.section_code} · {sec.name}
                  </strong>
                </span>
                <span className="hide-mobile tabular" style={{ color: 'var(--charcoal-muted)', fontSize: 13.5 }}>
                  {Math.round(sec.start_m)}–{Math.round(sec.end_m)} m ({Math.round(sec.length_m)} m)
                </span>
                <span
                  className={`tag ${
                    sec.class === 'pedestrian-exposed' ? 'tag-coral' : 'tag-mustard'
                  }`}
                >
                  {sec.class}
                </span>
                <span className="tabular" style={{ textAlign: 'right', fontWeight: 600, fontSize: 13.5 }}>
                  {sec.priority_score.toFixed(1)} pts
                </span>
              </button>
            ))}
          </div>
        )}
      </section>

      {/* Collapsible Data Quality, Assumptions & Technical Controls */}
      <details className="editorial-details">
        <summary>
          <span>Data Quality, Assumptions &amp; Corridor Rebuild</span>
          <ChevronDown size={16} aria-hidden="true" />
        </summary>
        <div className="editorial-details-body">
          <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
            <div
              style={{
                display: 'flex',
                flexWrap: 'wrap',
                justifyContent: 'space-between',
                alignItems: 'center',
                gap: 12,
              }}
            >
              <div>
                <strong>Data status:</strong> {sectionsIndicator || 'OSM exposure only'}.{' '}
                {quality
                  ? `Simulated trips: ${quality.number_of_simulated_trips} (Real GPX trips present: ${
                      quality.source_labels.real_gpx_trips_present ? 'Yes' : 'No'
                    }).`
                  : ''}
              </div>
              <button
                type="button"
                className="btn btn-secondary"
                onClick={onBuildCorridor}
                disabled={buildingCorridor}
              >
                <RefreshCw size={13} aria-hidden="true" />
                <span>{buildingCorridor ? 'Rebuilding…' : 'Rebuild Corridor from OSM'}</span>
              </button>
            </div>

            {quality && (
              <>
                <p>
                  <strong>Geometry note:</strong> {quality.dual_carriageway_note}
                </p>

                {quality.zero_mapped_building_stretches_exceeding_1km.length > 0 && (
                  <div>
                    <strong>Zero-mapped-building stretches (&gt; 1 km):</strong>{' '}
                    <span className="tabular">
                      {quality.zero_mapped_building_stretches_exceeding_1km
                        .map((z) => `${Math.round(z.start_m)}–${Math.round(z.end_m)} m`)
                        .join(', ')}
                    </span>
                  </div>
                )}

                <ul style={{ margin: 0, paddingLeft: 18, display: 'flex', flexDirection: 'column', gap: 5 }}>
                  {quality.limitations.map((lim, idx) => (
                    <li key={idx}>{lim}</li>
                  ))}
                </ul>
              </>
            )}

            {health && (
              <div style={{ fontSize: 12 }}>
                Config snapshot <code>{health.config_snapshot_hash.slice(0, 12)}</code> · OSM cache:{' '}
                {health.dataset_status.osm_cache_present ? 'Present' : 'Missing'}
              </div>
            )}
          </div>
        </div>
      </details>
    </div>
  );
}
