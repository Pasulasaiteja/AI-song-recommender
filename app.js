/* ════════════════════════════════════════
   VibeMatch AI — app.js
   Connects the UI to the FastAPI backend
════════════════════════════════════════ */

const API = 'http://127.0.0.1:8000';

// ── DOM refs ──────────────────────────────────────────────────────
const statusDot    = document.getElementById('status-dot');
const statusText   = document.getElementById('status-text');

// Home
const songInput    = document.getElementById('song-input');
const artistInput  = document.getElementById('artist-input');
const nInput       = document.getElementById('n-input');
const searchBtn    = document.getElementById('search-btn');
const resultsSection = document.getElementById('results-section');
const resultsSub   = document.getElementById('results-sub');
const cardsGrid    = document.getElementById('cards-grid');
const clearBtn     = document.getElementById('clear-btn');
const errorBanner  = document.getElementById('error-banner');
const errorMsg     = document.getElementById('error-msg');

// Explore
const genreGrid    = document.getElementById('genre-grid');
const sliderDance  = document.getElementById('slider-dance');
const sliderEnergy = document.getElementById('slider-energy');
const sliderTempo  = document.getElementById('slider-tempo');
const sliderInstr  = document.getElementById('slider-instr');
const valDance     = document.getElementById('val-dance');
const valEnergy    = document.getElementById('val-energy');
const valTempo     = document.getElementById('val-tempo');
const valInstr     = document.getElementById('val-instr');
const vibeBtn      = document.getElementById('vibe-btn');
const vibeN        = document.getElementById('vibe-n');
const vibeResultsSection = document.getElementById('vibe-results-section');
const vibeResultsSub     = document.getElementById('vibe-results-sub');
const vibeCardsGrid      = document.getElementById('vibe-cards-grid');
const vibeClearBtn       = document.getElementById('vibe-clear-btn');
const vibeErrorBanner    = document.getElementById('vibe-error-banner');
const vibeErrorMsg       = document.getElementById('vibe-error-msg');

const loadingOverlay = document.getElementById('loading-overlay');

let selectedGenre = null;

// ── Utility ───────────────────────────────────────────────────────
const showLoading  = () => loadingOverlay.style.display = 'flex';
const hideLoading  = () => loadingOverlay.style.display = 'none';

function showError(msg, banner, msgEl) {
  msgEl.textContent = msg;
  banner.style.display = 'block';
  setTimeout(() => banner.style.display = 'none', 5000);
}

function hideError(banner) { banner.style.display = 'none'; }

// ── API health check ──────────────────────────────────────────────
async function checkHealth() {
  try {
    const res = await fetch(`${API}/`);
    if (res.ok) {
      statusDot.className  = 'status-dot online';
      statusText.textContent = 'API Online';
    } else { throw new Error(); }
  } catch {
    statusDot.className  = 'status-dot offline';
    statusText.textContent = 'API Offline';
  }
}

// ── Nav routing ───────────────────────────────────────────────────
document.querySelectorAll('.nav-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.nav-btn').forEach(b => b.classList.remove('active'));
    document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
    btn.classList.add('active');
    document.getElementById(`page-${btn.dataset.page}`).classList.add('active');
  });
});

// ── Build song card ───────────────────────────────────────────────
function buildCard(track, rank) {
  const sim = track.similarity;
  const pct = Math.round(sim * 100);

  const card = document.createElement('div');
  card.className = 'song-card';
  card.style.animationDelay = `${rank * 0.04}s`;

  card.innerHTML = `
    <div class="card-rank"># ${rank}</div>
    <div class="card-title">${esc(track.track_name)}</div>
    <div class="card-artist">${esc(track.artists)}</div>
    <div class="card-meta">
      <span class="badge genre">${esc(track.track_genre)}</span>
      <span class="badge">Popularity ${track.popularity}</span>
      <span class="badge">${pct}% match</span>
    </div>
    <div class="similarity-bar">
      <div class="similarity-fill" style="width:0%" data-pct="${pct}"></div>
    </div>
  `;

  // Animate bar after paint
  requestAnimationFrame(() => {
    requestAnimationFrame(() => {
      card.querySelector('.similarity-fill').style.width = pct + '%';
    });
  });

  return card;
}

function esc(str) {
  const d = document.createElement('div');
  d.textContent = str ?? '';
  return d.innerHTML;
}

