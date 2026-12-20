import { ChevronDown, ChevronRight, Download, Play, Route } from 'lucide-react';
import { useState } from 'react';
import { api } from '../api/client';
import type {
  AlertZone,
  CorridorSummary,
  TripPassesResponse,
  TripReplayResponse,
} from '../types/api';

interface AlertPlansViewProps {
  corridor: CorridorSummary | null;
  zones: AlertZone[];
  zonesMeta: {
    schema: string;
    schema_note: string;
    data_source_indicator: string;
  } | null;
  onTripsSimulated: () => void;
}

export function AlertPlansView({
  corridor,
  zones,
  zonesMeta,
  onTripsSimulated,
}: AlertPlansViewProps) {
  const [directionFilter, setDirectionFilter] = useState<'all' | 'forward' | 'reverse'>('all');
  const [expandedZoneIds, setExpandedZoneIds] = useState<Set<number>>(new Set());

  // Trip replay state
  const [simSeed, setSimSeed] = useState(42);
  const [simCount, setSimCount] = useState(3);
  const [simLoading, setSimLoading] = useState(false);
  const [simError, setSimError] = useState<string | null>(null);
  const [tripIds, setTripIds] = useState<number[]>([]);
  const [selectedTripId, setSelectedTripId] = useState<number | ''>(1);
  const [timeShift, setTimeShift] = useState('19:00');
  const [replayLoading, setReplayLoading] = useState(false);
  const [replayData, setReplayData] = useState<TripReplayResponse | null>(null);
  const [passesData, setPassesData] = useState<TripPassesResponse | null>(null);

  if (!corridor) {
    return <div className="empty-state">No corridor selected.</div>;
  }

  const filteredZones = zones.filter(
    (z) => directionFilter === 'all' || z.direction === directionFilter,
  );

  function toggleZone(id: number) {
    setExpandedZoneIds((prev) => {
      const next = new Set(prev);
      if (next.has(id)) {
        next.delete(id);
      } else {
        next.add(id);
      }
      return next;
    });
  }

  async function handleSimulateTrips() {
    if (!corridor) return;
    setSimLoading(true);
    setSimError(null);
    try {
      const res = await api.simulateTrips({
        corridor_id: corridor.id,
        seed: simSeed,
        count: simCount,
      });
      setTripIds(res.trip_ids);
      if (res.trip_ids.length > 0) {
        setSelectedTripId(res.trip_ids[0]);
      }
      onTripsSimulated();
    } catch (err) {
      setSimError(err instanceof Error ? err.message : 'Failed to simulate trips');
    } finally {
      setSimLoading(false);
    }
  }

  async function handleRunReplayAndPasses() {
    if (selectedTripId === '') return;
    setReplayLoading(true);
    setSimError(null);
    try {
      const [replay, passes] = await Promise.all([
        api.getTripReplay(Number(selectedTripId), timeShift.trim() || undefined),
        api.getTripPasses(Number(selectedTripId)),
      ]);
      setReplayData(replay);
      setPassesData(passes);
    } catch (err) {
      setSimError(err instanceof Error ? err.message : 'Failed to load trip replay');
    } finally {
      setReplayLoading(false);
    }
  }

  return (
    <div>
      <div className="page-intro">
        <div>
          <h1 className="page-title">Alert Plans</h1>
          <p className="page-lead">
            Directional lead-in zones and driver advisories for {corridor.name}.
          </p>
        </div>

        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, alignItems: 'center' }}>
          <select
            aria-label="Filter zones by direction"
            className="select-clean"
            value={directionFilter}
            onChange={(e) => setDirectionFilter(e.target.value as 'all' | 'forward' | 'reverse')}
          >
            <option value="all">All directions ({zones.length})</option>
            <option value="forward">Forwardbound</option>
            <option value="reverse">Reversebound</option>
          </select>

          <a
            className="btn btn-secondary"
            href={api.getExportGeoJsonUrl(corridor.id)}
            download={`corridor_${corridor.id}_zones.geojson`}
          >
            <Download size={14} aria-hidden="true" />
            <span>GeoJSON</span>
          </a>

          <a
            className="btn btn-secondary"
            href={api.getExportCsvUrl(corridor.id)}
            download={`corridor_${corridor.id}_zones.csv`}
          >
            <Download size={14} aria-hidden="true" />
            <span>CSV</span>
          </a>
        </div>
      </div>

      {filteredZones.length === 0 ? (
        <div className="empty-state">No alert zones available for this filter.</div>
      ) : (
        <div className="zone-stack">
          {filteredZones.map((zone) => {
            const isOpen = expandedZoneIds.has(zone.id);
            return (
              <article key={zone.id} className="zone-item">
                <div className="zone-summary">
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 5 }}>
                    <span
                      className={`tag ${
                        zone.direction === 'forward' ? 'tag-forest' : 'tag-blue'
                      }`}
                    >
                      {zone.direction}bound
                    </span>
                    <span className="tabular" style={{ fontSize: 12.5, color: 'var(--charcoal-muted)' }}>
                      {Math.round(zone.lead_in_distance_m)} m lead-in
                    </span>
                  </div>

                  <div>
                    <div style={{ fontWeight: 600, fontSize: 14.5 }}>
                      #{zone.priority_rank} · {zone.section_id} — {zone.section_name}
                    </div>
                    <p style={{ fontSize: 13.5, color: 'var(--charcoal-muted)', marginTop: 4 }}>
                      {zone.message_en}
                    </p>
                  </div>

                  <button
                    type="button"
                    className="zone-expand-btn"
                    aria-expanded={isOpen}
                    onClick={() => toggleZone(zone.id)}
                  >
                    {isOpen ? (
                      <ChevronDown size={14} aria-hidden="true" />
                    ) : (
                      <ChevronRight size={14} aria-hidden="true" />
                    )}
                    <span>{isOpen ? 'Hide' : 'Inspect'}</span>
                  </button>
                </div>

                {isOpen && (
                  <div className="zone-details">
                    <div style={{ marginBottom: 10 }} lang="hi">
                      <strong>Hindi advisory:</strong> {zone.message_hi}
                    </div>
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px 20px' }} className="tabular">
                      <span>
                        <strong>Lead-in start:</strong> {Math.round(zone.lead_in_start_m)} m
                      </span>
                      <span>
                        <strong>Active hours:</strong> {zone.active_hours}
                      </span>
                      <span>
                        <strong>Repeat suppression:</strong> {zone.repeat_alert_suppression_minutes} min
                      </span>
                      <span>
                        <strong>Illustrative ref. speed:</strong> {zone.reference_speed_kmh} km/h (planning only)
                      </span>
                      <span>
                        <strong>Priority score:</strong> {zone.priority_score.toFixed(2)}
                      </span>
                      <span>
                        <strong>Exposure:</strong>{' '}
                        {Number(zone.evidence_fields?.exposure_score ?? 0).toFixed(1)}
                      </span>
                    </div>
                  </div>
                )}
              </article>
            );
          })}
        </div>
      )}

      {/* Collapsible Schema & Simulated Trip Replay */}
      <details className="editorial-details">
        <summary>
          <span>Simulated Trip Replay &amp; Schema Notes (Synthetic Demo Data)</span>
          <ChevronDown size={16} aria-hidden="true" />
        </summary>
        <div className="editorial-details-body">
          <p style={{ marginBottom: 14 }}>
            <strong>Note:</strong> {zonesMeta?.schema_note} Data source:{' '}
            <strong>{zonesMeta?.data_source_indicator}</strong>. Simulated trips below are synthetic
            demonstration trajectories and do not represent real-world traffic speeds.
          </p>

          <div
            style={{
              display: 'flex',
              flexWrap: 'wrap',
              gap: 10,
              alignItems: 'flex-end',
              paddingBottom: 14,
              borderBottom: '1px solid var(--border)',
              marginBottom: 14,
            }}
          >
            <div>
              <label htmlFor="sim-seed" style={{ display: 'block', fontSize: 12, fontWeight: 600 }}>
                Seed
              </label>
              <input
                id="sim-seed"
                type="number"
                className="select-clean"
                style={{ width: 84 }}
                value={simSeed}
                onChange={(e) => setSimSeed(Number(e.target.value))}
              />
            </div>

            <div>
              <label htmlFor="sim-count" style={{ display: 'block', fontSize: 12, fontWeight: 600 }}>
                Trips
              </label>
              <input
                id="sim-count"
                type="number"
                min={1}
                max={50}
                className="select-clean"
                style={{ width: 76 }}
                value={simCount}
                onChange={(e) => setSimCount(Number(e.target.value))}
              />
            </div>

            <button
              type="button"
              className="btn btn-secondary"
              onClick={handleSimulateTrips}
              disabled={simLoading}
            >
              <Route size={13} aria-hidden="true" />
              <span>{simLoading ? 'Simulating…' : 'Simulate Trips'}</span>
            </button>

            <div style={{ marginLeft: 'auto', display: 'flex', flexWrap: 'wrap', gap: 8, alignItems: 'flex-end' }}>
              <div>
                <label htmlFor="trip-id-input" style={{ display: 'block', fontSize: 12, fontWeight: 600 }}>
                  Trip ID
                </label>
                {tripIds.length > 0 ? (
                  <select
                    id="trip-id-input"
                    className="select-clean"
                    value={selectedTripId}
                    onChange={(e) => setSelectedTripId(Number(e.target.value))}
                  >
                    {tripIds.map((id) => (
                      <option key={id} value={id}>
                        Trip #{id}
                      </option>
                    ))}
                  </select>
                ) : (
                  <input
                    id="trip-id-input"
                    type="number"
                    className="select-clean"
                    style={{ width: 84 }}
                    value={selectedTripId}
                    onChange={(e) =>
                      setSelectedTripId(e.target.value ? Number(e.target.value) : '')
                    }
                  />
                )}
              </div>

              <div>
                <label htmlFor="time-shift-input" style={{ display: 'block', fontSize: 12, fontWeight: 600 }}>
                  Time Shift
                </label>
                <input
                  id="time-shift-input"
                  type="text"
                  className="select-clean"
                  style={{ width: 84 }}
                  value={timeShift}
                  onChange={(e) => setTimeShift(e.target.value)}
                />
              </div>

              <button
                type="button"
                className="btn btn-primary"
                onClick={handleRunReplayAndPasses}
                disabled={replayLoading || selectedTripId === ''}
              >
                <Play size={13} aria-hidden="true" />
                <span>{replayLoading ? 'Loading…' : 'Run Replay'}</span>
              </button>
            </div>
          </div>

          {simError && <div className="error-banner">{simError}</div>}

          {replayData && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, alignItems: 'center' }}>
                <strong style={{ color: 'var(--charcoal)' }}>
                  Trip #{replayData.trip_id} ({replayData.direction}bound)
                </strong>
                <span className="tag tag-coral">SIMULATED</span>
                {replayData.demo_notice && (
                  <span className="tag tag-mustard">{replayData.demo_notice}</span>
                )}
                <span className="tabular">
                  {replayData.alerts_fired_count} / {replayData.events_count} alerts fired
                </span>
              </div>

              {replayData.events.map((ev) => (
                <div
                  key={`${ev.zone_id}-${ev.section_id}`}
                  style={{
                    display: 'flex',
                    flexWrap: 'wrap',
                    justifyContent: 'space-between',
                    gap: 8,
                    padding: '8px 12px',
                    backgroundColor: 'var(--ivory)',
                    borderRadius: 6,
                  }}
                >
                  <span>
                    <strong>{ev.section_id}</strong> · {ev.section_name} (entry{' '}
                    {Math.round(ev.first_lead_in_entry.chainage_m)} m at{' '}
                    {ev.first_lead_in_entry.speed_kmh.toFixed(1)} km/h simulated)
                  </span>
                  <span className={`tag ${ev.alert_event.fired ? 'tag-forest' : 'tag-mustard'}`}>
                    {ev.alert_event.fired ? 'Alert Fired' : 'Not Fired'}
                  </span>
                </div>
              ))}
            </div>
          )}

          {passesData && (
            <div style={{ marginTop: 12, fontSize: 12.5 }}>
              <strong>Simulated Section Passes (Trip #{passesData.trip_id}):</strong>{' '}
              {passesData.passes
                .map(
                  (p) =>
                    `${p.section_id} mean ${p.mean_speed_kmh.toFixed(1)} km/h (${
                      p.section_aggregate?.p85_status ?? 'simulated'
                    })`,
                )
                .join(' · ')}
            </div>
          )}
        </div>
      </details>
    </div>
  );
}
