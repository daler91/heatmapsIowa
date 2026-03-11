# PRD — Iowa Opportunity Atlas

## Original Problem Statement
Help me build a heatmap app. Focusing on Iowa.

## User Choices
- Heatmap type: custom dataset for an economic development non-profit in Iowa
- Map detail: point-based heat spots on a map
- Data source: both built-in demo data and CSV upload
- Main flow: view + filter + click regions/points for details
- Visual style: bold modern data-visualization look

## Architecture Decisions
- Frontend: React app with React Router, Tailwind, Shadcn UI, Recharts, Framer Motion, and React Leaflet
- Backend: FastAPI with MongoDB via Motor
- Map rendering: Leaflet with Carto light basemap and CircleMarker-based heat spots
- Data model: datasets collection + heatmap_points collection with UUID ids and Mongo-safe API responses excluding `_id`
- Upload strategy: CSV upload handled by FastAPI using pandas; demo dataset seeded automatically on startup
- State flow: dashboard pulls bootstrap data, supports filtering, and stores preferred dataset in localStorage for route transitions

## User Personas
1. Program staff at an Iowa economic development nonprofit needing easy visual storytelling
2. Regional stakeholders reviewing hotspots by sector, year, and geography
3. Non-technical staff uploading CSVs and exploring custom Iowa opportunity data

## Core Requirements
- Show Iowa-focused point-based heatmap
- Support custom datasets and a built-in demo dataset
- Allow CSV uploads
- Enable filters and clickable point details
- Present a bold, modern, accessible dashboard experience

## What's Been Implemented
### 2026-03-11
- Built FastAPI heatmap backend with endpoints for dataset listing, dashboard bootstrap data, point details, CSV template guidance, and CSV upload
- Added automatic demo dataset seeding for Iowa economic development signals
- Built React dashboard with hero summary, metrics, interactive Iowa map, filter panel, charts, and detail panel
- Added Dataset Studio route for CSV upload and dataset guidance
- Implemented responsive navigation, animations, and high-contrast styling based on design guidelines
- Added automated backend tests and completed end-to-end UI validation
- Added support for dynamic custom CSV fields, including numeric custom fields that can control marker size and color
- Added automatic custom-field filters, custom-field metadata in dataset summaries, and custom-field rendering across detail panels and dataset views
- Fixed mixed-validity numeric column handling so malformed row values fall back safely instead of removing the field from map styling controls
- Added a second built-in sample dataset: **Iowa City Lending Snapshot**, covering 26 Iowa cities with sample dollars lent, loans count, approval rate, lender type, and target program fields
- Added dataset-level visual defaults so the lending sample automatically opens with color based on dollars lent and circle size based on loans count
- Refactored frontend API access into a shared config layer so the app can point at a non-Emergent backend using environment variables instead of page-level hardcoding
- Added portability support files: `frontend/.env.example`, `backend/.env.example`, root `PORTABILITY.md`, and `api/index.py` for serverless-style backend imports
- Hardened backend CORS parsing so moving the frontend to another host is simpler and more predictable
- Added Docker support with separate frontend/backend Dockerfiles, nginx SPA serving, service-specific docker ignore files, root `.dockerignore`, and `docker-compose.yml`
- Added a hidden `/setup-check` page with simple pass/fail deployment checks, technical details, and export-package download support
- Added handoff assets including `handoff/export-package.json` and a rewritten root `README.md` tailored for moving the app to another host

## Prioritized Backlog
### P0
- None currently blocking core product use

### P1
- Direct automated test hooks for Leaflet markers if deeper map regression coverage is needed
- Dataset deletion/archive controls for uploaded datasets
- CSV validation preview before upload
- Optional dataset-specific labels for summary cards (for example, showing dollars lent instead of generic score language)
- Optional chart container hardening to eliminate transient Recharts width/height warnings during route transitions
- Migrate FastAPI startup/shutdown handlers from `@app.on_event` to lifespan API for long-term framework compatibility

### P2
- Saved filter presets for recurring board or partner reports
- Export/share views for stakeholders
- County boundary overlay and optional clustering modes

## Next Tasks List
- Add dataset management actions (rename/archive/delete)
- Add richer analytics cards and downloadable reports
- Add optional map legends/tooltips customization for different nonprofit programs
