# Handoff — React Migration Phase 1: Scaffold

> Phase 1 of the React + Vite migration. Goal: scaffold the frontend,
> wire it into FastAPI, update CI, and verify the full install path.

## 1. State

- **PyPI**: chatwire 1.6.0 (wave 6: accessibility).
- **mbair**: running 1.6.0, healthz green.
- **Tests**: 781 passing.
- **React migration**: Phase 1 starting.

## 2. What this phase ships

### Phase 1: React + Vite + TypeScript scaffold (v2.0.0-alpha.1)

A minimal React app served by FastAPI, with Tailwind CSS 4, the Dracula
theme as design tokens, and the CI pipeline updated to build the
frontend into the wheel. The existing Jinja2 templates continue to work
alongside the new React app (dual-serving during migration).

## 3. Spec — exactly what to build

### 3a. Initialize Vite + React + TypeScript

Create `web/frontend/` with a Vite + React + TypeScript project:

```bash
cd /home/mediafront/git/chatwire/web
npm create vite@latest frontend -- --template react-ts
cd frontend
npm install
```

Then install the core dependencies specified in the greenfield analysis:

```bash
npm install @tanstack/react-query zustand
npm install -D tailwindcss @tailwindcss/vite
```

**Note:** Radix UI is needed in Phase 2, not Phase 1. Don't install it yet.

### 3b. Configure Tailwind CSS 4

Tailwind v4 uses CSS-first configuration. In `web/frontend/src/index.css`:

```css
@import "tailwindcss";

/* Dracula design tokens as CSS custom properties */
:root {
  --color-bg-primary: #282a36;
  --color-bg-secondary: #44475a;
  --color-bg-tertiary: #21222c;
  --color-text-primary: #f8f8f2;
  --color-text-secondary: #6272a4;
  --color-text-muted: #6272a4;
  --color-accent: #bd93f9;
  --color-accent-hover: #caa9fa;
  --color-success: #50fa7b;
  --color-warning: #f1fa8c;
  --color-error: #ff5555;
  --color-info: #8be9fd;
  --color-border: #44475a;
  --color-input-bg: #44475a;
  --color-msg-me: #44475a;
  --color-msg-them: #282a36;
  --color-sidebar-bg: #21222c;
  --color-sidebar-active: #44475a;
  --color-sidebar-hover: #383a4a;
}

@theme {
  --color-bg-primary: var(--color-bg-primary);
  --color-bg-secondary: var(--color-bg-secondary);
  --color-bg-tertiary: var(--color-bg-tertiary);
  --color-text-primary: var(--color-text-primary);
  --color-text-secondary: var(--color-text-secondary);
  --color-text-muted: var(--color-text-muted);
  --color-accent: var(--color-accent);
  --color-accent-hover: var(--color-accent-hover);
  --color-success: var(--color-success);
  --color-warning: var(--color-warning);
  --color-error: var(--color-error);
  --color-info: var(--color-info);
  --color-border: var(--color-border);
  --color-input-bg: var(--color-input-bg);
  --color-msg-me: var(--color-msg-me);
  --color-msg-them: var(--color-msg-them);
  --color-sidebar-bg: var(--color-sidebar-bg);
  --color-sidebar-active: var(--color-sidebar-active);
  --color-sidebar-hover: var(--color-sidebar-hover);
}
```

In `vite.config.ts`, add the Tailwind plugin:

```typescript
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  build: {
    outDir: 'dist',
    emptyOutDir: true,
  },
})
```

### 3c. Create the minimal React app

Replace the Vite boilerplate with a minimal shell that proves the stack works:

