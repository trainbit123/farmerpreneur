const DEMO_PRESETS = {
  individual_farmer: { phone: '9876543210', name: 'Ramesh Reddy', label: 'Farmer Portal' },
  consumer: { phone: '9876543215', name: 'Ananya Sharma', label: 'Consumer Portal' },
  agricultural_expert: { phone: '9876543216', name: 'Dr. Venkat Rao', label: 'Government Doctor Portal' },
  platform_admin: { phone: '9000000001', name: 'Platform Administrator', label: 'Administrator Portal' },
};

const PORTAL_MENUS = {
  farmer: [
    { view: 'f-home', icon: '🏠', label: 'Home' },
    { view: 'f-ai-doctor', icon: '🤖', label: 'AI Crop Doctor' },
    { view: 'f-govt-doctor', icon: '🩺', label: 'Govt Doctor' },
    { view: 'f-blogs', icon: '📰', label: 'Doctor Blogs' },
    { view: 'f-community', icon: '💬', label: 'Private Communities' },
    { view: 'f-weather', icon: '🌦️', label: 'Weather' },
    { view: 'f-static', icon: '🌱', label: 'Seeds & Static Info' },
    { view: 'f-sell', icon: '🌾', label: 'Sell Produce' },
    { view: 'f-buy', icon: '🛒', label: 'Buy from Farmers' },
    { view: 'f-schemes', icon: '🏛️', label: 'Govt Schemes' },
  ],
  consumer: [
    { view: 'c-market', icon: '🛒', label: 'Buy Farmer Produce' },
    { view: 'c-orders', icon: '📦', label: 'My Orders' },
  ],
  doctor: [
    { view: 'd-queue', icon: '🩺', label: 'Farmer Disease Cases' },
    { view: 'd-blogs', icon: '📰', label: 'Doctor Blog & Requests' },
  ],
  admin: [
    { view: 'a-monitor', icon: '🛡️', label: 'Ecosystem Oversight' },
  ],
};

// BCP-47 Speech Recognition locale mapping for all 22 Scheduled Indian Languages + English
const SPEECH_LOCALE_MAP = {
  en: 'en-IN', hi: 'hi-IN', te: 'te-IN', ta: 'ta-IN', kn: 'kn-IN', ml: 'ml-IN',
  mr: 'mr-IN', bn: 'bn-IN', gu: 'gu-IN', pa: 'pa-IN', or: 'or-IN', as: 'as-IN',
  ur: 'ur-IN', sa: 'sa-IN', ks: 'ks-IN', kok: 'kok-IN', mni: 'mni-IN', ne: 'ne-NP',
  brx: 'hi-IN', doi: 'hi-IN', sat: 'hi-IN', mai: 'hi-IN',
};

const app = {
  lang: localStorage.getItem('fp_lang') || 'en',
  theme: localStorage.getItem('fp_theme') || 'light',
  token: localStorage.getItem('fp_token') || null,
  selectedRole: 'individual_farmer',
  authMode: 'login',
  user: null,
  statesMap: {},
  activeCommunity: null,
  aiPhotoB64: null,
  aiPhotoName: null,
  gdPhotoB64: null,
  gdPhotoName: null,
  staticDepartments: [],
  phraseDict: {},
  translationCache: JSON.parse(localStorage.getItem('fp_dom_tr_cache') || '{}'),
  isTranslatingDom: false,
  pendingJoinCode: new URLSearchParams(window.location.search).get('join'),
};

const ORIG_TEXT_MAP = new WeakMap();
const ORIG_PLACEHOLDER_MAP = new WeakMap();

function esc(val) {
  const d = document.createElement('div');
  d.textContent = String(val ?? '');
  return d.innerHTML;
}

async function apiFetch(url, opts = {}) {
  const headers = { ...(opts.headers || {}) };
  if (app.token) headers.Authorization = `Bearer ${app.token}`;
  if (opts.body && !(opts.body instanceof FormData)) headers['Content-Type'] = 'application/json';
  const res = await fetch(url, { ...opts, headers });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || `Request error (${res.status})`);
  return data;
}

// === THEME MODE (LIGHT / DARK) + WEBSITE LANGUAGE MODE (ALL 22 LANGUAGES) ===
function applyThemeMode(mode) {
  app.theme = mode;
  localStorage.setItem('fp_theme', mode);
  document.documentElement.setAttribute('data-theme', mode);
  const label = mode === 'dark' ? '☀️ Light Mode' : '🌙 Dark Mode';
  const gBtn = document.getElementById('gate-theme-btn');
  const tBtn = document.getElementById('global-theme-btn');
  if (gBtn) gBtn.textContent = label;
  if (tBtn) tBtn.textContent = mode === 'dark' ? '☀️' : '🌙';
}

function toggleThemeMode() {
  applyThemeMode(app.theme === 'dark' ? 'light' : 'dark');
}

document.getElementById('gate-theme-btn')?.addEventListener('click', toggleThemeMode);
document.getElementById('global-theme-btn')?.addEventListener('click', toggleThemeMode);

// === FULL-PORTAL 22-LANGUAGE TRANSLATION ENGINE (ZERO LEFTOVER ENGLISH) ===
async function loadLanguageBundle(langCode) {
  app.lang = langCode;
  localStorage.setItem('fp_lang', langCode);
  try {
    const bundle = await apiFetch(`/api/v1/sync/i18n/bundle?lang=${encodeURIComponent(langCode)}`);
    localStorage.setItem(`fp_i18n_${langCode}`, JSON.stringify(bundle));
    applyBundleToDom(bundle);
  } catch {
    const cached = localStorage.getItem(`fp_i18n_${langCode}`);
    if (cached) applyBundleToDom(JSON.parse(cached));
  }
  await translateEntireDOM(langCode);
}

function applyBundleToDom(bundle) {
  app.phraseDict = bundle.phrases || {};
  const langs = bundle.all_22_languages || [];
  const opts = langs
    .map((l) => `<option value="${esc(l.code)}" ${l.code === app.lang ? 'selected' : ''}>${esc(l.native_name)} (${esc(l.name)})</option>`)
    .join('');
  if (langs.length) {
    document.getElementById('gate-lang-select').innerHTML = opts;
    document.getElementById('global-lang-select').innerHTML = opts;
  }
}

function isTranslatableText(str) {
  const s = (str || '').trim();
  if (!s || s.length < 2) return false;
  if (/^[\d\s.,₹%+\-→✕🔗🎤🤖🩺🌾🛒🛡️🏠💬🌦️🌱📰🏛️📦⚡🚪📍✅🔒]+$/.test(s)) return false;
  return /[A-Za-z]/.test(s);
}

