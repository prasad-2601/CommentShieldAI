// ═══════════════════════════════════════════════════════
// CommentShield AI — Dashboard JavaScript
// ═══════════════════════════════════════════════════════

// ── Toast Notifications ────────────────────────────────
function showToast(message, type = 'info') {
  const container = document.getElementById('toast-container');
  const toast = document.createElement('div');
  toast.className = `toast ${type}`;
  const icons = { success: '✅', error: '❌', info: 'ℹ️' };
  toast.innerHTML = `<span>${icons[type] || 'ℹ️'}</span> <span>${message}</span>`;
  container.appendChild(toast);
  setTimeout(() => {
    toast.style.animation = 'fadeOut 0.4s ease forwards';
    setTimeout(() => toast.remove(), 400);
  }, 3500);
}

// ── Sidebar Navigation ─────────────────────────────────
function showPage(name) {
  document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));
  const page = document.getElementById('page-' + name);
  const nav  = document.getElementById('nav-'  + name);
  if (page) page.classList.add('active');
  if (nav)  nav.classList.add('active');
  const titles = {
    dashboard: '📊 Dashboard',
    analyze: '🔍 Analyze Comments',
    csv: '📁 CSV Upload',
    youtube: '▶️ YouTube Fetch',
    blacklist: '🚫 Blacklist',
    report: '📋 Generate Report',
  };
  document.getElementById('topbarTitle').textContent = titles[name] || 'Dashboard';
  if (window.innerWidth <= 900) document.getElementById('sidebar').classList.remove('open');
  if (name === 'dashboard') loadDashboardStats();
  if (name === 'blacklist') loadBlacklist();
}

function toggleSidebar() {
  document.getElementById('sidebar').classList.toggle('open');
}

// ── User Avatar Init ───────────────────────────────────
(function initAvatar() {
  const nameEl = document.getElementById('userNameDisplay');
  const avatarEl = document.getElementById('userAvatar');
  if (nameEl && avatarEl) {
    avatarEl.textContent = (nameEl.textContent || '?')[0].toUpperCase();
  }
})();

// ── Loading Overlay ────────────────────────────────────
function showLoading(text = 'Analyzing with AI...') {
  const overlay = document.getElementById('loadingOverlay');
  overlay.querySelector('.loading-text').textContent = text;
  overlay.classList.add('show');
}
function hideLoading() {
  document.getElementById('loadingOverlay').classList.remove('show');
}

// ── Dashboard Stats ────────────────────────────────────
let trendChartInstance = null;
let donutChartInstance = null;

async function loadDashboardStats() {
  try {
    const res = await fetch('/api/dashboard-stats');
    const data = await res.json();

    document.getElementById('totalCount').textContent   = data.total;
    document.getElementById('toxicCount').textContent   = data.toxic;
    document.getElementById('safeCount').textContent    = data.safe;
    document.getElementById('offenderCount').textContent = data.top_offenders.length;

    renderTrendChart(data.trend);
    renderDonutChart(data.label_distribution);
    renderOffenders(data.top_offenders);
    renderRecentFlagged(data.recent_flagged);
  } catch (e) {
    showToast('Failed to load dashboard stats', 'error');
  }
}

