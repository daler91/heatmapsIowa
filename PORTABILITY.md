# Portability Guide

This app is now structured so it can move off Emergent with minimal code changes.

## Recommended deployment shape

For the smoothest setup:

- Deploy the **React frontend** to Vercel
- Deploy the **FastAPI backend** to a Python-friendly host like Railway, Render, Fly.io, or your own server
- Use **MongoDB Atlas** for the database

This split works best because the frontend is static/build-friendly while the backend handles CSV uploads, MongoDB access, and heavier request processing.

## What was made portable

- Frontend API access is centralized in `frontend/src/lib/api.js`
- Frontend no longer hardcodes a single environment variable pattern inside each page
- Added `.env.example` files for frontend and backend
- Added `api/index.py` so the backend app can also be imported from a serverless-style Python entrypoint if needed
- Added Dockerfiles for frontend and backend plus `docker-compose.yml`
- Added a hidden `/setup-check` route with pass/fail deployment checks and export-package download support
- Added `handoff/export-package.json` for handoff-friendly deployment metadata

## Environment variables

### Frontend

Set one of these on your frontend host:

- `REACT_APP_API_BASE_URL=https://your-backend-domain.com`
- or `REACT_APP_BACKEND_URL=https://your-backend-domain.com`

The app will normalize either variable to the `/api` base path automatically.

### Backend

Set these on your backend host:

- `MONGO_URL`
- `DB_NAME`
- `CORS_ORIGINS`

Example:

`CORS_ORIGINS=https://your-frontend-domain.com,http://localhost:3000`

## Vercel-friendly frontend setup

If you deploy the frontend to Vercel:

1. Point the Vercel project at the `frontend/` app
2. Set the build command to your React build command if needed
3. Set `REACT_APP_API_BASE_URL` to your deployed backend URL
4. Add that Vercel frontend domain to backend `CORS_ORIGINS`

## Notes about backend portability

- CSV uploads are processed in memory, so no local disk storage dependency is required
- MongoDB already uses environment variables only
- The backend app entrypoint is importable and can run in traditional servers or serverless-style wrappers
- If you try to run the backend on a serverless platform, large CSV uploads may need request-size and timeout review

## Suggested next portability upgrades

- Add a dedicated backend settings module for typed environment validation
- Add request-size limits and friendlier upload errors
- Add CI smoke tests that run setup-check style verification automatically
- Add a true archive builder if you want downloadable code bundles grouped for handoff