async function translateEntireDOM(langCode) {
  if (app.isTranslatingDom) return;
  app.isTranslatingDom = true;
  try {
    const textNodes = [];
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, {
      acceptNode(node) {
        const p = node.parentElement;
        if (!p) return NodeFilter.FILTER_REJECT;
        const tag = p.tagName;
        if (['SCRIPT', 'STYLE', 'OPTION', 'SELECT'].includes(tag)) return NodeFilter.FILTER_REJECT;
        if (p.closest('#gate-lang-select, #global-lang-select')) return NodeFilter.FILTER_REJECT;
        return NodeFilter.FILTER_ACCEPT;
      },
    });
    let n;
    while ((n = walker.nextNode())) {
      if (!ORIG_TEXT_MAP.has(n)) {
        ORIG_TEXT_MAP.set(n, n.nodeValue);
      }
      textNodes.push(n);
    }

    const inputs = Array.from(document.querySelectorAll('input[placeholder], textarea[placeholder]'));
    inputs.forEach((inp) => {
      if (!ORIG_PLACEHOLDER_MAP.has(inp)) {
        ORIG_PLACEHOLDER_MAP.set(inp, inp.getAttribute('placeholder') || '');
      }
    });

    if (langCode === 'en') {
      textNodes.forEach((node) => { node.nodeValue = ORIG_TEXT_MAP.get(node); });
      inputs.forEach((inp) => { inp.setAttribute('placeholder', ORIG_PLACEHOLDER_MAP.get(inp)); });
      return;
    }

    const langCache = app.translationCache[langCode] || {};
    const missing = new Set();

    const lookupOrQueue = (orig) => {
      const clean = orig.trim();
      if (!isTranslatableText(clean)) return null;
      const stripped = clean.replace(/^[^\w\u0900-\u0D7F]+/, '').trim();
      if (app.phraseDict[clean]) return app.phraseDict[clean];
      if (stripped && app.phraseDict[stripped]) {
        const prefix = clean.slice(0, clean.length - stripped.length);
        return `${prefix}${app.phraseDict[stripped]}`;
      }
      if (langCache[clean]) return langCache[clean];
      missing.add(clean);
      return null;
    };

    textNodes.forEach((node) => lookupOrQueue(ORIG_TEXT_MAP.get(node)));
    inputs.forEach((inp) => lookupOrQueue(ORIG_PLACEHOLDER_MAP.get(inp)));

    if (missing.size > 0) {
      const missingArr = Array.from(missing);
      for (let i = 0; i < missingArr.length; i += 45) {
        const chunk = missingArr.slice(i, i + 45);
        try {
          const res = await apiFetch('/api/v1/sync/i18n/translate-batch', {
            method: 'POST',
            body: JSON.stringify({ texts: chunk, target_language: langCode }),
          });
          Object.assign(langCache, res.translations || {});
        } catch {
          break;
        }
      }
      app.translationCache[langCode] = langCache;
      localStorage.setItem('fp_dom_tr_cache', JSON.stringify(app.translationCache));
    }

    textNodes.forEach((node) => {
      const orig = ORIG_TEXT_MAP.get(node);
      const clean = orig.trim();
      const stripped = clean.replace(/^[^\w\u0900-\u0D7F]+/, '').trim();
      const prefix = stripped ? clean.slice(0, clean.length - stripped.length) : '';
      const tr = app.phraseDict[clean] || (stripped && app.phraseDict[stripped] ? `${prefix}${app.phraseDict[stripped]}` : null) || langCache[clean];
      if (tr) {
        const lead = orig.match(/^\s*/)?.[0] || '';
        const trail = orig.match(/\s*$/)?.[0] || '';
        node.nodeValue = `${lead}${tr}${trail}`;
      }
    });

    inputs.forEach((inp) => {
      const orig = ORIG_PLACEHOLDER_MAP.get(inp).trim();
      const stripped = orig.replace(/^[^\w\u0900-\u0D7F]+/, '').trim();
      const prefix = stripped ? orig.slice(0, orig.length - stripped.length) : '';
      const tr = app.phraseDict[orig] || (stripped && app.phraseDict[stripped] ? `${prefix}${app.phraseDict[stripped]}` : null) || langCache[orig];
      if (tr) inp.setAttribute('placeholder', tr);
    });
  } finally {
    app.isTranslatingDom = false;
  }
}

async function initStatesAndDistricts() {
  const res = await apiFetch('/api/v1/intelligence/state-districts');
  app.statesMap = res.states_map || {};
  const states = res.all_states || Object.keys(app.statesMap);
  const stateSel = document.getElementById('g-state');
  stateSel.innerHTML = states.map((s) => `<option value="${esc(s)}">${esc(s)}</option>`).join('');
  populateGateDistricts(stateSel.value);
  stateSel.addEventListener('change', () => populateGateDistricts(stateSel.value));
}

function populateGateDistricts(stateName) {
  const dists = app.statesMap[stateName] || ['Guntur'];
  document.getElementById('g-district').innerHTML = dists.map((d) => `<option value="${esc(d)}">${esc(d)}</option>`).join('');
}

document.getElementById('gate-lang-select').addEventListener('change', (e) => loadLanguageBundle(e.target.value));
document.getElementById('global-lang-select').addEventListener('change', (e) => loadLanguageBundle(e.target.value));

// === UNIVERSAL 22-LANGUAGE MICROPHONE ENGINE ===
function showVoiceBanner(msg) {
  const b = document.getElementById('voice-live-banner');
  b.textContent = msg;
  b.classList.remove('hidden');
  setTimeout(() => b.classList.add('hidden'), 5000);
}

// === YOUTUBE-STYLE VOICE SEARCH ENGINE (ALL 22 LANGUAGES) ===
let activeRecognition = null;

function openYouTubeVoiceSearch(inputEl, submitFormId, callbackName) {
  const modal = document.getElementById('yt-voice-modal');
  const statusEl = document.getElementById('yt-voice-title');
  const transcriptEl = document.getElementById('yt-voice-transcript');
  const fallbackBox = document.getElementById('yt-fallback-box');
  const fallbackInput = document.getElementById('yt-fallback-input');
  const closeBtn = document.getElementById('yt-voice-close');

  const closeModal = () => {
    if (activeRecognition) {
      try { activeRecognition.stop(); } catch {}
      activeRecognition = null;
    }
    modal.classList.add('hidden');
    fallbackBox.classList.add('hidden');
  };
  closeBtn.onclick = closeModal;

  modal.classList.remove('hidden');
  fallbackBox.classList.add('hidden');
  const speechLang = SPEECH_LOCALE_MAP[app.lang] || 'en-IN';
  statusEl.textContent = app.phraseDict['Listening... Speak now'] || `Listening (${speechLang})... Speak now`;
  transcriptEl.textContent = '...';

  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRec) {
    statusEl.textContent = `Speak or type in ${speechLang}`;
    fallbackBox.classList.remove('hidden');
    fallbackInput.value = inputEl.value || '';
    fallbackInput.focus();
    document.getElementById('yt-fallback-go').onclick = () => {
      const txt = fallbackInput.value.trim();
      closeModal();
      if (txt) handleSpokenText(inputEl, txt, submitFormId, callbackName);
    };
    return;
  }

  const rec = new SpeechRec();
  activeRecognition = rec;
  rec.lang = speechLang;
  rec.interimResults = true;
  rec.maxAlternatives = 1;

  let finalTranscript = '';
  rec.onresult = (ev) => {
    let interim = '';
    for (let i = ev.resultIndex; i < ev.results.length; i++) {
      const t = ev.results[i][0].transcript;
      if (ev.results[i].isFinal) finalTranscript += t;
      else interim += t;
    }
    transcriptEl.textContent = finalTranscript || interim || '...';
    if (finalTranscript.trim()) {
      const cleanText = finalTranscript.trim();
      setTimeout(() => {
        closeModal();
        handleSpokenText(inputEl, cleanText, submitFormId, callbackName);
      }, 300);
    }
  };

  rec.onerror = () => {
    statusEl.textContent = `Mic blocked or unavailable (${speechLang}). Type below:`;
    fallbackBox.classList.remove('hidden');
    fallbackInput.value = inputEl.value || '';
    document.getElementById('yt-fallback-go').onclick = () => {
      const txt = fallbackInput.value.trim();
      closeModal();
      if (txt) handleSpokenText(inputEl, txt, submitFormId, callbackName);
    };
  };

  rec.onend = () => {
    if (finalTranscript.trim()) {
      closeModal();
    }
  };

  rec.start();
}

function initAllMicButtons() {
  document.querySelectorAll('.btn-mic, .yt-mic-inside').forEach((btn) => {
    btn.addEventListener('click', () => {
      const inputEl = document.getElementById(btn.dataset.micTarget);
      if (inputEl) {
        openYouTubeVoiceSearch(inputEl, btn.dataset.micSubmit, btn.dataset.micCb);
      }
    });
  });
}

