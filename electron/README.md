# Karees ERP - Electron desktop shell

Hosts the existing Django app locally. No Python rewrite.

## How it works

1. `main.js` picks a free localhost port.
2. Generates/loads a per-install `SECRET_KEY` and initial admin password
   (stored in Electron `userData`, password shown once in a dialog).
3. Spawns `manage.py desktop_setup` (backup SQLite DB, migrate, seed admin)
   then `manage.py runserver 127.0.0.1:<port>` with `DB_ENGINE=sqlite`.
4. Waits for `GET /health/` to return `{"status": "ok"}`.
5. Opens the window at `http://127.0.0.1:<port>/`.

SQLite DB, media, backups (last 7 kept) and secrets live in
`%APPDATA%/karees-erp-desktop/`.

## Embedded Python

`electron/python/` contains Python 3.14 embeddable + all deps from
`requirements.txt`. Because `._pth` isolates `sys.path`,
`electron/python/Lib/site-packages/sitecustomize.py` locates the backend:

- dev: `<project>/electron/python` -> project root (`../..`)
- packaged: `resources/python` -> `resources/backend`

`main.js` also passes `KAREES_PROJECT_ROOT` as a belt-and-braces override.

## Dev run

```powershell
# terminal 1 - backend (sqlite mode)
$env:DB_ENGINE='sqlite'; karees\Scripts\python manage.py migrate
$env:DB_ENGINE='sqlite'; karees\Scripts\python manage.py runserver

# terminal 2 - shell (needs node 20+)
cd electron; npm install; npm start
```

Or run everything through Electron: `cd electron; npm start`.

## Build an installer

```powershell
karees\Scripts\python scripts\build_desktop.py   # check + collectstatic
cd electron
npm install
npm run dist                                     # runs predist checks, builds NSIS
```

Output: `electron/dist/Karees ERP Setup <version>.exe`.

Packaged layout (both under `resources/`, Python cannot read asar):

- `backend/` - Django project + apps + templates + static + staticfiles
- `python/` - embedded interpreter with site-packages

## Remaining before public release

- Code-sign the installer (needs a cert; unsigned builds are OK for
  internal/single-PC installs) and host the auto-update feed
  (`build.publish.url` in package.json is a placeholder).
- Optional: `pip install -r requirements.txt` cleanup of pip/gunicorn
  from the bundle to shrink size.
- Optional: scheduled DB backup while the app is running (startup backup
  already runs every launch via `desktop_setup`).
