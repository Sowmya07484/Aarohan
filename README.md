# Aarohan

> **See the risk. Plan the alert. Protect the stretch.**

Aarohan is a geospatial road-safety planning prototype designed to help road authorities screen highway corridors, identify candidate sections that may need attention, and prepare direction-aware advance-warning plans.

It focuses on the planning gap between **finding a potentially vulnerable road stretch** and **turning that finding into a structured, location-specific warning plan**.

[![Live Prototype](https://img.shields.io/badge/Live%20Prototype-Open%20App-24543F?style=for-the-badge)](https://aarohan-swart.vercel.app)
[![Repository](https://img.shields.io/badge/Repository-GitHub-24292F?style=for-the-badge&logo=github)](https://github.com/Sowmya07484/Aarohan)

---

## At a glance

| | |
|---|---|
| **Challenge theme** | Safer Speeds on Rural Roads and Highways |
| **Primary users** | Highway authorities, State PWD teams, police and district road-safety committees |
| **Prototype corridor** | NH-44, Murthal–Ganaur, Haryana |
| **Planning approach** | OSM-based geospatial screening, segment-level exposure scoring and directional alert-zone generation |
| **Current status** | Working proof of concept; field validation and live alert delivery are future work |

## The problem

High-speed roads often pass near settlements, junctions, bus stops, schools, markets and places where people may cross or travel along the road. These interactions can create situations where road users need more time and awareness to respond.

Road-safety teams need a practical way to:

- Screen a corridor consistently instead of treating the entire road as one uniform stretch.
- Bring nearby mapped road-context features into a transparent planning process.
- Prioritise candidate locations for closer review.
- Translate selected locations into warning plans that account for the direction of travel.

Aarohan explores a repeatable, data-assisted workflow for these tasks. It is a **decision-support and planning tool**, not an enforcement system or a replacement for engineering audits.

## What Aarohan does

Aarohan turns a selected road corridor into a set of candidate sections and proposed directional alert zones.

1. **Load a road corridor** using cached OpenStreetMap (OSM) road data.
2. **Project the geometry** into a suitable metric coordinate reference system and calculate distance along the corridor.
3. **Divide the road into 50-metre bins** for local analysis.
4. **Evaluate nearby mapped features** such as buildings, bus stops, schools, shops/markets, crossings, junctions and service roads using configurable proximity distances and weights.
5. **Merge neighbouring bins** into candidate road sections and calculate a transparent planning-priority score.
6. **Generate forward and reverse alert zones**, with configurable lead-in distance, geofence width and message content.
7. **Replay demonstration trips** to inspect how a trip would interact with proposed zones.
8. **Export the planning output** in GeoJSON and CSV for further GIS review.

### Why the workflow is useful

Many road-safety interventions begin with inspections, crash records, local reports or fixed warning infrastructure. These remain important. Aarohan adds a complementary screening workflow: it processes mapped corridor context into consistently structured candidate sections and converts those sections into directional warning plans.

Its intended efficiency comes from **repeatable segmentation, configurable evidence weights, automated section grouping and reusable GIS exports**. The current prototype has not yet been benchmarked against manual inspections or other road-safety platforms, so it does not claim a measured time or cost reduction.

## How the planning pipeline works

~~~text
OpenStreetMap road geometry + mapped roadside features
                         |
                         v
             Corridor preparation
       (stitching, projection, chainage)
                         |
                         v
              50 m road segmentation
                         |
                         v
         Nearby-feature exposure analysis
                         |
                         v
          Bin grouping and prioritisation
                         |
                         v
          Candidate road sections
                         |
                         v
          Directional alert-zone plans
                         |
             +-----------+-----------+
             |                       |
             v                       v
       GeoJSON / CSV           Trip replay
          exports             (simulated data)
~~~

### Configurable planning parameters

The current configuration includes:

- 50 m analysis-bin size.
- Feature-specific proximity distances and exposure weights.
- A configurable section-merging gap and minimum section length.
- A proposed 1,000 m alert lead-in distance.
- A configurable geofence half-width.
- A repeat-alert suppression interval.
- An illustrative time window and planning reference speeds.

These are **prototype planning parameters**, not universal engineering standards or legally enforceable speed limits. They should be reviewed and calibrated with road-safety authorities before any field deployment.

## Prototype corridor and current results

The current demonstration uses approximately **13.66 km of NH-44 between Murthal and Ganaur, Haryana**.

A recorded end-to-end prototype run produced:

| Output | Recorded result |
|---|---:|
| Analysed corridor length | 13,656.6 m |
| Candidate road sections | 5 |
| Direction-specific alert zones | 10 |
| Demonstration trips generated | 3 |
| Replay events in the illustrated run | 5 |
| Alerts triggered in that replay | 5 of 5 |

**Important interpretation:** all five candidate sections in this recorded run were classified as **junction-only**. The current corridor output did not identify pedestrian-exposed sections. The results describe this prototype run and the available mapped data; they are not a finding that the entire corridor is safe or unsafe.

The replay result demonstrates that the configured alert logic can be exercised against synthetic trip data. It does not demonstrate that real drivers received warnings or changed their behaviour.

## Data, simulation and limitations

Transparency about data is central to this project.

| Component | Current source/status |
|---|---|
| Road geometry | OpenStreetMap data for the selected corridor |
| Roadside context | Available OSM-mapped features; coverage depends on what has been mapped |
| Vehicle trips | **Simulated** |
| Vehicle speeds | **Synthetic demonstration values**, not measured traffic speeds |
| Alert zones | Generated planning outputs; not deployed warnings |
| Alert replay | Software simulation of zone-entry and alert-trigger logic |
| Safety outcomes | Not yet field-measured or validated |

### What this prototype does not claim

- It does not use live GPS, radar or vehicle telemetry.
- It does not send real-time alerts to drivers or integrate with telecom networks.
- It does not establish actual traffic-speed patterns or real-world time-of-day exposure.
- It does not prove a reduction in crashes, injuries or fatalities.
- It does not replace road-safety audits, field surveys, traffic studies or the authority's engineering judgement.
- Missing OSM features must not be interpreted as proof that those features or road users are absent.

### How it could contribute to safer roads

The intended safety pathway is:

**screen a corridor → prioritise candidate sections → plan an advance warning → deliver a warning through a future deployment system → give drivers more time to anticipate a junction or vulnerable road interaction.**

Earlier awareness may encourage a driver to reduce speed, increase attention and prepare for unexpected movements. This could help prevent a collision or reduce its severity, but that impact must be evaluated through a controlled pilot using real data and appropriate safety measures.

## Technology stack

| Layer | Technologies |
|---|---|
| Frontend | React, TypeScript, Vite |
| Mapping | Leaflet |
| Backend | Python, Django |
| Geospatial processing | Shapely, PyProj |
| Data access | OpenStreetMap / cached OSM data |
| Database | SQLite |
| API | Django JSON endpoints |
| Testing | pytest, pytest-django |

## Repository structure

~~~text
Aarohan/
├── backend/
│   ├── config/                 # Django settings and planning configuration
│   ├── data/                   # Cached/demo data
│   ├── planner/
│   │   ├── management/         # Corridor, trip and zone commands
│   │   ├── services/           # Geospatial and planning pipeline
│   │   ├── tests/              # Backend tests
│   │   ├── models.py
│   │   ├── urls.py
│   │   └── views.py
│   ├── config.json             # Configurable planning assumptions
│   ├── manage.py
│   └── requirements.txt
└── aarohan-frontend/
    ├── src/
    │   ├── api/
    │   ├── components/
    │   └── ...
    ├── package.json
    └── vite.config.ts
~~~

## Run locally

### Prerequisites

- Python 3.11 or later.
- Node.js compatible with the installed Vite version (Node.js 20.19+ or 22.12+ recommended).
- npm.

### 1. Clone the repository

~~~bash
git clone https://github.com/Sowmya07484/Aarohan.git
cd Aarohan
~~~

### 2. Start the backend

Open a terminal:

~~~bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py check
python manage.py runserver 8000
~~~

The backend API will be available at:

~~~text
http://127.0.0.1:8000/api/
~~~

Health check:

~~~text
http://127.0.0.1:8000/api/health/
~~~

### 3. Start the frontend

Open a second terminal from the repository root:

~~~bash
cd aarohan-frontend
npm install
cp .env.example .env
npm run dev
~~~

Open the local Vite URL printed in the terminal (normally http://localhost:5173).

The frontend environment variable **VITE_API_BASE_URL** is configured in **aarohan-frontend/.env.example**.

### 4. Run the offline backend demonstration

From the backend directory, with the virtual environment activated:

~~~bash
python manage.py run_demo
~~~

The command runs the end-to-end demonstration using the repository's cached OSM data. It builds the corridor, generates synthetic trips, creates directional alert zones, writes a GeoJSON export and performs a demonstration replay. It is designed to run without fetching live OSM data.

Generated demonstration outputs are written under **backend/data/demo/**.

### 5. Run backend tests

From the backend directory:

~~~bash
pytest
~~~

## API overview

All endpoints are served under **/api/**.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /health/ | Backend health check |
| POST | /corridors/build/ | Build/process a corridor |
| GET | /corridors/ | List available corridors |
| GET | /corridors/{id}/sections/ | Retrieve corridor sections |
| POST | /trips/simulate/ | Generate a demonstration trip |
| GET | /trips/{id}/passes/ | Retrieve trip section passes |
| GET | /trips/{id}/replay/ | Replay a trip against alert zones |
| GET | /zones/?corridor={id} | List proposed alert zones |
| GET | /export/zones.geojson?corridor={id} | Export zones as GeoJSON |
| GET | /export/zones.csv?corridor={id} | Export zones as CSV |
| GET | /quality/{id}/ | Retrieve corridor data-quality information |

The API returns planning and demonstration data. A successful API response is not evidence of a field-validated road-safety intervention.

## Road-safety evaluation plan

Before deployment, Aarohan would need a field pilot with relevant road authorities and local stakeholders. A future evaluation should include:

1. Field verification of mapped junctions, crossings, settlements and other relevant features.
2. Actual vehicle-speed observations collected with appropriate permissions and methods.
3. Review of candidate sections by road-safety engineers and local authorities.
4. Usability and warning-timing tests with representative road users.
5. Measurement of warning reach, driver response and operational reliability.
6. Longer-term monitoring using appropriate crash, conflict and near-miss indicators.

Any claim of safety improvement should be based on measured evidence and a suitable evaluation design.

## Future work

- Expand corridor selection to support multiple village and highway stretches.
- Improve OSM feature coverage and add field-verified road-context data.
- Integrate authorised GPS/radar speed observations.
- Calibrate scoring weights and alert distances with domain experts.
- Evaluate alert timing and driver response in a controlled pilot.
- Explore deployment integrations only after technical, operational and regulatory review.

## Data attribution

Road geometry and mapped features are sourced from **© OpenStreetMap contributors**. OpenStreetMap data is available under the [Open Database License (ODbL)](https://www.openstreetmap.org/copyright). The availability and completeness of mapped features vary by location.

## Demo and project links

- **Live prototype:** https://aarohan-swart.vercel.app
- **Source code:** https://github.com/Sowmya07484/Aarohan
- **Demo video:** _Add the public Google Drive link after uploading._
- **Pitch deck:** _Add the public Google Drive link._
- **Idea submission:** _Add the public Google Drive link._

## Team

_Add the final team name, member names, institutions and contribution summary here._

---

**Aarohan — See the risk. Plan the alert. Protect the stretch.**

*Built as a road-safety planning proof of concept for the Road Safety Innovation Challenge and Hackathon 2027.*
