# Demo Log Management — Frontend SPA

> Modern Single Page Application (SPA) built with **React 19**, **Vite 8**, and **Recharts 3** for real-time security telemetry, log exploration, alerting, and multi-tenant management.

---

## Overview

The frontend interface provides a responsive, low-latency UI for security analysts and administrators to investigate logs, monitor real-time threat metrics, configure alerting policies, and manage multi-tenant access.

```
[ Web Browser ]
      │
      ▼ (HTTPS / TLS 1.3)
[ Nginx Reverse Proxy / Static Host ]
      │
      ├─── /* ────────► [ React 19 SPA (Client-side Routing) ]
      │                   ├── Security Dashboard (Timeline & Top-N Charts)
      │                   ├── Log Explorer (Filters, Text Search, Raw Viewer)
      │                   ├── Alert Incident Center (Ack/Resolve & Rules)
      │                   ├── Settings (Tenant Isolation & RBAC Control)
      │                   └── Ingestion Health Panel (Vector Telemetry)
      │
      └─── /api/* ────► [ FastAPI Backend API :8000 ]
```

---

## Key Features

- 📊 **Interactive Security Dashboard**: Real-time KPI summaries, timeline histogram charts with dynamic time-window filtering, severity distribution rings, and Top-N widgets (Top IPs, Users, Event Types, and Sources).
- 🔍 **Log Explorer**: Live query builder with multi-field search (Source, IP, User, Host, Severity, Action), raw text substring search, ISO 8601 time range selectors, and expandable JSON payload inspection.
- 🚨 **Alert Incident Center**: Real-time security incident monitoring, workflow triage (Acknowledge / Resolve), and detection rule management (threshold count and sliding window).
- ⚙️ **Settings & Multi-Tenant RBAC**: Seamless tenant context switching for Administrators, user management, and live system health inspection.
- 📈 **Ingestion Health Panel**: Live observability widget monitoring Vector collector telemetry (events ingested/sec, error counts, and buffer utilization).
- 🎨 **Design System**: Dark-themed, high-contrast security operations center (SOC) aesthetic with glassmorphic styling and CSS tokens.

---

## Tech Stack

| Layer / Tool | Technology | Version | Purpose |
|---|---|---|---|
| **Core UI** | React | `^19.2.6` | Component-based reactive UI |
| **DOM Renderer** | React DOM | `^19.2.6` | Virtual DOM reconciliation |
| **Build Tool / Bundler** | Vite | `^8.0.12` | Instant HMR and optimized production bundling |
| **Client Routing** | React Router DOM | `^7.17.0` | Client-side declarative routing and route guards |
| **Data Visualization** | Recharts | `^3.8.1` | Responsive SVG chart visualizations |
| **HTTP Client** | Axios | `^1.17.0` | Asynchronous API communication with JWT interceptors |
| **Linter & Code Quality** | ESLint | `^10.3.0` | Modern flat config code style enforcement |
| **Container Server** | Nginx Alpine | `1.27` | Lightweight static web server with Gzip compression |

---

## Directory Structure

```
frontend/
├── src/
│   ├── api/              # Axios instance, interceptors & backend API functions
│   ├── components/       # UI components (Layout, IngestionHealthPanel, etc.)
│   ├── context/          # AuthContext (JWT auth state, user profile, active tenant)
│   ├── pages/            # View pages
│   │   ├── DashboardPage.jsx     # Security metrics, timeline charts & Top-N stats
│   │   ├── LogExplorerPage.jsx   # Multi-field log search, filter bar & raw JSON viewer
│   │   ├── AlertsPage.jsx        # Security incident table & alert rules editor
│   │   ├── SettingsPage.jsx      # Multi-tenant management, users & system stats
│   │   └── LoginPage.jsx         # Authentication screen
│   ├── App.jsx           # Root routing table and protected route wrappers
│   ├── main.jsx          # Application bootstrap entrypoint
│   └── index.css         # Global design system, CSS variables & theme tokens
├── public/               # Public static assets & favicon
├── Dockerfile            # Multi-stage production build (Node 22 -> Nginx 1.27)
├── package.json          # Dependencies, scripts and package metadata
├── vite.config.js        # Vite dev server configuration and API proxy
└── eslint.config.js      # Modern ESLint configuration
```

---

## Development & Local Run

### 1. Prerequisites
- Node.js `20.x` or `22.x` (LTS recommended)
- `npm` `10.x` or later

### 2. Install Dependencies
```bash
cd frontend
npm install
```

### 3. Start Development Server
```bash
npm run dev
```
The development server will launch at: `http://localhost:5173`.
All `/api` requests are automatically proxied to the backend at `http://localhost:8000`.

### 4. Run Code Linter
```bash
npm run lint
```

### 5. Build for Production
```bash
npm run build
```
Compiled, minified static files are output to the `dist/` directory ready for deployment.