async function handleSpokenText(inputEl, text, submitFormId, callbackName) {
  inputEl.value = text;
  showVoiceBanner(`✅ Heard (${app.lang}): "${text}" — Analyzing across 22-language model...`);
  try {
    await apiFetch('/api/v1/intelligence/voice-analyze', {
      method: 'POST',
      body: JSON.stringify({ spoken_text: text, language: app.lang, context: 'search' }),
    });
  } catch {}
  if (submitFormId) {
    document.getElementById(submitFormId)?.dispatchEvent(new Event('submit', { cancelable: true }));
  } else if (callbackName && typeof window[callbackName] === 'function') {
    window[callbackName]();
  }
}

// === AUTH GATE ===
document.querySelectorAll('.role-card').forEach((card) => {
  card.addEventListener('click', () => {
    document.querySelectorAll('.role-card').forEach((c) => c.classList.remove('active'));
    card.classList.add('active');
    app.selectedRole = card.dataset.role;
    const preset = DEMO_PRESETS[app.selectedRole];
    if (preset) document.getElementById('g-phone').value = preset.phone;
    document.getElementById('farmer-aadhaar-row').classList.toggle('hidden', app.selectedRole !== 'individual_farmer');
  });
});

document.getElementById('gate-mode-login').addEventListener('click', () => {
  app.authMode = 'login';
  document.getElementById('register-only-fields').classList.add('hidden');
  document.getElementById('gate-submit-btn').textContent = 'Login to Portal →';
});

document.getElementById('gate-mode-register').addEventListener('click', () => {
  app.authMode = 'register';
  document.getElementById('register-only-fields').classList.remove('hidden');
  document.getElementById('gate-submit-btn').textContent = 'Register & Enter Portal →';
});

document.getElementById('gate-quick-enter').addEventListener('click', async () => {
  const preset = DEMO_PRESETS[app.selectedRole];
  await performAuth('/api/v1/auth/login', { phone: preset.phone, password: 'Farpreneur@123', preferred_language: app.lang });
});

document.getElementById('gate-auth-form').addEventListener('submit', async (e) => {
  e.preventDefault();
  const phone = document.getElementById('g-phone').value.trim();
  const password = document.getElementById('g-password').value;

  if (app.authMode === 'login') {
    await performAuth('/api/v1/auth/login', { phone, password, preferred_language: app.lang });
  } else {
    await performAuth('/api/v1/auth/register', {
      full_name: document.getElementById('g-name').value.trim() || 'FARPRENEUR User',
      email: document.getElementById('g-email').value.trim() || null,
      aadhaar_number: app.selectedRole === 'individual_farmer' ? document.getElementById('g-aadhaar').value.trim() || null : null,
      phone,
      password,
      role: app.selectedRole,
      preferred_language: app.lang,
      state: document.getElementById('g-state').value,
      district: document.getElementById('g-district').value,
    });
  }
});

async function performAuth(endpoint, payload) {
  const errEl = document.getElementById('gate-error-msg');
  errEl.classList.add('hidden');
  try {
    const data = await apiFetch(endpoint, { method: 'POST', body: JSON.stringify(payload) });
    app.token = data.access_token;
    localStorage.setItem('fp_token', app.token);
    await enterPortalShell();
  } catch (err) {
    errEl.textContent = err.message;
    errEl.classList.remove('hidden');
  }
}

document.getElementById('logout-btn').addEventListener('click', () => {
  app.token = null;
  app.user = null;
  app.activeCommunity = null;
  localStorage.removeItem('fp_token');
  document.getElementById('app-shell').classList.add('hidden');
  document.getElementById('mobile-bottom-nav').classList.add('hidden');
  document.getElementById('auth-gate').classList.remove('hidden');
});

async function enterPortalShell() {
  const me = await apiFetch('/api/v1/auth/me');
  app.user = me;
  const role = me.user.role;
  await loadLanguageBundle(me.user.preferred_language || app.lang);

  document.getElementById('auth-gate').classList.add('hidden');
  document.getElementById('app-shell').classList.remove('hidden');
  document.getElementById('mobile-bottom-nav').classList.remove('hidden');
  document.getElementById('user-pill').textContent = `👤 ${me.user.full_name.split(' ')[0]}`;

  let menuKey = 'farmer';
  if (['consumer', 'retailer', 'wholesaler', 'sugar_mill_buyer', 'agricultural_processor'].includes(role)) menuKey = 'consumer';
  else if (['agricultural_expert', 'gov_info_admin'].includes(role)) menuKey = 'doctor';
  else if (role === 'platform_admin') menuKey = 'admin';

  document.getElementById('ui-role-badge').textContent =
    menuKey === 'farmer' ? 'Farmer Portal' :
    menuKey === 'consumer' ? 'Consumer Portal' :
    menuKey === 'doctor' ? 'Government Doctor Portal' : 'Platform Admin Portal';

  const items = PORTAL_MENUS[menuKey];
  document.getElementById('sidebar-nav-list').innerHTML = items
    .map((m, idx) => `<button type="button" class="nav-item ${idx === 0 ? 'active' : ''}" data-view="${m.view}">${m.icon} ${esc(m.label)}</button>`)
    .join('');

  document.getElementById('mobile-bottom-nav').innerHTML = items
    .slice(0, 5)
    .map((m, idx) => `<button type="button" class="mb-item ${idx === 0 ? 'active' : ''}" data-view="${m.view}">${m.icon}<span>${esc(m.label.split(' ')[0])}</span></button>`)
    .join('');

  document.querySelectorAll('[data-view]').forEach((btn) => btn.addEventListener('click', () => switchView(btn.dataset.view)));

  if (menuKey === 'farmer') {
    document.getElementById('farmer-welcome-title').textContent = `Welcome, ${me.user.full_name}!`;
    await configureFarmerStateWeather();
    if (app.pendingJoinCode) {
      await joinCommunityByCode(app.pendingJoinCode);
      app.pendingJoinCode = null;
      switchView('f-community');
      return;
    }
  }
  switchView(items[0].view);
}

async function switchView(viewId) {
  document.querySelectorAll('.portal-view').forEach((v) => v.classList.remove('active'));
  const target = document.getElementById(`view-${viewId}`);
  if (target) target.classList.add('active');
  document.querySelectorAll('[data-view]').forEach((b) => b.classList.toggle('active', b.dataset.view === viewId));
  document.getElementById('portal-sidebar').classList.remove('open');

  if (viewId === 'f-govt-doctor') await loadFarmerGovtSolutions();
  if (viewId === 'f-blogs') { await window.loadFarmerBlogs(); await loadMyInfoRequests(); }
  if (viewId === 'f-community') await loadPrivateCommunities();
  if (viewId === 'f-weather') await loadWeather();
  if (viewId === 'f-static') await loadStaticDepartments();
  if (viewId === 'f-sell') await loadStandingCrops();
  if (viewId === 'f-buy') await window.loadFarmerBuyMarket();
  if (viewId === 'f-schemes') await loadSchemes();
  if (viewId === 'c-market') await window.loadConsumerFeed();
  if (viewId === 'c-orders') await loadMyOrders();
  if (viewId === 'd-queue') await loadGovtDoctorQueue();
  if (viewId === 'd-blogs') await loadDoctorInfoRequestsQueue();
  if (viewId === 'a-monitor') await loadPlatformAdminMonitor();
  await translateEntireDOM(app.lang);
}

document.getElementById('mobile-menu-btn').addEventListener('click', () => document.getElementById('portal-sidebar').classList.toggle('open'));