function renderTrendChart(trend) {
  const ctx = document.getElementById('trendChart').getContext('2d');
  if (trendChartInstance) trendChartInstance.destroy();
  trendChartInstance = new Chart(ctx, {
    type: 'line',
    data: {
      labels: trend.map(t => {
        const d = new Date(t.date);
        return d.toLocaleDateString('en', { month: 'short', day: 'numeric' });
      }),
      datasets: [{
        label: 'Comments Analyzed',
        data: trend.map(t => t.count),
        borderColor: '#6C63FF',
        backgroundColor: 'rgba(108,99,255,0.12)',
        borderWidth: 2.5,
        fill: true,
        tension: 0.4,
        pointBackgroundColor: '#6C63FF',
        pointRadius: 4,
        pointHoverRadius: 7,
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: true,
      aspectRatio: 2.5,
      plugins: { legend: { display: false } },
      scales: {
        x: { grid: { color: 'rgba(255,255,255,0.04)' }, ticks: { color: '#8884A8', font: { size: 11 } } },
        y: { grid: { color: 'rgba(255,255,255,0.04)' }, ticks: { color: '#8884A8', font: { size: 11 } }, beginAtZero: true, precision: 0 }
      }
    }
  });
}

function renderDonutChart(dist) {
  const wrap = document.getElementById('donutChart').parentElement;
  const ctx  = document.getElementById('donutChart').getContext('2d');
  if (donutChartInstance) donutChartInstance.destroy();

  const labels = Object.keys(dist);
  const values = Object.values(dist);

  // Show placeholder when no data
  if (!labels.length) {
    wrap.innerHTML = `
      <div style="height:100%;display:flex;flex-direction:column;align-items:center;
                  justify-content:center;color:var(--text-dim);font-size:13px;">
        <div style="font-size:36px;margin-bottom:10px;">📊</div>
        <div>No data yet — analyze some comments!</div>
      </div>`;
    return;
  }

  const colors = {
    Safe: '#00E096', Toxic: '#FF4560', Threat: '#FF3C32',
    'Hate Speech': '#FF8C00', Harassment: '#FEB019', Spam: '#00B4D8'
  };
  donutChartInstance = new Chart(ctx, {
    type: 'doughnut',
    data: {
      labels,
      datasets: [{
        data: values,
        backgroundColor: labels.map(l => colors[l] || '#6C63FF'),
        borderColor: '#1A1A2E',
        borderWidth: 3,
        hoverOffset: 6,
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: true,
      aspectRatio: 1.6,
      cutout: '65%',
      plugins: {
        legend: {
          position: 'bottom',
          labels: { color: '#8884A8', font: { size: 11 }, padding: 10, boxWidth: 12 }
        }
      }
    }
  });
}

function renderOffenders(offenders) {
  const el = document.getElementById('offendersList');
  if (!offenders.length) {
    el.innerHTML = '<div style="color:var(--text-dim);font-size:13px;text-align:center;padding:20px;">No offenders detected yet.</div>';
    return;
  }
  el.innerHTML = offenders.slice(0, 8).map((o, i) => `
    <div class="offender-row">
      <div class="offender-rank">${i + 1}</div>
      <div class="offender-avatar">${o.username[0].toUpperCase()}</div>
      <div class="offender-info">
        <div class="offender-name">${escHtml(o.username)}</div>
        <div class="offender-count">${o.count} toxic comment${o.count > 1 ? 's' : ''}</div>
      </div>
      <div class="offender-score">${o.avg_score}%</div>
    </div>
  `).join('');
}

function renderRecentFlagged(items) {
  const el = document.getElementById('recentFlagged');
  if (!items.length) {
    el.innerHTML = '<div style="color:var(--text-dim);font-size:13px;text-align:center;padding:20px;">No toxic comments detected yet.</div>';
    return;
  }
  el.innerHTML = `
    <table>
      <thead><tr><th>User</th><th>Comment</th><th>Label</th><th>Score</th></tr></thead>
      <tbody>
        ${items.map(r => `
          <tr>
            <td style="font-weight:600;font-size:12px;">${escHtml(r.username)}</td>
            <td class="comment-cell">${escHtml(r.comment)}</td>
            <td>${badgeHtml(r.label)}</td>
            <td style="font-weight:700;color:var(--danger);">${r.score}%</td>
          </tr>
        `).join('')}
      </tbody>
    </table>`;
}

// ── Single Comment Analysis ────────────────────────────
async function analyzeSingle() {
  const username = document.getElementById('singleUsername').value.trim() || 'anonymous';
  const comment  = document.getElementById('singleComment').value.trim();
  if (!comment) { showToast('Please enter a comment to analyze', 'error'); return; }

  showLoading('Analyzing comment with AI...');
  try {
    const res = await fetch('/api/analyze', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, comment, comments: [{ username, comment }] })
    });
    const data = await res.json();
    hideLoading();
    if (data.error) { showToast(data.error, 'error'); return; }
    const result = data.results[0];
    document.getElementById('singleResult').innerHTML = buildResultCard(result);
    showToast('Analysis complete!', 'success');
  } catch (e) {
    hideLoading();
    showToast('Analysis failed: ' + e.message, 'error');
  }
}

// ── Bulk Analysis ──────────────────────────────────────
async function analyzeBulk() {
  const raw = document.getElementById('bulkComments').value.trim();
  if (!raw) { showToast('Please enter comments to analyze', 'error'); return; }

  const lines = raw.split('\n').filter(l => l.trim());
  const comments = lines.map(line => {
    const idx = line.indexOf(':');
    if (idx > 0) {
      return { username: line.slice(0, idx).trim(), comment: line.slice(idx + 1).trim() };
    }
    return { username: 'anonymous', comment: line.trim() };
  }).filter(c => c.comment);

  if (!comments.length) { showToast('No valid comments found', 'error'); return; }
  showLoading(`Analyzing ${comments.length} comments...`);

  try {
    const res = await fetch('/api/analyze', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ comments })
    });
    const data = await res.json();
    hideLoading();
    if (data.error) { showToast(data.error, 'error'); return; }
    renderResultsList(data.results, 'bulkResults');
    showToast(`Analyzed ${data.analyzed} comments!`, 'success');
  } catch (e) {
    hideLoading();
    showToast('Bulk analysis failed: ' + e.message, 'error');
  }
}

