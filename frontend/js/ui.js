/**
 * UI Components — Toast notifications, pipeline stepper, candidate cards, markdown rendering.
 */
const ui = {
  // ── Toast Notifications ────────────────────────────────
  showToast(message, type = 'info', duration = 4000) {
    const container = document.getElementById('toastContainer');
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    const icons = { success: '✅', error: '❌', info: 'ℹ️', warning: '⚠️' };
    toast.innerHTML = `<span>${icons[type] || ''}</span><span>${message}</span>`;
    container.appendChild(toast);
    setTimeout(() => {
      toast.style.opacity = '0';
      toast.style.transform = 'translateX(40px)';
      toast.style.transition = 'all 0.3s';
      setTimeout(() => toast.remove(), 300);
    }, duration);
  },

  // ── Pipeline Stepper ───────────────────────────────────
  updatePipeline(currentAgent, progress) {
    const steps = document.querySelectorAll('.step');
    const agentNum = typeof currentAgent === 'number' ? currentAgent : 0;

    steps.forEach(step => {
      const stepNum = parseInt(step.dataset.step);
      step.classList.remove('active', 'completed', 'error');
      if (stepNum < agentNum) step.classList.add('completed');
      else if (stepNum === agentNum) step.classList.add('active');
    });

    const fill = document.getElementById('progressBarFill');
    if (fill) fill.style.width = `${progress}%`;
  },

  setPipelineError() {
    const steps = document.querySelectorAll('.step.active');
    steps.forEach(s => { s.classList.remove('active'); s.classList.add('error'); });
  },

  completePipeline() {
    document.querySelectorAll('.step').forEach(s => {
      s.classList.remove('active', 'error');
      s.classList.add('completed');
    });
    document.getElementById('progressBarFill').style.width = '100%';
  },

  // ── Stats ──────────────────────────────────────────────
  renderStats(summary) {
    document.getElementById('statTotal').textContent = summary.total_analyzed || 0;
    document.getElementById('statShortlisted').textContent = summary.shortlisted_count || 0;
    document.getElementById('statAvgScore').textContent = summary.average_score || 0;
    document.getElementById('statMaybe').textContent = summary.maybe_count || 0;
  },

  // ── JD Preview ─────────────────────────────────────────
  renderJDPreview(jd) {
    const title = document.getElementById('parsedRoleTitle');
    title.textContent = jd.role_title || 'Parsed Job Requirements';

    const container = document.getElementById('jdPreviewContent');
    const fields = [
      { label: 'Must-Have Skills', value: (jd.must_have_skills || []).join(', '), type: 'pills-blue' },
      { label: 'Good-to-Have Skills', value: (jd.good_to_have_skills || []).join(', '), type: 'pills-green' },
      { label: 'Min Experience', value: jd.min_experience_years != null ? `${jd.min_experience_years} years` : 'Not specified' },
      { label: 'Education', value: jd.education_requirement || 'Not specified' },
      { label: 'Keywords', value: (jd.keywords || []).join(', ') },
      { label: 'Red Flags', value: (jd.red_flags || []).join(', '), type: 'pills-red' }
    ];

    container.innerHTML = fields.map(f => {
      let valueHtml = f.value || 'N/A';
      if (f.type && f.value) {
        const color = f.type.split('-')[1];
        const items = f.value.split(', ');
        valueHtml = `<div class="pill-list">${items.map(i => `<span class="pill pill-${color}">${i}</span>`).join('')}</div>`;
      }
      return `<div class="jd-field"><div class="jd-field-label">${f.label}</div><div class="jd-field-value">${valueHtml}</div></div>`;
    }).join('');
  },

  // ── Candidate Cards ────────────────────────────────────
  renderCandidates(candidates) {
    const container = document.getElementById('candidatesList');
    if (!candidates || candidates.length === 0) {
      container.innerHTML = '<p style="color: var(--text-muted); text-align: center; padding: 20px;">No candidates to display</p>';
      return;
    }

    container.innerHTML = candidates.map((c, i) => {
      const score = c.score || 0;
      const scoreClass = score >= 70 ? 'score-high' : score >= 45 ? 'score-mid' : 'score-low';
      const rec = (c.recommendation || 'NO').toUpperCase();
      const recClass = rec === 'YES' ? 'rec-yes' : rec === 'MAYBE' ? 'rec-maybe' : 'rec-no';

      const matched = (c.skills_matched || []).map(s => `<span class="pill pill-green">${s}</span>`).join('');
      const missing = (c.skills_missing || []).map(s => `<span class="pill pill-red">${s}</span>`).join('');
      const strengths = (c.strengths || []).map(s => `<li>${s}</li>`).join('');
      const weaknesses = (c.weaknesses || []).map(s => `<li>${s}</li>`).join('');

      return `
        <div class="candidate-card" id="candidate-${i}">
          <div class="candidate-header" onclick="document.getElementById('candidate-${i}').classList.toggle('expanded')">
            <div class="candidate-rank">${c.rank || i + 1}</div>
            <div class="candidate-info">
              <div class="candidate-name">${c.name || 'Unknown'}</div>
              <div class="candidate-file">${c.source_file || ''}</div>
            </div>
            <span class="candidate-score-badge ${scoreClass}">${score}</span>
            <span class="rec-badge ${recClass}">${rec}</span>
          </div>
          <div class="candidate-details">
            <div class="detail-grid">
              <div class="detail-section">
                <h4>Skills Matched</h4>
                <div class="pill-list">${matched || '<span class="detail-text">None identified</span>'}</div>
              </div>
              <div class="detail-section">
                <h4>Skills Missing</h4>
                <div class="pill-list">${missing || '<span class="detail-text">None</span>'}</div>
              </div>
              <div class="detail-section">
                <h4>Strengths</h4>
                <ul class="detail-text">${strengths || '<li>N/A</li>'}</ul>
              </div>
              <div class="detail-section">
                <h4>Weaknesses</h4>
                <ul class="detail-text">${weaknesses || '<li>N/A</li>'}</ul>
              </div>
            </div>
            ${c.reasoning ? `<div class="reasoning-text">"${c.reasoning}"</div>` : ''}
            ${c.adjustment_reason ? `<div class="reasoning-text" style="border-left-color: var(--accent-amber);">Validation: ${c.adjustment_reason}</div>` : ''}
          </div>
        </div>`;
    }).join('');
  },

  // ── Markdown Report ────────────────────────────────────
  renderReport(markdown) {
    const container = document.getElementById('reportContent');
    // Simple markdown to HTML conversion
    let html = markdown
      .replace(/^### (.*$)/gm, '<h3>$1</h3>')
      .replace(/^## (.*$)/gm, '<h2>$1</h2>')
      .replace(/^# (.*$)/gm, '<h1>$1</h1>')
      .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
      .replace(/\*(.*?)\*/g, '<em>$1</em>')
      .replace(/^\- (.*$)/gm, '<li>$1</li>')
      .replace(/^\d+\. (.*$)/gm, '<li>$1</li>')
      .replace(/\n\n/g, '<br><br>');

    // Handle tables
    const tableRegex = /\|(.+)\|\n\|[-| :]+\|\n((?:\|.+\|\n?)*)/g;
    html = html.replace(tableRegex, (match, headerRow, bodyRows) => {
      const headers = headerRow.split('|').filter(c => c.trim()).map(c => `<th>${c.trim()}</th>`).join('');
      const rows = bodyRows.trim().split('\n').map(row => {
        const cells = row.split('|').filter(c => c.trim()).map(c => `<td>${c.trim()}</td>`).join('');
        return `<tr>${cells}</tr>`;
      }).join('');
      return `<table><thead><tr>${headers}</tr></thead><tbody>${rows}</tbody></table>`;
    });

    container.innerHTML = html;
  }
};
