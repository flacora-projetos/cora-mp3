# Publication and media rights

Read the project's `LICENSE` and `cora/MODIFICACOES.md` before distributing a derivative. The reference base is Downtify 3.16.0 under GNU AGPL-3.0.

- Retain the license, copyright notices and Downtify attribution. Identify your changes and their dates prominently. Keep the covered derivative under the AGPL when distributing it.
- For a modified network service, follow section 13. Prominently offer every remote user free access to the Corresponding Source of the running version. Include modifications and the scripts required to build and install it. Keep private configuration, credentials, user databases and music out of that archive.
- Update the settings.source link in `frontend/src/views/SettingsView.vue`. From an ordinary listener session open **Ajustes → Código-fonte** and verify that the link provides the deployed revision without requiring maintainer privileges. Repeat after each release.

Treat YouTube acquisition as a personal-use feature. Personal use alone grants no permission to copy recordings. Check the source terms and rights for audio, artwork and lyrics before enabling downloads or sharing. Use original or expressly authorized fixtures for testing. Respect access controls and remove unauthorized material.

## Plan the release before building it

Treat this as a project release checklist. Read the complete local license
for the terms that apply to your distribution.
Identify what you are giving people access to.
Separate the running service, downloadable binaries, modified source and media.
Each requires a different check.

| Surface | Verify |
| --- | --- |
| Browser | An ordinary remote user can find the source offer |
| Source archive | License, notices, changes, dates and build inputs are present |
| Container or other binary | Review section 6 and the chosen source delivery method |
| Music library | Verify rights separately for recordings, images and lyrics |
| External services | Check permission for each intended use |

## Preserve notices

Copy LICENSE intact with the covered work.
Preserve existing author notices in the original files.
Use cora/MODIFICACOES.md as the starting point for the change record.
Identify the base version and date each additional modification.
Keep the earlier changes distinguishable from the next release.
Include the notice in the source users actually receive.

`LICENSE:202`

```text
    a) The work must carry prominent notices stating that you modified
    it, and giving a relevant date.

    b) The work must carry prominent notices stating that it is
    released under this License and any conditions added under section
    7.  This requirement modifies the requirement in section 4 to
    "keep intact all notices".
```

Avoid replacing the license file with a link to an upstream homepage.
Make the notice visible in packaged source and review interactive notices.
If you distribute an object build, document how its recipients obtain source.
Check that method against section 6 before publishing.

## Bind source to the running build

`LICENSE:540`

```text
  13. Remote Network Interaction; Use with the GNU General Public License.

  Notwithstanding any other provision of this License, if you modify the
Program, your modified version must prominently offer all users
interacting with it remotely through a computer network (if your version
supports such interaction) an opportunity to receive the Corresponding
Source of your version by providing access to the Corresponding Source
from a network server at no charge, through some standard or customary
means of facilitating copying of software.  This Corresponding Source
shall include the Corresponding Source for any work covered by version 3
of the GNU General Public License that is incorporated pursuant to the
following paragraph.
```

Choose an immutable release identifier before building.
Create the archive from a clean source tree using an explicit allowlist.
Record the archive digest next to the image identifier in a release manifest.
Keep that manifest available to whoever performs a rollback.
A moving default branch can change while a server continues running an older image.

Include the files required to modify and rebuild the deployed program.
Check at least the following project inputs.

- main.py and the complete downtify package, including migrations.
- pyproject.toml, uv.lock and the exported requirements.txt used in Docker.
- frontend sources, HTML entry points, package files and Vite configuration.
- Build helpers, Dockerfile, entrypoint.sh and healthcheck.sh.
- Required installation scripts and sanitized configuration examples.
- LICENSE, attribution and the dated modification record.

Exclude private material when preparing the source tree.
Use synthetic data in tests so removing a database cannot break the build.
Inspect generated assets for private identifiers and embedded secrets.
Never publish a snapshot of a running data volume as build input.

## Connect the offer to Settings

`frontend/src/views/SettingsView.vue:1427`

```vue
              <SettingRow
                :label="t('settings.source')"
                :description="t('settings.sourceHint')"
              >
                <UiButton
                  variant="ghost"
                  icon="arrow-up-right"
```

The next attribute on UiButton is the source href.
Point it at the matching release and keep the visible destination label accurate.
For an independent implementation use a normal keyboard-accessible link.
The following is an example for a server hosting its own source archive.

```html
<a href="/source/release.tar.gz">Código-fonte</a>
```

Provide that route separately if you adopt the example.
Verify GET /source/release.tar.gz with no request body returns the archive.
A generic SPA fallback can return success with an HTML page instead.
Inspect the archive listing and compare the digest to the release manifest.
Repeat from an ordinary account without a maintainer session.

## Rebuild in isolation

Use a new directory with no existing node_modules or Python environment.
Check that dependency installation requires no private project credentials.
Use the same build commands as the image.

`Dockerfile:7`

```text

COPY requirements.txt .

RUN pip install --no-cache-dir --root-user-action ignore -r requirements.txt && \
    pip uninstall --root-user-action ignore -y pip
```

`Dockerfile:20`

```text

COPY frontend/package.json frontend/package-lock.json ./
RUN npm install -g npm@latest && npm ci

COPY frontend/ ./
RUN npm run build
```

Verify the output contains the modified user interface.
Compare the running version with the release manifest as a first check.

`downtify/web/routes/system.py:63`

```python
    try:
        db_ok = db_runtime.healthcheck()
    except Exception:
        logger.opt(exception=True).debug('Database healthcheck failed')
        db_ok = False
    if db_ok is False:
        return JSONResponse(
            {'status': 'database_unavailable'}, status_code=503
        )
    return {'status': 'ok', 'version': state.version}
```

The version alone cannot distinguish two forks sharing an upstream number.
Confirm the specific modification and archive identity separately.
A health test checks version reporting only. It cannot validate a license offer.

## Keep a media rights record

For each test fixture record the origin, permission and permitted audience.
Use a generated tone for conversion and an original illustration for artwork.
Use a short invented line for synchronized lyrics.
Do not include user libraries, external catalog dumps or session cookies.
If a source requires authorization, leave it disabled until permissions are clear.
For shared playlists verify that each recipient may receive the material.
When withdrawing a fixture inspect previews, archives and derivative caches too.

## Reproduce and check from the repository root

```sh
rg -n "settings.source" frontend/src/views/SettingsView.vue
uv sync --frozen
npm --prefix frontend ci
npm --prefix frontend run build
uv run pytest -q tests/test_health.py
npm --prefix frontend test -- src/__tests__/i18n.test.js
```

- `tests/test_health.py` — `test_health_returns_ok_status`
- `frontend/src/__tests__/i18n.test.js`