// ── CSV Upload ─────────────────────────────────────────
let selectedCSV = null;

function handleCSVSelect(input) {
  const file = input.files[0];
  if (!file) return;
  selectedCSV = file;
  document.getElementById('csvFileName').textContent = file.name;
  document.getElementById('csvFileSize').textContent = formatBytes(file.size);
  document.getElementById('csvFileInfo').style.display = 'block';
  document.getElementById('csvUploadBtn').disabled = false;
}

function clearCSV() {
  selectedCSV = null;
  document.getElementById('csvFile').value = '';
  document.getElementById('csvFileInfo').style.display = 'none';
  document.getElementById('csvUploadBtn').disabled = true;
  document.getElementById('csvResults').innerHTML = '';
}

async function uploadCSV() {
  if (!selectedCSV) { showToast('Please select a CSV file', 'error'); return; }
  const formData = new FormData();
  formData.append('file', selectedCSV);
  showLoading('Processing CSV file...');
  try {
    const res = await fetch('/api/upload-csv', { method: 'POST', body: formData });
    const data = await res.json();
    hideLoading();
    if (data.error) { showToast(data.error, 'error'); return; }
    renderResultsList(data.results, 'csvResults');
    showToast(`Analyzed ${data.analyzed} comments from CSV!`, 'success');
  } catch (e) {
    hideLoading();
    showToast('CSV upload failed: ' + e.message, 'error');
  }
}

// Drag & Drop
const dropZone = document.getElementById('dropZone');
if (dropZone) {
  dropZone.addEventListener('dragover', e => { e.preventDefault(); dropZone.classList.add('dragover'); });
  dropZone.addEventListener('dragleave', () => dropZone.classList.remove('dragover'));
  dropZone.addEventListener('drop', e => {
    e.preventDefault();
    dropZone.classList.remove('dragover');
    const file = e.dataTransfer.files[0];
    if (file && file.name.endsWith('.csv')) {
      const input = document.getElementById('csvFile');
      const dt = new DataTransfer();
      dt.items.add(file);
      input.files = dt.files;
      handleCSVSelect(input);
    } else {
      showToast('Please drop a .csv file', 'error');
    }
  });
}

