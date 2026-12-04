# Local pilot runbook

These are working choices for ARC-OQ-002 (tooling) and ARC-OQ-003 (local
operation), not approved architecture decisions. The reference setup uses
Node.js 22.23.5, npm 10.8.2, Python 3.13.18, and pip 26.2.2. The npm lockfile
pins the frontend tree; the backend requirements pin direct dependencies.

## Install, build, and check

Use a clean checkout for release qualification. From the repository root:

```sh
python -m venv backend/.venv
. backend/.venv/bin/activate
python -m pip install 'pip==26.2.2'
python -m pip install -r backend/requirements.txt
(cd frontend && npm ci --include=dev --no-audit && npm run build)
```

The build writes `frontend/dist`. If rebuilding in an existing pilot checkout,
stop the host and retain the current complete build as `frontend/dist.previous`
before building. Archive any existing `dist.previous` with its release records
before replacing it. Do not copy into an existing artifact or mix assets from
different builds.

Run all four checks from the root with the backend environment active:

| Check | Tool | Command |
| --- | --- | --- |
| Frontend lint | ESLint 10.16.0 | `(cd frontend && npm run lint)` |
| Frontend tests | Jest 30.5.2 | `(cd frontend && npm test)` |
| Backend lint | Ruff 0.17.6 | `(cd backend && ruff check .)` |
| Backend tests | pytest 9.2.0 | `(cd backend && python -m pytest)` |

If needed, run `(cd frontend && npm run dev)` for frontend development. For
backend preview, launch `python -m uvicorn backend.api.main:app --host 127.0.0.1
--port 8000` from the root, with the pilot stopped. Preview's `/api/health`
does not require a build. Use a separate non-pilot browser profile for all
development, preview, and browser testing, even when preview uses the pilot
URL. Unit tests use jsdom or an in-process ASGI transport and temporary build
directories; they do not require a running pilot or real pilot data.

## Dependency release gate and SBOMs

Run release tooling outside the pilot session. Set `RELEASE_DIR` to a new
absolute path in the release archive, not under `frontend/dist`. Use npm 10.8.2
for the frontend audit and CycloneDX export. Install the backend tools in a
separate environment so they do not change the dependency inventory:

```sh
: "${RELEASE_DIR:?Set RELEASE_DIR to a new absolute release archive path}"
mkdir "$RELEASE_DIR"
python -m venv backend/.venv/release-tools
TOOLS="$PWD/backend/.venv/release-tools/bin"
"$TOOLS/python" -m pip install 'pip-audit==2.10.1' 'cyclonedx-bom==9.0.2'
backend/.venv/bin/python -m pip freeze --all > "$RELEASE_DIR/backend.freeze.txt"
```

Scan both transitive trees, including dependencies used for building and testing:

```sh
(cd frontend && npm audit --include=dev --include=optional --include=peer \
  --audit-level=high --json) > "$RELEASE_DIR/frontend-audit.json"
"$TOOLS/pip-audit" --vulnerability-service pypi --no-deps --disable-pip \
  -r "$RELEASE_DIR/backend.freeze.txt" --format json \
  --output "$RELEASE_DIR/backend-audit.json"
```

`--no-deps` on the backend scans the frozen, already complete environment;
do not substitute the direct-only `requirements.txt`. Review both reports.
`pip-audit` reports any known findings and does not apply a severity filter:
record a severity and source for every finding using its advisory IDs and
maintainer advisories or published CVSS scores. Block release on any High or
Critical finding in either tree, unclassified findings, skipped dependencies,
or a scan that fails to produce a complete report. Resolve issues and rescan
the rebuilt candidate; do not treat a missing report as a pass.

Generate both CycloneDX JSON inventories from that same npm lock and backend
environment, before changing either one:

```sh
(cd frontend && npm sbom --package-lock-only --include=dev \
  --include=optional --include=peer --sbom-format=cyclonedx) \
  > "$RELEASE_DIR/frontend-sbom.cdx.json"
"$TOOLS/cyclonedx-py" environment --output-reproducible --of JSON \
  -o "$RELEASE_DIR/backend-sbom.cdx.json" backend/.venv/bin/python
cp frontend/package.json frontend/package-lock.json backend/requirements.txt "$RELEASE_DIR/"
cp -a frontend/dist "$RELEASE_DIR/dist"
```

Retain the build, both SBOMs, exact dependency inputs, audit reports and
severity decisions together for the current and preceding releases. Record
the source revision, OS and architecture, commands actually run, exit results,
and versions (`node --version`, `npm --version`, `python --version`,
`python -m pip --version`, `"$TOOLS/pip-audit" --version`, and
`"$TOOLS/cyclonedx-py" --version`) with each release. Recreate the dependency
inventories with the saved npm lockfile and, on the same platform and Python
version, a clean backend environment installed from `backend.freeze.txt`.
The frontend SBOM can differ in generated metadata such as its timestamp.
An inventory is not a vulnerability scan or a substitute for the release gate.

## Start and operate the pilot

From the root, with `backend/.venv` active, preview stopped, and the accepted
build in `frontend/dist`, run the tracked command:

```sh
python -m uvicorn backend.api.main:pilot_app --host 127.0.0.1 --port 8000 --no-access-log
```

Open exactly **http://127.0.0.1:8000** in a dedicated pilot browser profile.
Keep one active app tab. The HTML and assets share this single origin. Do not
switch to `localhost`, another port, or another profile. The host binds only
to loopback and disables HTTP access logs. Keep remote diagnostics, telemetry,
and browser remote debugging off. Do not record or transmit task content in
diagnostics. If the build is unavailable, restore or build `frontend/dist`
before using the pilot; `/api/health` is not a pilot readiness check.

## Roll back the build

1. Close the active pilot tab and stop the host (`Ctrl+C`). If no preceding
   build is available at `frontend/dist.previous` or in the release archive,
   stop and obtain it before proceeding.
2. Move the current `frontend/dist` intact to an unused location in its release
   archive. Put the entire retained build in `frontend/dist` (for example,
   `cp -a frontend/dist.previous frontend/dist` once `dist` no longer exists).
   Do not merge directories or swap individual files.
3. Restart with the same command and open **http://127.0.0.1:8000** in the
   same dedicated profile. Open only one tab and do not clear site data.

Rollback changes served files, **not browser data**. It neither restores an
earlier list nor makes an older build compatible with newer stored data.
FEAT-001 adds list verification and recovery guidance before resuming use.