// === GLOBAL SEARCH ===
document.getElementById('global-search-form').addEventListener('submit', async (e) => {
  e.preventDefault();
  const q = document.getElementById('global-search-input').value.trim();
  if (!q) return;
  const panel = document.getElementById('search-results-panel');
  const body = document.getElementById('search-results-body');
  panel.classList.remove('hidden');

  const data = await apiFetch(`/api/v1/intelligence/search?q=${encodeURIComponent(q)}&lang=${encodeURIComponent(app.lang)}`);
  document.getElementById('search-panel-title').textContent = `Results for "${q}" (${data.total_hits})`;
  const cards = [];
  Object.entries(data.results || {}).forEach(([group, items]) => {
    items.forEach((item) => {
      cards.push(`
        <article class="card">
          ${item.image_url ? `<img src="${esc(item.image_url)}" alt="${esc(item.title)}" class="card-img-top">` : ''}
          <span class="badge-green">${esc(group.replaceAll('_', ' '))}</span>
          <h4>${esc(item.title)}${item.local_name ? ` (${esc(item.local_name)})` : ''}</h4>
          <p class="muted">${esc(item.summary || item.benefits_summary || item.location || '')}</p>
        </article>
      `);
    });
  });
  body.innerHTML = cards.length ? cards.join('') : '<p class="muted">No matching items found.</p>';
  await translateEntireDOM(app.lang);
});
document.getElementById('close-search-btn').addEventListener('click', () => document.getElementById('search-results-panel').classList.add('hidden'));

// === PHOTO UPLOAD HELPERS ===
function wirePhotoInput(inputId, previewId, targetB64, targetName) {
  document.getElementById(inputId).addEventListener('change', (e) => {
    const file = e.target.files[0];
    if (!file) return;
    app[targetName] = file.name;
    const reader = new FileReader();
    reader.onload = () => {
      app[targetB64] = reader.result;
      const p = document.getElementById(previewId);
      p.src = reader.result;
      p.classList.remove('hidden');
    };
    reader.readAsDataURL(file);
  });
}
wirePhotoInput('ai-photo', 'ai-photo-prev', 'aiPhotoB64', 'aiPhotoName');
wirePhotoInput('gd-photo', 'gd-photo-prev', 'gdPhotoB64', 'gdPhotoName');

// === AI CROP DOCTOR & GOVT DOCTOR ===
document.getElementById('ai-doc-form').addEventListener('submit', async (e) => {
  e.preventDefault();
  const box = document.getElementById('ai-doc-reply');
  const symptomsVal = document.getElementById('ai-symptoms').value.trim();
  if (!symptomsVal && !app.aiPhotoB64) {
    box.innerHTML = `<div style="border:2px solid #dc2626;background:#fef2f2;color:#991b1b;padding:12px;border-radius:10px;">Please upload a crop/plant/leaf photo or describe your plant problem first.</div>`;
    return;
  }
  box.textContent = 'Inspecting uploaded image pixels & querying live agricultural sources...';
  try {
    const res = await apiFetch('/api/v1/intelligence/crop-doctor/consult', {
      method: 'POST',
      body: JSON.stringify({
        crop_slug: document.getElementById('ai-crop').value,
        symptoms: symptomsVal,
        language: app.lang,
        consultation_channel: 'ai_doctor',
        photo_base64: app.aiPhotoB64,
        photo_filename: app.aiPhotoName,
      }),
    });

    if (res.rejected) {
      const localMsg = res.localized_error_message && res.localized_error_message !== res.error_message
        ? `<p style="margin-top:6px;"><strong>Translated:</strong> ${esc(res.localized_error_message)}</p>`
        : '';
      box.innerHTML = `
        <div style="border:2px solid #dc2626;background:#fef2f2;color:#991b1b;padding:14px;border-radius:12px;">
          <h4 style="margin:0 0 6px 0;color:#b91c1c;">⚠️ Irrelevant / Wrong Content Rejected</h4>
          <p style="margin:0;font-weight:700;">${esc(res.error_message)}</p>
          ${localMsg}
          <p style="margin:8px 0 0 0;font-size:0.9rem;color:#7f1d1d;">
            <strong>Detected Input:</strong> ${esc(res.detected_object || 'Non-agricultural content')}
            (${esc(res.vision_provider || 'Relevance Guard')})
          </p>
        </div>
      `;
      return;
    }

    const d = res.ai_diagnosis || {};
    const v = d.vision_analysis || {};
    const m = v.metrics || {};
    const metricsHtml = v.metrics
      ? `<p style="margin:6px 0;font-size:0.9rem;color:#14532d;background:#ecfdf5;padding:8px;border-radius:8px;">
          <strong>Visual Pixel Scan:</strong> Healthy Green ${esc(String(m.healthy_green_pct ?? 0))}% | Yellow/Chlorosis ${esc(String(m.yellow_chlorosis_pct ?? 0))}% | Brown/Necrotic Damage ${esc(String(m.brown_necrosis_pct ?? 0))}%
        </p>`
      : '';
    const pests = (d.registered_pesticide_references || []).map((p) => `${p.product_name} (PHI ${p.pre_harvest_interval_days}d)`).join(', ');
    const refs = (d.live_references || [])
      .map((r) => `<li>${r.url ? `<a href="${esc(r.url)}" target="_blank" rel="noopener">${esc(r.title)}</a>` : esc(r.title)} (${esc(r.source || 'OpenAlex')}${r.year ? `, ${esc(String(r.year))}` : ''})</li>`)
      .join('');
    const refsHtml = refs ? `<div style="margin-top:8px;"><strong>Live Agricultural Literature References:</strong><ul style="margin:4px 0 0 18px;">${refs}</ul></div>` : '';
    const narrativeHtml = d.ai_narrative ? `<p style="margin:6px 0;"><strong>AI Scientist Advisory:</strong> ${esc(d.ai_narrative)}</p>` : '';
    const localizedHtml = d.localized_summary ? `<p style="margin:6px 0;background:#f0fdf4;padding:8px;border-radius:8px;"><strong>Regional Summary:</strong> ${esc(d.localized_summary)}</p>` : '';

    box.innerHTML = `
      <p style="margin:0 0 6px 0;"><span class="badge-green">${esc(d.ai_provider || 'Dynamic Vision + ICAR')}</span></p>
      <p style="margin:4px 0;"><strong>Detected Subject:</strong> ${esc(v.detected_object || res.crop_slug)}</p>
      ${metricsHtml}
      <p style="margin:4px 0;"><strong>Probable Issue:</strong> ${esc(d.possible_issue)}</p>
      <p style="margin:4px 0;"><strong>Observed Symptoms:</strong> ${esc((d.visual_symptoms || []).join('; '))}</p>
      <p style="margin:4px 0;"><strong>Immediate Safe Actions:</strong> ${esc((d.immediate_safe_actions || []).join('; '))}</p>
      <p style="margin:4px 0;"><strong>Verified Pesticides:</strong> ${esc(pests || 'No chemical spray needed / Follow IPM first')}</p>
      ${narrativeHtml}
      ${localizedHtml}
      ${refsHtml}
    `;
  } catch (err) {
    box.innerHTML = `<div style="border:2px solid #dc2626;background:#fef2f2;color:#991b1b;padding:12px;border-radius:10px;">Error: ${esc(err.message || 'Unable to analyze input')}</div>`;
  }
});