// ── YouTube Fetch ──────────────────────────────────────
async function fetchYouTube() {
  const url = document.getElementById('ytUrl').value.trim();
  if (!url) { showToast('Please enter a YouTube URL', 'error'); return; }
  showLoading('Fetching YouTube comments...');
  try {
    const res = await fetch('/api/youtube', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url })
    });
    const data = await res.json();
    hideLoading();
    if (data.error) { showToast(data.error, 'error'); return; }
    renderResultsList(data.results, 'ytResults');
    showToast(`Fetched & analyzed ${data.analyzed} YouTube comments!`, 'success');
  } catch (e) {
    hideLoading();
    showToast('YouTube fetch failed: ' + e.message, 'error');
  }
}

// ── Blacklist ──────────────────────────────────────────
async function loadBlacklist() {
  try {
    const res = await fetch('/api/blacklist');
    const data = await res.json();
    const body = document.getElementById('blacklistBody');
    if (!data.length) {
      body.innerHTML = '<tr><td colspan="7" style="text-align:center;color:var(--text-dim);padding:30px;">No blacklisted users yet.</td></tr>';
      return;
    }
    body.innerHTML = data.map((r, i) => `
      <tr>
        <td style="color:var(--text-dim);font-weight:600;">${i + 1}</td>
        <td style="font-weight:700;">
          <div style="display:flex;align-items:center;gap:8px;">
            <div style="width:28px;height:28px;border-radius:50%;background:linear-gradient(135deg,var(--danger),#cc2244);display:flex;align-items:center;justify-content:center;font-size:12px;font-weight:700;color:#fff;">
              ${r.username[0].toUpperCase()}
            </div>
            ${escHtml(r.username)}
          </div>
        </td>
        <td><span style="color:var(--danger);font-weight:700;">${r.toxic_count}</span></td>
        <td>${r.avg_score.toFixed(1)}%</td>
        <td>${riskBadge(r.risk_level)}</td>
        <td style="color:var(--text-muted);font-size:12px;">${r.last_seen ? r.last_seen.slice(0, 16) : '—'}</td>
        <td>
          <button class="btn btn-danger btn-sm" onclick="goToReport('${escHtml(r.username)}')">
            <i class="fas fa-file-pdf"></i> Report
          </button>
        </td>
      </tr>
    `).join('');
  } catch (e) {
    showToast('Failed to load blacklist', 'error');
  }
}

function goToReport(username) {
  document.getElementById('reportUsername').value = username;
  showPage('report');
}

// ── Generate PDF Report ────────────────────────────────
async function generateReport() {
  const username  = document.getElementById('reportUsername').value.trim();
  const videoLink = document.getElementById('reportVideoLink').value.trim();
  if (!username) { showToast('Please enter a username', 'error'); return; }

  const statusEl = document.getElementById('reportStatus');
  statusEl.innerHTML = `
    <div style="display:flex;align-items:center;gap:12px;background:rgba(108,99,255,0.08);border:1px solid var(--border);border-radius:10px;padding:16px;">
      <div class="spinner"></div>
      <span style="font-size:14px;">Generating PDF report for <strong>${escHtml(username)}</strong>...</span>
    </div>`;
  showLoading('Generating PDF report...');

  try {
    const res = await fetch('/api/generate-report', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, video_link: videoLink })
    });
    hideLoading();

    if (res.ok) {
      const blob = await res.blob();
      const url  = URL.createObjectURL(blob);
      const a    = document.createElement('a');
      a.href     = url;
      a.download = `CommentShield_Report_${username}.pdf`;
      a.click();
      URL.revokeObjectURL(url);
      statusEl.innerHTML = `
        <div style="background:rgba(0,224,150,0.08);border:1px solid rgba(0,224,150,0.25);border-radius:10px;padding:16px;color:var(--success);">
          <i class="fas fa-check-circle"></i> Report downloaded successfully! Check your Downloads folder.
        </div>`;
      showToast('PDF report generated!', 'success');
    } else {
      const err = await res.json();
      statusEl.innerHTML = `<div class="error-msg"><i class="fas fa-exclamation-circle"></i> ${escHtml(err.error || 'Report generation failed')}</div>`;
      showToast(err.error || 'Report generation failed', 'error');
    }
  } catch (e) {
    hideLoading();
    statusEl.innerHTML = `<div class="error-msg"><i class="fas fa-exclamation-circle"></i> ${e.message}</div>`;
    showToast('Report generation failed: ' + e.message, 'error');
  }
}

