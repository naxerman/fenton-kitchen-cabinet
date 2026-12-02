# Deploy the demo site (no backend)

The `web/` folder is the whole site. It is static, installable (PWA), and your visitors bring their own key.

Before deploying:
```bash
python3 ingest/fetch.py --all && python3 ingest/chunk.py
python3 tools/build_web_bank.py && python3 tools/build_daily.py && python3 tools/build_index.py
```
Then edit `web/config.js`: set `siteUrl` and `repoUrl`.

## GitHub Pages
1. Repository → Settings → Pages → Build and deployment → Source: **GitHub Actions** (the workflow in `.github/workflows/pages.yml` publishes `web/`).
2. Push to `main`. The site appears at `https://<user>.github.io/<repo>/`.

## Cloudflare Pages
1. Workers & Pages → Create → Pages → Connect to Git → pick the repo.
2. Build command: none. Build output directory: `web`.
3. Save and deploy. Add a custom domain if you like.

## Embedding on your own site
Use `landing/section.html` for a one-page section with a button into the demo, or link straight to the demo.

## If a provider blocks browser calls
The demo calls the provider directly from the browser (CORS). If your provider refuses, either use one that allows it, or run the CLI. No-key mode always works.
