@echo off
rem Starts the full local environment (API + web app). Same as `npm run dev`.
cd /d "%~dp0"
where node >nul 2>nul || (echo Node.js 18+ is required: https://nodejs.org/ & exit /b 1)
node scripts\dev.mjs %*
