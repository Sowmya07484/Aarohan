import { RefreshCw } from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';
import { api } from './api/client';
import { AlertPlansView } from './components/AlertPlansView';
import { ExploreRoadsView } from './components/ExploreRoadsView';
import { OverviewView } from './components/OverviewView';
import type {
  AlertZone,
  CorridorSummary,
  HealthResponse,
  QualityReportResponse,
  RoadSection,
} from './types/api';

type NavTab = 'overview' | 'explore' | 'alerts';

export function App() {
  const [activeTab, setActiveTab] = useState<NavTab>('overview');
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [corridors, setCorridors] = useState<CorridorSummary[]>([]);
  const [selectedCorridorId, setSelectedCorridorId] = useState<number | null>(null);
  const [selectedSectionId, setSelectedSectionId] = useState<number | null>(null);

  const [sections, setSections] = useState<RoadSection[]>([]);
  const [sectionsIndicator, setSectionsIndicator] = useState<string>('');
  const [osmAttribution, setOsmAttribution] = useState<string>('(c) OpenStreetMap contributors, ODbL');
  const [zones, setZones] = useState<AlertZone[]>([]);
  const [zonesMeta, setZonesMeta] = useState<{
    schema: string;
    schema_note: string;
    data_source_indicator: string;
  } | null>(null);
  const [quality, setQuality] = useState<QualityReportResponse | null>(null);

  const [loadingInitial, setLoadingInitial] = useState(true);
  const [loadingCorridorData, setLoadingCorridorData] = useState(false);
  const [buildingCorridor, setBuildingCorridor] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadBootstrap = useCallback(async (preferredCorridorId?: number) => {
    setError(null);
    try {
      const [healthRes, corridorsRes] = await Promise.all([
        api.getHealth(),
        api.listCorridors(),
      ]);
      setHealth(healthRes);
      setCorridors(corridorsRes.corridors);

      if (corridorsRes.corridors.length > 0) {
        const nextId =
          preferredCorridorId && corridorsRes.corridors.some((c) => c.id === preferredCorridorId)
            ? preferredCorridorId
            : corridorsRes.corridors[0].id;
        setSelectedCorridorId(nextId);
      } else {
        setSelectedCorridorId(null);
      }
    } catch (err) {
      setError(
        err instanceof Error
          ? `Unable to reach Aarohan API: ${err.message}`
          : 'Unable to reach Aarohan API.',
      );
    } finally {
      setLoadingInitial(false);
    }
  }, []);

  const loadCorridorDetails = useCallback(async (corridorId: number) => {
    setLoadingCorridorData(true);
    setError(null);
    try {
      const [secRes, zoneRes, qualRes] = await Promise.all([
        api.getCorridorSections(corridorId),
        api.getZones(corridorId),
        api.getQualityReport(corridorId),
      ]);
      setSections(secRes.sections);
      setSectionsIndicator(secRes.data_source_indicator);
      setOsmAttribution(secRes.osm_attribution || zoneRes.osm_attribution);
      setZones(zoneRes.zones);
      setZonesMeta({
        schema: zoneRes.schema,
        schema_note: zoneRes.schema_note,
        data_source_indicator: zoneRes.data_source_indicator,
      });
      setQuality(qualRes);
      setSelectedSectionId(secRes.sections[0]?.id ?? null);
    } catch (err) {
      setError(
        err instanceof Error
          ? `Failed to load corridor details: ${err.message}`
          : 'Failed to load corridor details.',
      );
    } finally {
      setLoadingCorridorData(false);
    }
  }, []);

  useEffect(() => {
    void loadBootstrap();
  }, [loadBootstrap]);

  useEffect(() => {
    if (selectedCorridorId !== null) {
      void loadCorridorDetails(selectedCorridorId);
    } else {
      setSections([]);
      setZones([]);
      setQuality(null);
    }
  }, [selectedCorridorId, loadCorridorDetails]);

  async function handleBuildCorridor() {
    setBuildingCorridor(true);
    setError(null);
    try {
      const res = await api.buildCorridor();
      await loadBootstrap(res.corridor.id);
    } catch (err) {
      setError(
        err instanceof Error ? `Build corridor failed: ${err.message}` : 'Build corridor failed.',
      );
    } finally {
      setBuildingCorridor(false);
    }
  }

  function handleInspectSectionFromOverview(sectionId: number) {
    setSelectedSectionId(sectionId);
    setActiveTab('explore');
  }

  const activeCorridor = corridors.find((c) => c.id === selectedCorridorId) ?? null;

  return (
    <div className="app-shell">
      <header className="site-header">
        <div className="header-inner">
          <div className="brand-lockup">
            <span className="brand-title">AAROHAN</span>
            <span className="brand-sub">See the risk. Plan the alert. Protect the stretch.</span>
          </div>

          <nav className="primary-nav" aria-label="Primary navigation">
            <button
              type="button"
              className="nav-tab"
              aria-current={activeTab === 'overview' ? 'page' : undefined}
              onClick={() => setActiveTab('overview')}
            >
              Overview
            </button>
            <button
              type="button"
              className="nav-tab"
              aria-current={activeTab === 'explore' ? 'page' : undefined}
              onClick={() => setActiveTab('explore')}
            >
              Explore Roads
            </button>
            <button
              type="button"
              className="nav-tab"
              aria-current={activeTab === 'alerts' ? 'page' : undefined}
              onClick={() => setActiveTab('alerts')}
            >
              Alert Plans
            </button>
          </nav>

          {corridors.length > 1 && (
            <div className="header-right">
              <select
                aria-label="Select corridor"
                className="select-clean"
                value={selectedCorridorId ?? ''}
                onChange={(e) => setSelectedCorridorId(Number(e.target.value))}
              >
                {corridors.map((c) => (
                  <option key={c.id} value={c.id}>
                    #{c.id} · {c.name}
                  </option>
                ))}
              </select>
            </div>
          )}
        </div>
      </header>

      <main className="main-content">
        {error && (
          <div className="error-banner" role="alert">
            <span>{error}</span>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => void loadBootstrap(selectedCorridorId ?? undefined)}
            >
              <RefreshCw size={13} aria-hidden="true" />
              <span>Retry</span>
            </button>
          </div>
        )}

        {loadingInitial || loadingCorridorData ? (
          <div className="empty-state" role="status">
            Loading corridor data…
          </div>
        ) : (
          <>
            {activeTab === 'overview' && (
              <OverviewView
                health={health}
                corridor={activeCorridor}
                sections={sections}
                sectionsIndicator={sectionsIndicator}
                quality={quality}
                buildingCorridor={buildingCorridor}
                onBuildCorridor={() => void handleBuildCorridor()}
                onInspectSection={handleInspectSectionFromOverview}
              />
            )}

            {activeTab === 'explore' && (
              <ExploreRoadsView
                corridor={activeCorridor}
                sections={sections}
                zones={zones}
                selectedSectionId={selectedSectionId}
                onSelectSection={setSelectedSectionId}
              />
            )}

            {activeTab === 'alerts' && (
              <AlertPlansView
                corridor={activeCorridor}
                zones={zones}
                zonesMeta={zonesMeta}
                onTripsSimulated={() => {
                  if (selectedCorridorId !== null) {
                    void loadBootstrap(selectedCorridorId);
                    void loadCorridorDetails(selectedCorridorId);
                  }
                }}
              />
            )}
          </>
        )}
      </main>

      <footer className="site-footer">
        <div className="footer-inner">
          <span>
            <strong>AAROHAN</strong> · Authority road-safety planning prototype (not a live enforcement system)
          </span>
          <span>{osmAttribution}</span>
        </div>
      </footer>
    </div>
  );
}

export default App;
