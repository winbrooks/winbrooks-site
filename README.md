# winbrooks-site

Static site for winbrooks.com (migrated from Squarespace). Plain HTML/CSS/JS, no framework.

- `python3 build/build.py` regenerates every page from `content/*.json` + `build/image-map.json` (Python 3 standard library only).
- Page text/blocks live in `content/<slug>.json`. Header, nav and footer are in `build/build.py`.
- Styles: `assets/css/style.css`. Lightbox, lazy video, mobile nav: `assets/js/site.js`.
- Images: `assets/img/<slug>/` (WebP + JPG fallback; animated GIFs are looping MP4 + JPG poster). Full-size originals are kept locally in `originals/` (gitignored).
- Preview locally: `python3 -m http.server 8765` then open http://127.0.0.1:8765/
