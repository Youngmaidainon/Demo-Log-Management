# Demo Log Management — Frontend

> Interactive Single Page Application (SPA) built with **React 19**, **Vite**, and **Recharts** for real-time log exploration, security visualization, alerting, and multi-tenant management.

---

## Features

- 📊 **Security Dashboard**: Real-time event count, timeline distribution graph, severity breakdown, and Top-N widgets (Top IPs, Users, Event Types, Sources).
- 🔍 **Log Explorer**: Live query builder with multi-field search (IP, User, Host, Severity, Action), raw text search, ISO 8601 time filters, and paginated table.
- 🚨 **Alert Center**: Monitor active security incidents, view triggered rules, and manage custom detection alert rules (threshold & sliding window).
- 🔐 **Multi-Tenant RBAC UI**: Automatic tenant-scoped data view for `Viewer` role, and cross-tenant admin management for `Admin` role.
- ⚡ **Optimized Performance**: Lightweight bundle, Gzip compression, and responsive layout.

---

## Tech Stack

| Component | Technology | Version |
|---|---|---|
| **Core UI** | React | 19.x |
| **Build Tool** | Vite | 8.x |
| **Routing** | React Router DOM | 7.x |
| **Charts** | Recharts | 3.x |
| **HTTP Client** | Axios | 1.x |
| **Code Quality** | ESLint | 10.x |
| **Web Server** | Nginx Alpine | 1.27 |

---

## Directory Structure

```
frontend/
├── src/
│   ├── api/          # Axios HTTP client instance & API service functions
│   ├── components/   # Reusable UI components (Navbar, Sidebar, Charts, Filters, Modal)
│   ├── context/      # AuthContext & Theme state management
│   ├── pages/        # Main application views
│   │   ├── DashboardPage.jsx   # Metrics, Timeline chart, Top-N stats
│   │   ├── LogExplorerPage.jsx # Log search table & dynamic filter bar
│   │   ├── AlertsPage.jsx      # Alert incidents list & rule triggers
│   │   ├── SettingsPage.jsx    # Tenant admin, user management & rules
│   │   └── LoginPage.jsx       # User authentication
│   ├── App.jsx       # Root router & route guard definitions
│   ├── main.jsx      # Application entrypoint
│   └── index.css     # Global styles & design tokens
├── public/           # Static public assets
├── Dockerfile        # Multi-stage production build (Node 22 -> Nginx 1.27)
├── package.json      # Dependencies and scripts
└── vite.config.js    # Vite configuration & dev proxy
```

---

## Local Development (Outside Docker)

### 1. Prerequisites
- Node.js 20+ (Node 22 LTS recommended)
- npm 10+

### 2. Install Dependencies
```bash
npm install
```

### 3. Run Development Server
```bash
npm run dev
```
Access the dev server at: `http://localhost:5173`

### 4. Build for Production
```bash
npm run build
```
The compiled static assets will be output to the `dist/` directory.

### 5. Run Lint Check
```bash
npm run lint
```