**`src/App.tsx`**:
```tsx
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { useState, useEffect } from 'react'

const queryClient = new QueryClient()

function HealthCheck() {
  const [health, setHealth] = useState<{ ok: boolean; release: string } | null>(null)

  useEffect(() => {
    fetch('/healthz')
      .then(r => r.json())
      .then(setHealth)
      .catch(() => setHealth(null))
  }, [])

  return (
    <div className="min-h-screen bg-bg-primary text-text-primary flex items-center justify-center">
      <div className="bg-bg-secondary rounded-lg p-8 shadow-lg max-w-md w-full">
        <h1 className="text-2xl font-bold text-accent mb-4">Chatwire</h1>
        <p className="text-text-secondary mb-4">React + Vite + TypeScript scaffold</p>
        {health ? (
          <div className="space-y-2">
            <p className="text-success">Server: connected</p>
            <p className="text-text-muted">Release: {health.release}</p>
          </div>
        ) : (
          <p className="text-error">Server: disconnected</p>
        )}
      </div>
    </div>
  )
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <HealthCheck />
    </QueryClientProvider>
  )
}
```

**`src/main.tsx`**: Keep Vite's default (renders `<App />` into `#root`).

### 3d. Wire FastAPI to serve the React SPA

In `web/main.py`, add a new route that serves the built React app.
The approach: check if `web/frontend/dist/index.html` exists. If it
does, serve it for a dedicated path (e.g., `/app` or `/v2`). The
existing Jinja2 templates continue to serve at `/` during migration.

Add near the end of `web/main.py` (after all API routes, before the
final catch-all template route):

```python
# --- React SPA (v2 frontend, Phase 1+) ---
_react_dist = Path(__file__).parent / "frontend" / "dist"

if _react_dist.is_dir():
    from starlette.staticfiles import StaticFiles as _SPA_Static
    
    # Serve built assets (JS, CSS, images) at /app/assets/
    app.mount(
        "/app/assets",
        _SPA_Static(directory=_react_dist / "assets"),
        name="react-assets",
    )
    
    @app.get("/app/{path:path}")
    @app.get("/app")
    async def react_spa(request: Request, path: str = ""):
        """Serve React SPA — all /app/* routes return index.html, 
        letting React Router handle client-side routing."""
        return FileResponse(_react_dist / "index.html")
```

Also update `vite.config.ts` to set `base: '/app/'` so asset paths
resolve correctly:

```typescript
export default defineConfig({
  base: '/app/',
  plugins: [react(), tailwindcss()],
  build: {
    outDir: 'dist',
    emptyOutDir: true,
  },
})
```

### 3e. Update pyproject.toml to include built frontend

Add `"frontend/dist/**/*"` to the web package-data so the wheel
includes the pre-built React bundle:

```toml
[tool.setuptools.package-data]
web = ["templates/**/*.html", "static/**/*", "frontend/dist/**/*"]
templates = ["launchd/*.template"]
```

### 3f. Update .gitignore

Add these lines:

```
web/frontend/node_modules/
web/frontend/dist/
```

The `dist/` directory is a build artifact — CI builds it, not git.

### 3g. Update CI workflow

Modify `.github/workflows/publish.yml` to build the React frontend
before building the Python wheel. The `build` job needs Node.js:

```yaml
jobs:
  build:
    name: Build distribution
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5

      - name: Set up Node.js
        uses: actions/setup-node@v4
        with:
          node-version: "22"

      - name: Build React frontend
        working-directory: web/frontend
        run: |
          npm ci
          npm run build

      - name: Set up Python
        uses: actions/setup-python@v6
        with:
          python-version: "3.13"

      - name: Install build
        run: python -m pip install --upgrade build

      - name: Build sdist + wheel
        run: python -m build

      - name: Upload dist artifacts
        uses: actions/upload-artifact@v7
        with:
          name: dist
          path: dist/
```

### 3h. Build and test locally

After all the above:

```bash
cd /home/mediafront/git/chatwire/web/frontend
npm run build
```

Verify `web/frontend/dist/` contains `index.html` and `assets/`.

Then run the existing test suite to confirm nothing broke:

```bash
cd /home/mediafront/git/chatwire
python -m pytest tests/ -v
```

### 3i. Add basic React tests

Install Vitest and React Testing Library:

```bash
cd web/frontend
npm install -D vitest jsdom @testing-library/react @testing-library/jest-dom
```

