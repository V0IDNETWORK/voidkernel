# VOIDKERNEL portal

An isolated React and JavaScript portal for introducing VOID OS, exploring an interactive desktop concept, and downloading the available VOIDKERNEL research builds from GitHub Releases. Built with Vite, Three.js, and a dependency-free Node.js production server and releases API.

## Run locally

Use Node.js **22.12 or newer** and npm. From the repository root:

```sh
cd portal
npm ci
npm run dev
```

Open **http://127.0.0.1:5173**. The development server binds to loopback.

## Build and check

```sh
npm run build
npm run check
npm run check:server
npm run preview
```

The production output is `dist/`; the static production preview is **http://127.0.0.1:4173**. `npm run check` validates all six English/Persian guides, their original document paths, exact public documentation snapshots, and the Vercel configuration. When `dist/` exists, it also checks that documentation copies are current and the built HTML, JavaScript imports, and CSS asset references resolve to real files inside the output directory. Run a fresh build before the checks to validate current output.

`npm run check:server` starts and closes an isolated server on an available loopback port. It checks both URL mounts, relative assets, MIME types, health and API responses, HEAD requests, missing files, path restrictions, release filtering, five-minute caching, and offline fallback. Its GitHub responses are injected fixtures; the check makes no external requests.

## Node production server

After building, start the production server:

```sh
npm start
```

The server listens on **http://127.0.0.1:3101** and serves the same build at `/` and `/os/`. `/os` redirects to `/os/`; relative build assets work under either mount. Set `PORT` to change the port. `HOST` defaults to loopback and accepts an explicit IPv4 or IPv6 address for a private proxy. The server is intended for use behind a reverse proxy and serves only `dist/`, with no application-shell fallback for unknown files.

Health checks are `/healthz` and `/os/healthz`. The releases API is `/api/releases` or `/os/api/releases`. The bundled frontend and the production server require no additional production npm dependencies. `npm run dev` and `npm run preview` serve the static frontend and use the saved release snapshot when the Node API is unavailable.

## Experience and editing

- Complete English and Persian interfaces, with right-to-left layout and locally served Space Grotesk and Vazirmatn fonts.
- A visible فارسی / English language control saves the visitor's choice. On a first visit, a Persian browser language selects Persian automatically. Desktop preview messages, section labels, and maker content also follow the selected language.
- The V0IDNETWORK identity uses the supplied metallic VOID artwork through `src/components/NetworkBrand.jsx`. Its local asset is `src/assets/void.jpg`; the compact and emblem variants keep the same artwork across the portal.
- A bilingual maker section introduces V0IDNETWORK and features `zemx.ir` and `wembo.ir` alongside all 12 original website, social, package registry, and contact links: 14 links in total. Edit these in `src/components/MakerSection.jsx` and its `maker-section.css`; email opens the visitor's mail application.
- A procedural Three.js core, lazy-loaded separately from the interface. `src/components/CoreStage.jsx` provides metal/wireframe view controls and a pause control. The core has a still SVG fallback when WebGL is unavailable and supports reduced motion.
- An open source lab in `src/components/ProjectShowcase.jsx` presents the actual VOIDKERNEL repository and the VPM, VPK, and local build tools as CSS 3D artifacts. Native All / Repository / Tools filter buttons work with touch and keyboard, while fine-pointer movement adds optional tilt. Every entry links to the real repository or source file; the tools are part of the VOIDKERNEL repository. Its styles live in `src/components/project-showcase.css`.
- A responsive desktop concept with a terminal, files, and appearance controls. This is a browser-only interface preview: it does not boot an OS or execute shell commands on the visitor’s computer.
- Keyboard-accessible dialogs, navigation, source links, and six built-in guides. Guide content lives in `src/data/guides.js`; interface copy and behavior live in `src/App.jsx`; base design tokens live in `src/styles.css`, with the main visual experience and responsive refinements in `src/experience.css`. Component styles own the maker, brand, showcase, and release panels.
- Release downloads live in `src/components/ReleaseDownloads.jsx` and `src/components/release-downloads.css`. Visitors can select the research kernel or desktop track and filter real release assets by architecture. Loading, unavailable, retry, and dated-snapshot states are explicit.

