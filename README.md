# WayVen - India-First Road-Trip Planner for Cars & Motorcycles

> Intelligent, rule-based highway route and staging trip planner tailored for Indian road conditions, motorcycle saddle limits, expressway prohibitions, wildlife corridor curfews, and transit accommodations with zero initial API spend.

---

## 🌟 Key Capabilities & India-Specific Architecture

1. **Two-Wheeler Expressway Restriction Guardrails**:
   * Automatically detects and reroutes motorcycles away from access-controlled expressways where 2-wheelers are prohibited by NHAI/MSRDC (e.g., **NE-4 Delhi–Mumbai Expressway**, **Samruddhi Mahamarg**, **Bengaluru–Mysuru Expressway NH-275**, **Mumbai–Pune Expressway**).
   * Directs riders to alternative scenic National and State Highways (such as Old NH-48 Khopoli ghat).
2. **Motorcycle Saddle Fatigue & Terrain Logic**:
   * Enforces realistic daily endurance limits for riders:
     - **Chill Pace**: 200–240 km/day (4–5 hrs saddle time)
     - **Balanced Pace**: 300–360 km/day (6–7 hrs saddle time)
     - **Hardcore / Iron Butt**: 450–550 km/day (8–10 hrs dawn-to-dusk)
   * Automatically reduces daily mileage thresholds by ~30% in mountain and ghat regions (Western Ghats, Himachal/Uttarakhand).
3. **Daylight Priority & Night Wildlife Curfews**:
   * Enforces daylight-only riding advisories for unlit rural state highways.
   * Directs travelers to halt before sunset, accounting for wildlife night bans (such as **Bandipur Tiger Reserve NH-766 9:00 PM – 6:00 AM closure**).
4. **Pit-Stop Injection (Fuel & Dhaba Culture)**:
   * **Fuel Stops**: Scheduled every 180–220 km for motorcycles (accounting for 11–14L tank capacities) and 350–450 km for cars. Prioritizes COCO (Company-Owned Company-Operated) outlets.
   * **Hydration / Chai Stops**: Injects dhaba breaks every 90–120 mins for physical fatigue and hydration.
5. **Zero-Spend Mock Mode & Open-Source Maps**:
   * **100% Free**: Operates without any Google credentials or paid cloud APIs.
   * Interactive maps powered by Leaflet & OpenStreetMap.
   * High-fidelity pre-computed iconic Indian corridors (Mumbai–Goa NH-66, Delhi–Manali, Bengaluru–Ooty, Delhi–Jaipur) + algorithmic haversine terrain curvature router for arbitrary Indian coordinates.
   * **Demo Stay Transparency**: All staging stays are clearly tagged with `[DEMO DATA - SIMULATED]` labels and disclaimers.

---

## 🛠️ Technology Stack

| Layer | Technology |
| :--- | :--- |
| **Frontend** | Next.js 15 (App Router), TypeScript, Tailwind CSS, shadcn/ui patterns, Lucide Icons |
| **Map Engine** | Leaflet / OpenStreetMap (Free, Zero API Spend) + Pluggable Google Maps JS Adapter |
| **Backend API**| Python 3.12, FastAPI, Pydantic v2, Pydantic Settings |
| **Database & ORM** | PostgreSQL (Production/Docker) + SQLite aiosqlite (Local Dev), SQLAlchemy 2.0 Async, Alembic |
| **Testing** | `pytest` + `pytest-asyncio` (Backend), `vitest` + React Testing Library (Frontend) |

---

## 🚀 Quickstart Guide

### 1. Backend Setup (FastAPI)

```bash
cd backend

# Create and activate virtual environment
python -m venv venv
# On Windows PowerShell:
.\venv\Scripts\Activate.ps1
# On macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Start backend (defaults to local async SQLite with Zero-Spend Mock Mode)
uvicorn app.main:app --reload --port 8000
```
Backend Swagger API documentation will be available at: `http://localhost:8000/docs`

### 2. Frontend Setup (Next.js)

```bash
cd frontend

# Install dependencies
npm install

# Start local Next.js dev server
npm run dev
```
Open your browser at: `http://localhost:3000`

---

## 🧪 Running Automated Tests

### Backend Test Suite (`pytest`)
```bash
cd backend
.\venv\Scripts\pytest -v
```
*Tests cover motorcycle expressway restrictions, day-splitter fatigue rules, mock route curvature interpolation, demo hotel labeling, and FastAPI trip planning endpoints.*

### Frontend Test Suite (`vitest`)
```bash
cd frontend
npm test
```
*Tests verify vehicle selector state, expressway warning pills, and demo stay disclosure tags.*

---

## 🐳 Docker Deployment

To spin up the complete containerized stack (PostgreSQL + FastAPI + Next.js):

```bash
docker compose up --build
```
- Frontend: `http://localhost:3000`
- Backend API: `http://localhost:8000/api/v1`
- PostgreSQL: `localhost:5432`

---

## 🔒 Security & Data Integrity
* **Provider Abstraction**: All route and hotel access uses Clean Architecture interfaces (`IRouteProvider` and `IHotelProvider`), making live Google Maps integration entirely optional.
* **Zero Secret Leakage**: No API keys are bundled with client-side code.
* **Indian Coordinate Boundaries**: Validates coordinates within Indian territory ($6.0^\circ\text{N} - 37.5^\circ\text{N}$, $68.0^\circ\text{E} - 97.5^\circ\text{E}$).