Add a `vitest.config.ts`:

```typescript
import { defineConfig } from 'vitest/config'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: './src/test-setup.ts',
  },
})
```

Add `src/test-setup.ts`:
```typescript
import '@testing-library/jest-dom'
```

Add `src/App.test.tsx`:
```typescript
import { render, screen } from '@testing-library/react'
import { describe, it, expect } from 'vitest'
import App from './App'

describe('App', () => {
  it('renders the app title', () => {
    render(<App />)
    expect(screen.getByText('Chatwire')).toBeInTheDocument()
  })

  it('renders the scaffold description', () => {
    render(<App />)
    expect(screen.getByText(/React \+ Vite \+ TypeScript scaffold/)).toBeInTheDocument()
  })
})
```

Add a `test` script to `package.json`:
```json
"scripts": {
  "test": "vitest run"
}
```

Run: `npm test` — both tests should pass.

### 3j. Version and commit strategy

- Do NOT bump `_version.py` to 2.0.0 yet. Phase 1 is scaffolding — the
  old UI still works at `/`. The React app lives at `/app` alongside it.
- Do NOT deploy to mbair. Phase 1 is dev-only.
- Do NOT create a tag or trigger PyPI publish.
- Commit atomically: scaffold → tailwind → app → fastapi wiring →
  pyproject → gitignore → CI → tests.

## 4. Task list

- [ ] Chunk 1: Initialize Vite project, install deps, configure Tailwind,
      create minimal App.tsx, wire FastAPI serving, update pyproject.toml,
      update .gitignore, update CI, add Vitest tests, build and verify.

## 5. Follow-ups (Phase 2+)

- Phase 2: Core UI — ConversationList, MessageList, ComposeBox, WebSocket
- Phase 3: Feature parity — all themes, media, settings, export
- Phase 4: Plugin SDK — chatwire-sdk, frontend slots
- Phase 5: Polish — PWA, accessibility (axe-core), Playwright E2E
- Phase 6: Mobile — React Native + Expo
- Phase 7: CI/CD — PyPI + DMG + Homebrew + GitHub Releases
- Phase 8: Extras — Tauri desktop, Docker, npm wrapper

## 6. Next prompt

```
Read docs/HANDOFF.md — it describes Phase 1 of the React + Vite
migration. This is a SCAFFOLD phase — you are setting up the project
structure, not building the full UI.

Execute §3 steps a through j in order. Each step has exact instructions.
Key points:
- The React app lives at web/frontend/ (Vite + React + TypeScript).
- Tailwind CSS 4 with @tailwindcss/vite plugin and Dracula design tokens.
- FastAPI serves the React SPA at /app while existing Jinja2 UI stays at /.
- The vite base must be '/app/' so assets resolve correctly.
- Update pyproject.toml package-data to include frontend/dist/**/*.
- Update .gitignore to exclude node_modules/ and dist/.
- Update .github/workflows/publish.yml to build React before Python wheel.
- Add Vitest + React Testing Library tests.
- Do NOT bump version, do NOT deploy to mbair, do NOT tag for PyPI.
- Commit each logical step atomically with descriptive messages.
- Run `python -m pytest tests/ -v` at the end to confirm nothing broke.
- Run `cd web/frontend && npm test` to confirm React tests pass.
- Run `cd web/frontend && npm run build` to confirm the production build works.

Node.js 22 is available via nvm at ~/.nvm/versions/node/v22.22.2/bin/node.
The nvm init may not run in headless mode — if `node` is not found, run:
  export NVM_DIR="$HOME/.nvm"
  [ -s "$NVM_DIR/nvm.sh" ] && \. "$NVM_DIR/nvm.sh"

When done, update HANDOFF.md: mark chunk 1 complete in §4, update §1
with the new state, and write §6 with the prompt for the next session
(Phase 2 planning — read docs/greenfield-analysis.md and
docs/greenfield-distribution-and-migration.md for the full Phase 2 spec).
```