// ── Render Helpers ─────────────────────────────────────
function renderResultsList(results, containerId) {
  const el = document.getElementById(containerId);
  if (!results.length) {
    el.innerHTML = '<div class="card" style="text-align:center;color:var(--text-dim);">No results to display.</div>';
    return;
  }

  const summary = results.reduce((acc, r) => {
    acc[r.label] = (acc[r.label] || 0) + 1;
    return acc;
  }, {});

  const toxicCount = results.filter(r => r.label !== 'Safe').length;

  el.innerHTML = `
    <div class="card" style="margin-bottom:16px;">
      <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:12px;">
        <div>
          <div style="font-size:18px;font-weight:800;">${results.length} comments analyzed</div>
          <div style="font-size:13px;color:var(--text-muted);margin-top:2px;">
            <span style="color:var(--danger);font-weight:600;">${toxicCount} toxic</span> &nbsp;·&nbsp;
            <span style="color:var(--success);font-weight:600;">${results.length - toxicCount} safe</span>
          </div>
        </div>
        <div style="display:flex;flex-wrap:wrap;gap:6px;">
          ${Object.entries(summary).map(([l, c]) => `
            <span style="font-size:12px;padding:4px 10px;border-radius:99px;background:rgba(108,99,255,0.1);color:var(--text-muted);">
              ${l}: <strong style="color:var(--text);">${c}</strong>
            </span>`).join('')}
        </div>
      </div>
    </div>
    <div>
      ${results.map(r => buildResultCard(r)).join('')}
    </div>
  `;
}

function buildResultCard(r) {
  const labelClass = r.label.toLowerCase().replace(' ', '-').replace('hate speech','hate').replace('harassment','harass');
  const isHarmful  = r.label !== 'Safe';
  const scoreColor = isHarmful ? 'var(--danger)' : 'var(--success)';
  const allScoresHtml = r.all_scores
    ? Object.entries(r.all_scores).map(([l, s]) =>
        `<span class="result-score-tag">${l}: ${s}%</span>`
      ).join('')
    : '';

  return `
    <div class="result-item ${labelClass}">
      <div style="flex-shrink:0;padding-top:2px;">${isHarmful ? '⚠️' : '✅'}</div>
      <div class="result-meta">
        <div class="result-user">@${escHtml(r.username || 'anonymous')}</div>
        <div class="result-comment">${escHtml(r.comment)}</div>
        <div style="display:flex;align-items:center;gap:10px;margin-top:6px;flex-wrap:wrap;">
          ${badgeHtml(r.label)}
          <span style="font-size:13px;font-weight:800;color:${scoreColor};">${r.score}%</span>
          <div class="score-bar" style="flex:1;min-width:100px;">
            <div class="score-bar-fill">
              <div class="inner" style="width:${r.score}%"></div>
            </div>
          </div>
        </div>
        ${allScoresHtml ? `<div class="result-scores" style="margin-top:8px;">${allScoresHtml}</div>` : ''}
      </div>
    </div>`;
}

function badgeHtml(label) {
  const map = {
    'Toxic': 'badge-toxic',
    'Threat': 'badge-threat',
    'Hate Speech': 'badge-hate',
    'Harassment': 'badge-harass',
    'Spam': 'badge-spam',
    'Safe': 'badge-safe',
  };
  return `<span class="badge ${map[label] || 'badge-safe'}">${label}</span>`;
}

function riskBadge(risk) {
  const map = { Critical: 'badge-critical', High: 'badge-high', Medium: 'badge-medium', Low: 'badge-low' };
  return `<span class="badge ${map[risk] || 'badge-low'}">${risk}</span>`;
}

function escHtml(str) {
  return String(str || '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}

function formatBytes(bytes) {
  if (bytes < 1024) return bytes + ' B';
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
  return (bytes / 1024 / 1024).toFixed(1) + ' MB';
}

// ── Init ───────────────────────────────────────────────
loadDashboardStats();