// ── HOME: search by song ──────────────────────────────────────────
async function searchBySong() {
  const song   = songInput.value.trim();
  const artist = artistInput.value.trim();
  const n      = parseInt(nInput.value) || 10;

  if (!song) {
    showError('Please enter a song name.', errorBanner, errorMsg);
    songInput.focus();
    return;
  }

  hideError(errorBanner);
  showLoading();
  searchBtn.disabled = true;

  try {
    const res  = await fetch(`${API}/recommend/by-song`, {
      method:  'POST',
      headers: { 'Content-Type': 'application/json' },
      body:    JSON.stringify({ song_name: song, artist_name: artist || null, n })
    });

    const data = await res.json();

    if (data.error) {
      showError(data.error, errorBanner, errorMsg);
      resultsSection.style.display = 'none';
      return;
    }

    // Populate
    const b = data.based_on;
    resultsSub.textContent = `Based on "${b.track_name}" by ${b.artists} · ${b.genre}`;
    cardsGrid.innerHTML = '';
    data.recommendations.forEach((t, i) => cardsGrid.appendChild(buildCard(t, i + 1)));
    resultsSection.style.display = 'block';
    resultsSection.scrollIntoView({ behavior: 'smooth', block: 'start' });

  } catch (err) {
    showError('Could not reach the API. Make sure to run: python -m uvicorn api:app --reload', errorBanner, errorMsg);
  } finally {
    hideLoading();
    searchBtn.disabled = false;
  }
}

searchBtn.addEventListener('click', searchBySong);
songInput.addEventListener('keydown', e => { if (e.key === 'Enter') searchBySong(); });
clearBtn.addEventListener('click', () => { resultsSection.style.display = 'none'; cardsGrid.innerHTML = ''; });

// ── EXPLORE: load genres ──────────────────────────────────────────
async function loadGenres() {
  try {
    const res    = await fetch(`${API}/genres`);
    const data   = await res.json();
    genreGrid.innerHTML = '';

    // "Any" chip first
    const anyChip = document.createElement('button');
    anyChip.className = 'genre-chip active';
    anyChip.textContent = 'Any Genre';
    anyChip.addEventListener('click', () => {
      selectedGenre = null;
      document.querySelectorAll('.genre-chip').forEach(c => c.classList.remove('active'));
      anyChip.classList.add('active');
    });
    genreGrid.appendChild(anyChip);

    data.genres.forEach(g => {
      const chip = document.createElement('button');
      chip.className   = 'genre-chip';
      chip.textContent = g;
      chip.addEventListener('click', () => {
        document.querySelectorAll('.genre-chip').forEach(c => c.classList.remove('active'));
        chip.classList.add('active');
        selectedGenre = g;
      });
      genreGrid.appendChild(chip);
    });

  } catch {
    genreGrid.innerHTML = '<span class="genre-loading">Cannot load genres — is the API running?</span>';
  }
}

// ── EXPLORE: slider live values ───────────────────────────────────
function wireSlider(slider, display) {
  const update = () => { display.textContent = parseFloat(slider.value).toFixed(2); };
  slider.addEventListener('input', update);
  update();
}
wireSlider(sliderDance,  valDance);
wireSlider(sliderEnergy, valEnergy);
wireSlider(sliderTempo,  valTempo);
wireSlider(sliderInstr,  valInstr);

// ── EXPLORE: search by vibe ───────────────────────────────────────
async function searchByVibe() {
  const n = parseInt(vibeN.value) || 10;

  hideError(vibeErrorBanner);
  showLoading();
  vibeBtn.disabled = true;

  try {
    const res  = await fetch(`${API}/recommend/by-vibe`, {
      method:  'POST',
      headers: { 'Content-Type': 'application/json' },
      body:    JSON.stringify({
        genre:            selectedGenre,
        danceability:     parseFloat(sliderDance.value),
        energy:           parseFloat(sliderEnergy.value),
        tempo:            parseFloat(sliderTempo.value),
        instrumentalness: parseFloat(sliderInstr.value),
        n
      })
    });

    const data = await res.json();

    if (data.error) {
      showError(data.error, vibeErrorBanner, vibeErrorMsg);
      vibeResultsSection.style.display = 'none';
      return;
    }

    const genreLabel = selectedGenre ? `"${selectedGenre}"` : 'all genres';
    vibeResultsSub.textContent =
      `${data.recommendations.length} songs from ${genreLabel} matching your vibe`;

    vibeCardsGrid.innerHTML = '';
    data.recommendations.forEach((t, i) => vibeCardsGrid.appendChild(buildCard(t, i + 1)));
    vibeResultsSection.style.display = 'block';
    vibeResultsSection.scrollIntoView({ behavior: 'smooth', block: 'start' });

  } catch {
    showError('Could not reach the API. Make sure to run: python -m uvicorn api:app --reload', vibeErrorBanner, vibeErrorMsg);
  } finally {
    hideLoading();
    vibeBtn.disabled = false;
  }
}

vibeBtn.addEventListener('click', searchByVibe);
vibeClearBtn.addEventListener('click', () => {
  vibeResultsSection.style.display = 'none';
  vibeCardsGrid.innerHTML = '';
});

// ── Boot ──────────────────────────────────────────────────────────
checkHealth();
setInterval(checkHealth, 10000);   // re-check every 10s
loadGenres();
