"""Local development fixture server replicating the angular-ngrx-news-app frontend."""

import http.server
import socketserver
import threading
from pathlib import Path


ANGULAR_APP_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>News App | Angular with NgRx</title>
  <base href="/">
  <style>
    body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; margin: 0; padding: 0; background: #fff; color: #111; }
    .nyt-header { border-bottom: 2px solid #000; text-align: center; padding: 20px 0; }
    .nyt-title { font-family: "Georgia", serif; font-size: 38px; font-weight: bold; letter-spacing: -0.5px; }
    .nyt-sections { border-bottom: 1px solid #e2e2e2; padding: 8px 0; background: #fafafa; }
    .nyt-sections ul { display: flex; flex-wrap: wrap; list-style: none; margin: 0; padding: 0 16px; justify-content: center; gap: 14px; }
    .nyt-sections li { cursor: pointer; font-size: 13px; text-transform: uppercase; font-weight: 600; color: #333; padding: 4px 8px; border-radius: 4px; }
    .nyt-sections li:hover { color: #000; background: #eee; }
    .nyt-sections li.active-section { background: #000; color: #fff; }
    .nyt-navbar { background: #f0f0f0; border-bottom: 1px solid #ddd; padding: 6px 16px; }
    .nyt-navbar ul { display: flex; list-style: none; margin: 0; padding: 0; gap: 10px; }
    .nyt-navbar li { cursor: pointer; font-size: 12px; padding: 2px 8px; border-radius: 12px; background: #e0e0e0; }
    .nyt-navbar li.active-subsection { background: #555; color: #fff; }
    .nyt-news { max-width: 960px; margin: 24px auto; padding: 0 16px; }
    .news-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 20px; }
    .nyt-news-item { border: 1px solid #e0e0e0; border-radius: 6px; padding: 16px; background: #fff; box-shadow: 0 1px 3px rgba(0,0,0,0.05); }
    .nyt-news-item h3 { margin: 0 0 8px 0; font-size: 18px; line-height: 1.3; }
    .nyt-news-item p { margin: 0; color: #555; font-size: 14px; line-height: 1.4; }
    .nyt-news-item .byline { margin-top: 10px; font-size: 11px; color: #888; text-transform: uppercase; }
    .loading-spinner { text-align: center; padding: 40px; font-style: italic; color: #666; }
    .api-error-banner { background: #fee2e2; border: 1px solid #ef4444; color: #b91c1c; padding: 12px; margin: 16px auto; max-width: 960px; border-radius: 4px; }
  </style>
</head>
<body>
  <div class="nyt-header">
    <div class="nyt-title" data-testid="app-title">The New York Times</div>
  </div>

  <div class="nyt-sections">
    <ul id="section-list">
      <li class="active-section" data-section="home" onclick="selectSection('home')">home</li>
      <li data-section="opinion" onclick="selectSection('opinion')">opinion</li>
      <li data-section="world" onclick="selectSection('world')">world</li>
      <li data-section="national" onclick="selectSection('national')">national</li>
      <li data-section="politics" onclick="selectSection('politics')">politics</li>
      <li data-section="business" onclick="selectSection('business')">business</li>
      <li data-section="technology" onclick="selectSection('technology')">technology</li>
      <li data-section="science" onclick="selectSection('science')">science</li>
      <li data-section="health" onclick="selectSection('health')">health</li>
      <li data-section="sports" onclick="selectSection('sports')">sports</li>
    </ul>
  </div>

  <div class="nyt-navbar" id="navbar-subsections">
    <ul id="subsection-list">
      <li class="active-subsection" onclick="filterSubSection('all')">All</li>
      <li onclick="filterSubSection('spotlight')">Spotlight</li>
      <li onclick="filterSubSection('analysis')">Analysis</li>
    </ul>
  </div>

  <div id="error-container" style="display:none;" class="api-error-banner" data-testid="error-banner"></div>

  <div class="nyt-news">
    <div id="news-loading" class="loading-spinner" style="display:none;">Loading section news...</div>
    <div id="news-container" class="news-grid" data-testid="news-grid">
      <!-- Injected News Items -->
    </div>
  </div>

  <script>
    let currentSection = 'home';
    let currentSubSection = 'all';

    async function selectSection(section) {
      currentSection = section;
      document.querySelectorAll('#section-list li').forEach(el => {
        if (el.getAttribute('data-section') === section) {
          el.classList.add('active-section');
        } else {
          el.classList.remove('active-section');
        }
      });

      // Update URL route history (Angular routerLink emulation)
      window.history.pushState({ section }, '', '/section/' + section);
      await fetchNews(section);
    }

    async function filterSubSection(sub) {
      currentSubSection = sub;
      document.querySelectorAll('#subsection-list li').forEach(el => {
        el.classList.toggle('active-subsection', el.textContent.toLowerCase() === sub.toLowerCase());
      });
    }

    async function fetchNews(section) {
      const container = document.getElementById('news-container');
      const loader = document.getElementById('news-loading');
      const errBox = document.getElementById('error-container');
      
      errBox.style.display = 'none';
      loader.style.display = 'block';
      container.innerHTML = '';

      // The exact NYTimes topstories API endpoint called by NewsService in the app
      const apiUrl = `https://api.nytimes.com/svc/topstories/v2/${section}.json?api-key=315a5a51483b469a918246dc2753b339`;

      try {
        const resp = await fetch(apiUrl);
        if (!resp.ok) {
          throw new Error('Backend HTTP ' + resp.status);
        }
        const data = await resp.json();
        loader.style.display = 'none';

        if (data.results && data.results.length > 0) {
          data.results.forEach(item => {
            const card = document.createElement('div');
            card.className = 'nyt-news-item';
            card.innerHTML = `
              <h3>${item.title || 'Untitled'}</h3>
              <p>${item.abstract || ''}</p>
              <div class="byline">${item.byline || 'By Staff'}</div>
            `;
            container.appendChild(card);
          });
        } else {
          container.innerHTML = '<p>No stories available.</p>';
        }
      } catch (e) {
        loader.style.display = 'none';
        errBox.textContent = 'Failed to load news: ' + e.message;
        errBox.style.display = 'block';
      }
    }

    // Initial load
    window.onload = () => {
      const path = window.location.pathname;
      const match = path.match(/\\/section\\/([a-zA-Z0-9]+)/);
      const section = match ? match[1] : 'home';
      selectSection(section);
    };
  </script>
</body>
</html>
"""


class AngularNewsHandler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        # Serve the Angular SPA HTML for all /section/* routes and root
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(ANGULAR_APP_HTML.encode("utf-8"))

    def log_message(self, format, *args):
        pass  # Quiet logging


def start_angular_server(port: int = 4200) -> socketserver.TCPServer:
    """Spins up a background daemon server on 127.0.0.1:4200."""
    server = socketserver.TCPServer(("127.0.0.1", port), AngularNewsHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server