document.getElementById('govt-doc-raise-form').addEventListener('submit', async (e) => {
  e.preventDefault();
  const fp = app.user?.farmer_profile;
  const res = await apiFetch('/api/v1/intelligence/crop-doctor/consult', {
    method: 'POST',
    body: JSON.stringify({
      crop_slug: document.getElementById('gd-crop').value,
      symptoms: document.getElementById('gd-symptoms').value,
      language: app.lang,
      state: fp?.state || 'Andhra Pradesh',
      district: fp?.district || 'Guntur',
      consultation_channel: 'govt_doctor',
      photo_base64: app.gdPhotoB64,
      photo_filename: app.gdPhotoName,
    }),
  });
  if (res.rejected) {
    alert(res.error_message || 'Only agriculture-related crop photos/questions can be raised.');
    return;
  }
  loadFarmerGovtSolutions();
});

async function loadFarmerGovtSolutions() {
  const rows = await apiFetch('/api/v1/intelligence/crop-doctor/consultations');
  const govtRows = rows.filter((r) => r.routed_to_state_govt || r.routed_to_central_govt);
  document.getElementById('farmer-govt-solutions').innerHTML = govtRows
    .map((c) => `
      <div class="card" style="margin-bottom:10px">
        ${c.photo_url ? `<img src="${esc(c.photo_url)}" alt="Crop photo" class="card-img-top">` : ''}
        <span class="badge-green">${c.status === 'doctor_responded' ? 'Solved by Govt Doctor' : 'Waiting for Govt Doctor'}</span>
        <h4>${esc(c.crop_slug.toUpperCase())} • ${esc(c.symptoms)}</h4>
        ${c.state_doctor_response ? `<p class="info-box"><strong>State Govt Doctor:</strong> ${esc(c.state_doctor_response)}</p>` : ''}
        ${c.central_doctor_response ? `<p class="info-box"><strong>Central Govt Doctor:</strong> ${esc(c.central_doctor_response)}</p>` : ''}
        ${(c.prescribed_pesticides || []).length ? `<p><strong>Pesticides:</strong> ${esc(c.prescribed_pesticides.join(', '))}</p>` : ''}
        ${(c.recommended_fertilizers || []).length ? `<p><strong>Fertilizers:</strong> ${esc(c.recommended_fertilizers.join(', '))}</p>` : ''}
        ${(c.weather_based_seeds || []).length ? `<p><strong>Weather-Based Seeds:</strong> ${esc(c.weather_based_seeds.join(', '))}</p>` : ''}
      </div>
    `)
    .join('');
}

// === FARMER: DOCTOR BLOGS & INFO REQUESTS ===
window.loadFarmerBlogs = async function loadFarmerBlogs() {
  const q = document.getElementById('blog-search-input').value.trim();
  const rows = await apiFetch(`/api/v1/intelligence/doctor-blogs${q ? `?q=${encodeURIComponent(q)}` : ''}`);
  document.getElementById('farmer-blogs-list').innerHTML = rows.length
    ? rows.map((b) => `
        <article class="card" style="margin-bottom:10px">
          <span class="badge-green">${esc(b.category.replaceAll('_', ' '))} • ${esc(b.crop_slug)}</span>
          <h4>${esc(b.title)}</h4>
          <p class="muted">By ${esc(b.author_name)} • ${esc(b.state_applicability)}</p>
          <p><strong>${esc(b.summary)}</strong></p>
          <p style="white-space:pre-line">${esc(b.content)}</p>
        </article>
      `).join('')
    : '<p class="muted">No matching doctor blogs.</p>';
};
document.getElementById('search-blogs-btn').addEventListener('click', window.loadFarmerBlogs);

document.getElementById('farmer-info-req-form').addEventListener('submit', async (e) => {
  e.preventDefault();
  const fp = app.user?.farmer_profile;
  await apiFetch('/api/v1/intelligence/info-requests', {
    method: 'POST',
    body: JSON.stringify({
      crop_slug: document.getElementById('req-crop').value.trim(),
      question_topic: document.getElementById('req-topic').value.trim(),
      state: fp?.state || 'Andhra Pradesh',
      district: fp?.district || 'Guntur',
    }),
  });
  document.getElementById('req-topic').value = '';
  loadMyInfoRequests();
});

async function loadMyInfoRequests() {
  const rows = await apiFetch('/api/v1/intelligence/info-requests?mine_only=true');
  document.getElementById('farmer-info-reqs-list').innerHTML = rows.length
    ? rows.map((r) => `
        <div class="info-box" style="margin-bottom:8px">
          <strong>${esc(r.crop_slug.toUpperCase())}:</strong> ${esc(r.question_topic)}<br>
          ${r.doctor_reply ? `<strong>Doctor Reply (${esc(r.replied_by_doctor_name)}):</strong> ${esc(r.doctor_reply)}` : '<em>Pending doctor response...</em>'}
        </div>
      `).join('')
    : '<p class="muted">No requests submitted yet.</p>';
}

// === PRIVATE INVITE-ONLY COMMUNITIES ===
document.getElementById('toggle-create-comm-btn').addEventListener('click', () => {
  document.getElementById('create-comm-form').classList.toggle('hidden');
});

document.getElementById('create-comm-form').addEventListener('submit', async (e) => {
  e.preventDefault();
  const fp = app.user?.farmer_profile;
  const created = await apiFetch('/api/v1/community/groups', {
    method: 'POST',
    body: JSON.stringify({
      name: document.getElementById('cc-name').value.trim(),
      entity_type: document.getElementById('cc-focus').value === 'crop_fpo' ? 'registered_fpo' : 'informal_group',
      community_focus: document.getElementById('cc-focus').value,
      is_private: true,
      registration_number: document.getElementById('cc-focus').value === 'crop_fpo' ? 'FPO-REG-NEW' : null,
      state: fp?.state || 'Andhra Pradesh',
      district: fp?.district || 'Guntur',
      primary_crops: document.getElementById('cc-crops').value.split(',').map((s) => s.trim()).filter(Boolean),
    }),
  });
  document.getElementById('create-comm-form').classList.add('hidden');
  await loadPrivateCommunities();
  alert(`Private group created! Only people with this Invite Link/Code can see or join it:\nCode: ${created.invite_code}\nLink: ${window.location.origin}/?join=${created.invite_code}`);
});

async function joinCommunityByCode(code) {
  const clean = code.includes('join=') ? code.split('join=')[1].split('&')[0] : code.trim();
  const res = await apiFetch(`/api/v1/community/join-by-code/${encodeURIComponent(clean)}`, { method: 'POST' });
  alert(`Joined private community "${res.community_name}"!`);
  await loadPrivateCommunities();
}

document.getElementById('join-by-code-btn').addEventListener('click', () => {
  const val = document.getElementById('join-code-input').value.trim();
  if (val) joinCommunityByCode(val);
});

async function loadPrivateCommunities() {
  // Strictly returns ONLY communities created or joined via invite link/code by this user
  const groups = await apiFetch('/api/v1/community/my-communities');
  const box = document.getElementById('comm-list-box');
  box.innerHTML = groups.length
    ? groups.map((g) => `
        <div class="card" style="margin-bottom:8px;cursor:pointer;" data-open-comm="${esc(g.id)}">
          <span class="badge-green">${g.is_private ? '🔒 Private Invite-Only' : 'Directory'} • ${esc((g.community_focus || '').replaceAll('_', ' '))}</span>
          <h4>${esc(g.name)}</h4>
          <p class="muted">${esc(g.district)}, ${esc(g.state)} • ${g.member_count} member(s) • Code: <strong>${esc(g.invite_code || g.id)}</strong></p>
        </div>
      `).join('')
    : '<p class="muted">You have not created or joined any private community yet. Create a group or paste an invite link/code above.</p>';

  box.querySelectorAll('[data-open-comm]').forEach((card) => {
    card.addEventListener('click', () => {
      const grp = groups.find((x) => x.id === card.dataset.openComm);
      if (grp) openCommunityChat(grp);
    });
  });

  if (groups.length && (!app.activeCommunity || !groups.some((x) => x.id === app.activeCommunity.id))) {
    openCommunityChat(groups[0]);
  }
}

