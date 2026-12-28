# GitHub Pages Publishing

This repository publishes the playable game to GitHub Pages from GitHub Actions on pushes to `main` (or by manually dispatching the workflow). Non-main branch pushes do not deploy.

The canonical hosted URL is <https://albion-house.github.io/killbox/>.

Repository settings must allow GitHub Pages deployment from GitHub Actions:

1. Open Settings > Pages.
2. Set Source to GitHub Actions.

The workflow publishes the static site from `src/`, with `src/index.html` forwarding visitors to `src/killbox.html`.

Before uploading the Pages artifact, the workflow now runs the dependency-free
static gate. It checks the entry pages, literal local links and image paths (including
literals in the inline game script). Run the same checks locally:

```sh
python3 tests/static_pages_test.py
python3 scripts/validate-pages.py
```

This is not a replacement for Playwright testing: dynamically assembled asset names,
remote resources and gameplay are outside its scope. A successful check alone does
not confirm that GitHub accepted the Pages deployment.

After repository transfers or Pages setting changes, run the `Publish GitHub Pages` workflow manually from the Actions tab if a new push is not otherwise needed.