No Figma connection or design frame was available. `DESIGN.md` and the CSS custom properties provide the design handoff; this implementation has not been synced to a Figma file.

## Curated documentation snapshots

`public/docs/{guideId}.md` contains six reviewed project documents copied byte-for-byte from each guide's repository `sourcePath`. The portal serves these local snapshots so original-document links work even when source changes have not reached GitHub. Only these selected documents are exposed; Vite does not publish the repository tree.

After editing an original document, review it for private content and regenerate its corresponding public copy. `npm run check` rejects stale snapshots. From `portal/`, the following command refreshes all six selected copies after that review:

```sh
node --input-type=module -e "import {copyFile} from 'node:fs/promises'; import {guides} from './src/data/guides.js'; await Promise.all(Object.entries(guides).map(([id,guide]) => copyFile('../'+guide.sourcePath, 'public/docs/'+id+'.md')));"
npm run build
npm run check
```

## Deployment targets

The canonical production address is **https://voidnetwork.ir/os/**. The optional **https://os.voidnetwork.ir/** subdomain requires its own working DNS and TLS. Deployment templates target `94.184.19.180`; see [the deployment guide](deploy/README.md), [subdomain Nginx configuration](deploy/nginx-os.conf), [existing-site path configuration](deploy/nginx-os-path.conf), and [systemd service](deploy/voidkernel-portal.service).

The host was inspected for the January 1, 2027 deployment: the existing site uses a Docker Nginx proxy. The deployment procedure preserves its routes and records artifact checksums, backups, and public verification under the ignored output/deploy directory. The main `voidnetwork.ir` website remains separate; its current content, routes, and TLS configuration are preserved. The subdomain also needs working DNS and TLS before its HTTPS address can be verified.

## Vercel configuration

Create a Vercel project from this repository with these settings:

| Setting | Value |
| --- | --- |
| Root directory | `portal` |
| Framework preset | Vite |
| Install command | `npm ci` |
| Build command | `npm run build` |
| Output directory | `dist` |
| Node.js | A supported version satisfying `>=22.12.0` |

`vercel.json` defines the build output, browser security headers, caching for hashed assets, the `/os/` rewrites, and the snapshot included with `api/releases.js`. The Vercel Node function and `server.mjs` share the fixed-repository release loader in `lib/releases.mjs`. No API token, server-side secret, or required environment variable is needed for public releases. Build only `portal/`; do not publish the repository, OS build directories, logs, or private artifacts. No Vercel deployment has been made.

## Release data

The backend reads the public `V0IDNETWORK/voidkernel` GitHub Releases endpoint, caches normalized responses for five minutes, shares concurrent requests, and bounds upstream requests to six seconds. It excludes drafts, unfinished uploads, and download URLs outside the project repository. Source archive links use the release tag on GitHub.

If GitHub is unavailable, the backend serves `public/releases.json` or its built `dist/releases.json` copy with `source: "snapshot"` and the original `checkedAt` timestamp. The browser also loads the bundled snapshot if the API itself cannot be reached. The UI identifies fallback data as a dated snapshot and offers a retry. Refresh this curated file from the actual GitHub API when public releases change; it must contain real published metadata and uploaded assets.

## Downloads and project boundaries

The checked release snapshot currently contains the **research-kernel bootstrap prerelease** `bootstrap-2026.12.30`: the complete ZIP, x86_64/ARM64/RISC-V architecture archives, and the checksum file are hosted on GitHub Releases. These research builds are distinct from VOID OS Desktop. The live panel discovers newly published Desktop builds, including numbered ISO parts, directly from GitHub. Development publication and Stable acceptance are separate: read the release notes and certification report for the exact build. The saved snapshot must only be refreshed after a release is actually public.

The existing `../site/` is preserved. Its private offline export and `../tools/package_site.py` continue to be separate from this portal, including their media injection and tested-bundle workflow. This application does not replace the exporter, package an ISO, or authorize OS publication.