async function openCommunityChat(group) {
  app.activeCommunity = group;
  document.getElementById('wa-group-title').textContent = group.name;
  const shareUrl = `${window.location.origin}/?join=${group.invite_code || group.id}`;
  document.getElementById('wa-share-bar').textContent = `Private Invite Code: ${group.invite_code || group.id}`;
  const shareBtn = document.getElementById('copy-share-link-btn');
  shareBtn.classList.remove('hidden');
  shareBtn.onclick = async () => {
    await navigator.clipboard?.writeText(shareUrl).catch(() => {});
    alert(`Share this private invite link only with trusted farmers:\n${shareUrl}`);
  };

  const msgs = await apiFetch(`/api/v1/community/groups/${group.id}/messages?target_language=${encodeURIComponent(app.lang)}`);
  const waBox = document.getElementById('wa-messages');
  const ordered = [...msgs].reverse();
  waBox.innerHTML = ordered.length
    ? ordered.map((m) => `
        <div class="wa-bubble ${m.message_type === 'announcement' ? 'bot' : ''}">
          <span class="wa-sender">${esc(m.sender_name || 'Farmer')}</span>
          <span>${esc(m.translated_content || m.content)}</span>
        </div>
      `).join('')
    : '<p class="muted">Share your past crop experience or ask the Helper Bot!</p>';
  waBox.scrollTop = waBox.scrollHeight;
}

document.getElementById('wa-send-form').addEventListener('submit', async (e) => {
  e.preventDefault();
  if (!app.activeCommunity) return;
  const text = document.getElementById('wa-input').value.trim();
  if (!text) return;
  await apiFetch(`/api/v1/community/groups/${app.activeCommunity.id}/messages`, {
    method: 'POST',
    body: JSON.stringify({ content: text, original_language: app.lang }),
  });
  document.getElementById('wa-input').value = '';
  openCommunityChat(app.activeCommunity);
});

document.getElementById('wa-ask-bot-btn').addEventListener('click', async () => {
  if (!app.activeCommunity) return;
  const q = document.getElementById('wa-input').value.trim() || 'Which fertilizer and pesticide should we use for paddy blast?';
  await apiFetch(`/api/v1/community/groups/${app.activeCommunity.id}/ask-bot?question=${encodeURIComponent(q)}&language=${encodeURIComponent(app.lang)}`, {
    method: 'POST',
  });
  document.getElementById('wa-input').value = '';
  openCommunityChat(app.activeCommunity);
});

// === WEATHER ONLY (STRICTLY STATE-FILTERED DISTRICTS, NO SEEDS MIXED) ===
async function configureFarmerStateWeather() {
  const st = app.user?.farmer_profile?.state || 'Andhra Pradesh';
  document.getElementById('weather-state-label').textContent = st;
  const res = await apiFetch(`/api/v1/intelligence/state-districts?state=${encodeURIComponent(st)}`);
  const dists = res.districts?.length ? res.districts : [app.user?.farmer_profile?.district || 'Guntur'];
  const sel = document.getElementById('weather-district');
  sel.innerHTML = dists.map((d) => `<option value="${esc(d)}">${esc(d)} (${esc(st)})</option>`).join('');
  if (app.user?.farmer_profile?.district && dists.includes(app.user.farmer_profile.district)) {
    sel.value = app.user.farmer_profile.district;
  }
}

async function loadWeather() {
  const dist = document.getElementById('weather-district').value;
  if (!dist) return;
  const w = await apiFetch(`/api/v1/intelligence/weather/forecast?location=${encodeURIComponent(dist)}&language=${encodeURIComponent(app.lang)}`);
  document.getElementById('weather-container').innerHTML = (w.forecast_days || [])
    .map((d) => {
      const adv = (d.farmer_advisories || []).map((a) => `<p class="info-box"><strong>${esc(a.title)}:</strong> ${esc(a.localized_message || a.message)}</p>`).join('');
      return `
        <article class="card">
          <img src="/static/images/weather_advisory.svg" alt="Weather" class="card-img-top">
          <h4>${esc(w.location)} • ${esc(d.date)}</h4>
          <p><strong>Temp:</strong> ${d.temp_min_c}°C–${d.temp_max_c}°C | <strong>Rain:</strong> ${d.rain_probability_pct}% | <strong>Wind:</strong> ${d.wind_speed_kmph} km/h</p>
          ${adv}
        </article>
      `;
    })
    .join('');
  await translateEntireDOM(app.lang);
}
document.getElementById('load-weather-btn').addEventListener('click', loadWeather);

// === SEEDS & STATIC OFFLINE INFO (COMPLETELY SEPARATE) ===
async function loadStaticDepartments() {
  if (!app.staticDepartments.length) {
    const res = await apiFetch('/api/v1/intelligence/static-departments');
    app.staticDepartments = res.departments || [];
  }
  document.getElementById('static-dept-tabs').innerHTML = app.staticDepartments
    .map((d, i) => `<button type="button" class="${i === 0 ? 'btn-primary' : 'btn-outline'} dept-btn" data-dept="${esc(d.id)}">${esc(d.department_name.split('(')[0].trim())}</button>`)
    .join('');
  document.querySelectorAll('.dept-btn').forEach((b) => b.addEventListener('click', () => renderStaticDept(b.dataset.dept)));
  if (app.staticDepartments.length) renderStaticDept(app.staticDepartments[0].id);
}

window.filterStaticDept = function filterStaticDept() {
  const q = document.getElementById('static-search-input').value.trim().toLowerCase();
  const match = app.staticDepartments.find((d) => `${d.department_name} ${d.summary} ${JSON.stringify(d.seed_types || [])}`.toLowerCase().includes(q));
  if (match) renderStaticDept(match.id);
};
document.getElementById('static-search-input').addEventListener('input', window.filterStaticDept);

function renderStaticDept(deptId) {
  const d = app.staticDepartments.find((x) => x.id === deptId);
  if (!d) return;
  document.querySelectorAll('.dept-btn').forEach((b) => { b.className = b.dataset.dept === deptId ? 'btn-primary dept-btn' : 'btn-outline dept-btn'; });
  const seeds = (d.seed_types || [])
    .map((s) => `<div class="info-box" style="margin-top:8px"><strong>🌱 ${esc(s.crop)}</strong><br>Varieties: ${esc(s.certified_varieties.join(', '))}<br>Rate: ${esc(s.seed_rate_per_acre)}<br>Test: ${esc(s.selection_test)}<br>Treatment: ${esc(s.treatment)}</div>`)
    .join('');
  document.getElementById('static-dept-content').innerHTML = `
    <img src="${esc(d.image_url)}" alt="${esc(d.department_name)}" class="card-img-top" style="max-height:210px">
    <h3>${esc(d.department_name)}</h3>
    <p>${esc(d.summary)}</p>
    <ul>${(d.key_rules || []).map((r) => `<li>${esc(r)}</li>`).join('')}</ul>
    ${seeds}
  `;
  translateEntireDOM(app.lang);
}

// === SELL PRODUCE & BUY FROM OTHER FARMERS ===
document.getElementById('calc-fair-price-btn').addEventListener('click', async () => {
  const res = await apiFetch(
    `/api/v1/intelligence/suggest-d2c-price?crop=${encodeURIComponent(document.getElementById('sell-crop').value)}&state=${encodeURIComponent(document.getElementById('sell-state').value)}&district=${encodeURIComponent(document.getElementById('sell-district').value)}&quantity_kg=${document.getElementById('sell-qty').value}&quality_grade=${document.getElementById('sell-grade').value}`
  );
  document.getElementById('fair-price-output').textContent = res.price_available
    ? `Suggested Farmer Price: ₹${res.suggested_farmer_price_per_kg}/kg (Extra over mandi: +₹${res.transparency_breakdown.farmer_total_extra_realization_inr})`
    : res.reason;
});

document.getElementById('sell-harvest-form').addEventListener('submit', async (e) => {
  e.preventDefault();
  const res = await apiFetch('/api/v1/marketplace/harvest-listings', {
    method: 'POST',
    body: JSON.stringify({
      crop_name: document.getElementById('sell-crop').value,
      quantity_kg: Number(document.getElementById('sell-qty').value),
      quality_grade: document.getElementById('sell-grade').value,
      state: document.getElementById('sell-state').value,
      district: document.getElementById('sell-district').value,
      harvest_availability_date: new Date().toISOString().slice(0, 10),
    }),
  });
  document.getElementById('fair-price-output').textContent = `Published ${res.crop_name} at ₹${res.asking_price_per_kg}/kg!`;
});

async function loadStandingCrops() {
  const list = await apiFetch('/api/v1/marketplace/standing-crops');
  const html = [];
  for (const s of list) {
    const comp = await apiFetch(`/api/v1/marketplace/standing-crops/${s.id}/compare-contracts`);
    const bids = (comp.comparisons || [])
      .map((b, i) => `<div class="info-box" style="margin-top:6px;background:${i === 0 ? '#e8f5e9' : '#fff3e0'}"><strong>${esc(b.buyer_name)}</strong> (${esc(b.buyer_verification_status)})<br>Offered: ₹${b.offered_price_per_tonne}/t • <strong>Net Payout: ₹${b.estimated_net_farmer_realization.toLocaleString('en-IN')}</strong></div>`)
      .join('');
    html.push(`<div class="card" style="margin-bottom:8px"><strong>${esc(s.crop_name.toUpperCase())} • ${s.cultivated_acreage} Acres</strong><p class="muted">${esc(s.village)}, ${esc(s.district)}</p>${bids}</div>`);
  }
  document.getElementById('standing-crops-container').innerHTML = html.join('');
}

window.loadFarmerBuyMarket = async function loadFarmerBuyMarket() {
  const crop = document.getElementById('farmer-buy-filter').value.trim();
  const items = await apiFetch(`/api/v1/marketplace/consumer-feed${crop ? `?crop=${encodeURIComponent(crop)}` : ''}`);
  const myFpId = app.user?.farmer_profile?.id;
  const otherFarmers = items.filter((l) => l.farmer_id !== myFpId);

  document.getElementById('farmer-buy-grid').innerHTML = otherFarmers.length
    ? otherFarmers.map((l) => {
        const img = l.crop_name.toLowerCase().includes('paddy') ? '/static/images/crop_paddy.jpg' : '/static/images/marketplace_produce.jpg';
        return `
          <article class="card">
            <img src="${img}" alt="${esc(l.crop_name)}" class="card-img-top">
            <span class="badge-green">Seller: ${esc(l.seller_name)}</span>
            <h4>${esc(l.crop_name.toUpperCase())} • Grade ${esc(l.quality_grade)}</h4>
            <p class="muted">📍 ${esc(l.district)}, ${esc(l.state)} • ${l.available_quantity_kg} kg</p>
            <p class="info-box"><strong>Today's Price:</strong> ₹${l.todays_price_per_kg}/kg | <strong>Previous:</strong> ₹${l.previous_mandi_price_per_kg || 'N/A'}/kg</p>
            <button type="button" class="btn-primary f-buy-btn" data-id="${esc(l.id)}">Buy 20 kg from Farmer</button>
          </article>
        `;
      }).join('')
    : '<p class="muted">No other farmer listings match right now.</p>';

  document.querySelectorAll('.f-buy-btn').forEach((btn) => {
    btn.addEventListener('click', async () => {
      try {
        const ord = await apiFetch('/api/v1/marketplace/orders', {
          method: 'POST',
          body: JSON.stringify({ listing_id: btn.dataset.id, quantity_kg: 20, delivery_option: 'farm_pickup' }),
        });
        alert(`Purchased! Order ${ord.order_id} placed for ₹${ord.total_amount}.`);
      } catch (err) {
        alert(err.message);
      }
    });
  });
};
document.getElementById('load-farmer-buy-btn').addEventListener('click', window.loadFarmerBuyMarket);

// === SCHEMES ===
async function loadSchemes() {
  const data = await apiFetch(`/api/v1/business/schemes?state=${encodeURIComponent(document.getElementById('scheme-state').value)}&cultivation_status=${encodeURIComponent(document.getElementById('scheme-status').value)}`);
  document.getElementById('schemes-container').innerHTML = (data.schemes || [])
    .map((s) => `<article class="card"><img src="/static/images/govt_schemes.svg" alt="Scheme" class="card-img-top"><h4>${esc(s.scheme_name)}</h4><p>${esc(s.benefits_summary)}</p><a href="${esc(s.official_application_link)}" target="_blank" rel="noopener" class="btn-outline" style="display:inline-block;text-decoration:none;">Apply Portal ↗</a></article>`)
    .join('');
  await translateEntireDOM(app.lang);
}
document.getElementById('load-schemes-btn').addEventListener('click', loadSchemes);

// === CONSUMER PORTAL ===
window.loadConsumerFeed = async function loadConsumerFeed() {
  const crop = document.getElementById('consumer-crop-filter').value.trim();
  const items = await apiFetch(`/api/v1/marketplace/consumer-feed${crop ? `?crop=${encodeURIComponent(crop)}` : ''}`);
  document.getElementById('consumer-feed-grid').innerHTML = items
    .map((l) => {
      const img = l.crop_name.toLowerCase().includes('paddy') ? '/static/images/crop_paddy.jpg' : '/static/images/marketplace_produce.jpg';
      const oldHist = (l.price_history || []).map((h) => `${h.date}: ₹${h.modal_price_per_kg}/kg (${h.market})`).join('<br>');
      return `
        <article class="card">
          <img src="${img}" alt="${esc(l.crop_name)}" class="card-img-top">
          <span class="badge-green">Farmer: ${esc(l.seller_name)}</span>
          <h3>${esc(l.crop_name.toUpperCase())} • Grade ${esc(l.quality_grade)}</h3>
          <p class="muted">📍 ${esc(l.village || '')}, ${esc(l.district)}, ${esc(l.state)} • ${l.available_quantity_kg} kg</p>
          <p class="info-box">
            <strong>Today's Farmer Price:</strong> ₹${l.todays_price_per_kg}/kg<br>
            <strong>Old / Previous Mandi Price:</strong> ${l.previous_mandi_price_per_kg ? `₹${l.previous_mandi_price_per_kg}/kg` : 'N/A'}<br>
            <strong>Retail Reference:</strong> ${l.comparable_retail_price_per_kg ? `₹${l.comparable_retail_price_per_kg}/kg` : 'N/A'}
          </p>
          ${oldHist ? `<p class="muted"><strong>Price History:</strong><br>${oldHist}</p>` : ''}
          <button type="button" class="btn-primary c-buy-btn" data-id="${esc(l.id)}">Buy 20 kg Now</button>
        </article>
      `;
    })
    .join('');

  document.querySelectorAll('.c-buy-btn').forEach((btn) => {
    btn.addEventListener('click', async () => {
      const ord = await apiFetch('/api/v1/marketplace/orders', {
        method: 'POST',
        body: JSON.stringify({ listing_id: btn.dataset.id, quantity_kg: 20, delivery_option: 'farm_pickup' }),
      });
      alert(`Order placed for ₹${ord.total_amount}!`);
      loadMyOrders();
    });
  });
  await translateEntireDOM(app.lang);
};
document.getElementById('load-consumer-feed-btn').addEventListener('click', window.loadConsumerFeed);

async function loadMyOrders() {
  const rows = await apiFetch('/api/v1/marketplace/my-orders');
  document.getElementById('consumer-orders-list').innerHTML = rows.length
    ? rows.map((o) => `<div class="info-box" style="margin-bottom:8px"><strong>${esc(o.crop_name.toUpperCase())}</strong> • ${o.quantity_kg} kg • ₹${o.total_amount} • Status: <strong>${esc(o.order_status)}</strong></div>`).join('')
    : '<p class="muted">No orders placed yet.</p>';
}

// === GOVERNMENT DOCTOR PORTAL (CASES + SEPARATE BLOG & INFO REQUESTS) ===
async function loadGovtDoctorQueue() {
  const rows = await apiFetch('/api/v1/intelligence/crop-doctor/consultations');
  document.getElementById('govt-doctor-queue').innerHTML = rows
    .map((c) => `
      <article class="card">
        ${c.photo_url ? `<img src="${esc(c.photo_url)}" alt="Farmer crop photo" class="card-img-top">` : ''}
        <span class="badge-green">${esc(c.status)}</span>
        <h3>${esc(c.farmer_name)} • ${esc(c.crop_slug.toUpperCase())}</h3>
        <p class="muted">📍 ${esc(c.district)}, ${esc(c.state)}</p>
        <p><strong>Farmer Problem:</strong> ${esc(c.symptoms)}</p>
        <form class="stack-form doc-solve-form" data-id="${esc(c.id)}">
          <select name="tier">
            <option value="state_govt">State Government Agriculture Doctor</option>
            <option value="central_govt">Central Government Agriculture Doctor</option>
          </select>
          <textarea name="advice" rows="2" placeholder="Write clear solution..." required></textarea>
          <input name="pesticide" placeholder="Pesticide (e.g. Azadirachtin 1500 ppm)">
          <input name="fertilizer" placeholder="Fertilizer (e.g. MOP + Zinc Sulphate)">
          <input name="seeds" placeholder="Weather-matched seeds (e.g. MTU-1010)">
          <button type="submit" class="btn-primary">Send Solution to Farmer</button>
        </form>
      </article>
    `)
    .join('');

  document.querySelectorAll('.doc-solve-form').forEach((form) => {
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      await apiFetch(`/api/v1/intelligence/crop-doctor/consultations/${form.dataset.id}/respond`, {
        method: 'POST',
        body: JSON.stringify({
          doctor_tier: form.tier.value,
          diagnosis_and_advice: form.advice.value,
          prescribed_pesticides: form.pesticide.value ? [form.pesticide.value] : [],
          recommended_fertilizers: form.fertilizer.value ? [form.fertilizer.value] : [],
          weather_based_seeds: form.seeds.value ? [form.seeds.value] : [],
        }),
      });
      alert('Solution, pesticides, fertilizers & weather seed advice sent!');
      loadGovtDoctorQueue();
    });
  });
}

document.getElementById('doc-create-blog-form').addEventListener('submit', async (e) => {
  e.preventDefault();
  await apiFetch('/api/v1/intelligence/doctor-blogs', {
    method: 'POST',
    body: JSON.stringify({
      title: document.getElementById('db-title').value.trim(),
      category: document.getElementById('db-cat').value,
      crop_slug: document.getElementById('db-crop').value.trim(),
      summary: document.getElementById('db-summary').value.trim(),
      content: document.getElementById('db-content').value.trim(),
    }),
  });
  document.getElementById('doc-create-blog-form').reset();
  alert('Doctor Blog published! All farmers can read it now.');
});

async function loadDoctorInfoRequestsQueue() {
  const rows = await apiFetch('/api/v1/intelligence/info-requests');
  document.getElementById('doc-info-requests-queue').innerHTML = rows.length
    ? rows.map((r) => `
        <div class="card" style="margin-bottom:10px">
          <span class="badge-green">${esc(r.status)} • ${esc(r.crop_slug)}</span>
          <h4>${esc(r.farmer_name)} (${esc(r.district)}, ${esc(r.state)})</h4>
          <p>${esc(r.question_topic)}</p>
          ${r.doctor_reply ? `<p class="info-box"><strong>Sent:</strong> ${esc(r.doctor_reply)}</p>` : ''}
          <form class="stack-form doc-info-reply-form" data-id="${esc(r.id)}">
            <textarea name="reply" rows="2" placeholder="Send helpful crop-growing guide..." required></textarea>
            <button type="submit" class="btn-amber">Send Guidance to Farmer</button>
          </form>
        </div>
      `).join('')
    : '<p class="muted">No farmer info requests yet.</p>';

  document.querySelectorAll('.doc-info-reply-form').forEach((form) => {
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      await apiFetch(`/api/v1/intelligence/info-requests/${form.dataset.id}/reply`, {
        method: 'POST',
        body: JSON.stringify({ reply_text: form.reply.value }),
      });
      alert('Guidance sent to farmer!');
      loadDoctorInfoRequestsQueue();
    });
  });
}

// === PLATFORM ADMINISTRATOR ===
async function loadPlatformAdminMonitor() {
  const data = await apiFetch('/api/v1/admin/live-monitor');
  const c = data.overview;
  document.getElementById('admin-live-dashboard').innerHTML = `
    <div class="card-grid" style="margin-bottom:1rem">
      <div class="card"><strong>Farmers Registered</strong><h2>${c.farmers}</h2></div>
      <div class="card"><strong>Consumers &amp; Buyers</strong><h2>${c.buyers}</h2></div>
      <div class="card"><strong>Orders</strong><h2>${c.purchase_orders}</h2></div>
      <div class="card"><strong>Standing Contracts</strong><h2>${c.standing_crop_listings}</h2></div>
      <div class="card"><strong>Communities</strong><h2>${c.communities_and_fpos}</h2></div>
    </div>
    <div class="two-col">
      <div class="card">
        <h3>Farmers Activity</h3>
        ${data.farmers.map((f) => `<p class="info-box" style="margin-bottom:6px"><strong>${esc(f.name)}</strong> (${esc(f.location)}) • Lang: ${esc(f.language)}</p>`).join('')}
      </div>
      <div class="card">
        <h3>Orders</h3>
        ${data.consumer_orders.length ? data.consumer_orders.map((o) => `<p class="info-box" style="margin-bottom:6px">${esc(o.buyer_name)} bought ${o.quantity_kg} kg ${esc(o.crop)} (₹${o.total_amount_inr})</p>`).join('') : '<p class="muted">No orders yet.</p>'}
      </div>
      <div class="card">
        <h3>Doctor Cases</h3>
        ${data.doctor_cases.map((d) => `<p class="info-box" style="margin-bottom:6px"><strong>${esc(d.farmer_name)}</strong> (${esc(d.crop)}) — ${d.has_govt_solution ? 'Solved' : 'Pending'}</p>`).join('')}
      </div>
      <div class="card">
        <h3>Communities</h3>
        ${data.communities.map((g) => `<p class="info-box" style="margin-bottom:6px"><strong>${esc(g.name)}</strong> (${esc(g.invite_code || '')}) • ${g.message_count} messages</p>`).join('')}
      </div>
    </div>
  `;
}

// === BOOTSTRAP ===
(async function bootstrap() {
  applyThemeMode(app.theme);
  await Promise.all([loadLanguageBundle(app.lang), initStatesAndDistricts()]);
  initAllMicButtons();
  if (app.token) {
    try {
      await enterPortalShell();
    } catch {
      app.token = null;
      localStorage.removeItem('fp_token');
    }
  }
})();
