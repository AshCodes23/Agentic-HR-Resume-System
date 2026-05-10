/**
 * Main Application — Orchestrates file uploads, JD analysis, and pipeline monitoring.
 */
(function() {
  // ── State ───────────────────────────────────────────────
  let selectedFiles = [];
  let currentJobId = null;
  let sseSource = null;
  let markdownReport = '';

  // ── DOM Elements ────────────────────────────────────────
  const $ = id => document.getElementById(id);
  const uploadZone = $('uploadZone');
  const fileInput = $('fileInput');
  const fileList = $('fileList');
  const uploadActions = $('uploadActions');
  const uploadBtn = $('uploadBtn');
  const fileCount = $('fileCount');
  const jdTextarea = $('jdTextarea');
  const analyzeBtn = $('analyzeBtn');
  const charCount = $('charCount');
  const pipelineSection = $('pipelineSection');
  const pipelineStatusText = $('pipelineStatusText');
  const resultsSection = $('resultsSection');
  const indexBadge = $('indexBadge');
  const indexCount = $('indexCount');
  const apiKeyInput = $('apiKeyInput');
  const apiKeyBar = $('apiKeyBar');

  // ── Init ────────────────────────────────────────────────
  async function init() {
    try {
      const health = await api.health();
      indexCount.textContent = `${health.resumes_indexed} resumes`;
      updateAnalyzeBtn();
      if (health.api_key_set) {
        apiKeyBar.classList.add('hidden');
        indexBadge.className = 'badge';
      } else {
        indexBadge.className = 'badge warning';
      }
    } catch (e) {
      ui.showToast('Backend not reachable. Is the server running?', 'error');
      indexBadge.className = 'badge error';
    }
  }

  // ── API Key ─────────────────────────────────────────────
  $('saveKeyBtn').addEventListener('click', async () => {
    const key = apiKeyInput.value.trim();
    if (!key) return ui.showToast('Please enter an API key', 'warning');
    try {
      await api.setApiKey(key);
      apiKeyBar.classList.add('hidden');
      indexBadge.className = 'badge';
      ui.showToast('API key saved successfully!', 'success');
    } catch (e) {
      ui.showToast('Failed to save API key', 'error');
    }
  });

  // ── File Upload ─────────────────────────────────────────
  uploadZone.addEventListener('click', () => fileInput.click());
  uploadZone.addEventListener('dragover', e => { e.preventDefault(); uploadZone.classList.add('dragover'); });
  uploadZone.addEventListener('dragleave', () => uploadZone.classList.remove('dragover'));
  uploadZone.addEventListener('drop', e => {
    e.preventDefault();
    uploadZone.classList.remove('dragover');
    addFiles(e.dataTransfer.files);
  });
  fileInput.addEventListener('change', () => { addFiles(fileInput.files); fileInput.value = ''; });

  async function addFiles(fileListObj) {
    const newFiles = [];
    for (const file of fileListObj) {
      const ext = file.name.split('.').pop().toLowerCase();
      if (!['pdf', 'docx'].includes(ext)) {
        ui.showToast(`${file.name}: Unsupported format`, 'warning');
        continue;
      }
      newFiles.push(file);
    }
    if (newFiles.length === 0) return;

    // Show uploading state immediately
    renderUploadingList(newFiles);

    // Auto-upload immediately
    try {
      uploadBtn.disabled = true;
      uploadBtn.innerHTML = '<span class="spinner"></span> Indexing...';
      const result = await api.uploadResumes(newFiles);
      indexCount.textContent = `${result.total_in_index} resumes`;
      ui.showToast(`${result.indexed} resume(s) indexed successfully!`, 'success');
      if (result.error_details.length > 0) {
        result.error_details.forEach(e => ui.showToast(e, 'warning'));
      }
      renderIndexedList(result.results || []);
      updateAnalyzeBtn();
    } catch (e) {
      ui.showToast('Upload failed: ' + e.message, 'error');
      fileList.innerHTML = '';
    } finally {
      uploadBtn.disabled = false;
      uploadBtn.innerHTML = '⬆️ Upload More';
    }
  }

  function renderUploadingList(files) {
    uploadActions.classList.remove('hidden');
    fileCount.textContent = `Uploading ${files.length} file(s)...`;
    fileList.innerHTML = files.map(f => `
      <div class="file-item">
        <span class="file-icon">${f.name.endsWith('.pdf') ? '📕' : '📘'}</span>
        <span class="file-name">${f.name}</span>
        <span class="file-status" style="color: var(--accent-amber);">Uploading...</span>
      </div>
    `).join('');
  }

  function renderIndexedList(results) {
    if (results.length === 0) {
      fileList.innerHTML = '';
      uploadActions.classList.add('hidden');
      return;
    }
    fileCount.textContent = `${results.length} file(s) indexed`;
    fileList.innerHTML = results.map(r => `
      <div class="file-item">
        <span class="file-icon">${r.filename.endsWith('.pdf') ? '📕' : '📘'}</span>
        <span class="file-name">${r.filename}</span>
        <span class="file-status">✓ Indexed</span>
      </div>
    `).join('');
  }

  window._removeFile = (idx) => {
    selectedFiles.splice(idx, 1);
  };

  uploadBtn.addEventListener('click', () => fileInput.click());

  // ── Clear Index ─────────────────────────────────────────
  $('clearIndexBtn').addEventListener('click', async () => {
    if (!confirm('Clear all indexed resumes?')) return;
    try {
      await api.clearIndex();
      indexCount.textContent = '0 resumes';
      ui.showToast('Index cleared', 'info');
      updateAnalyzeBtn();
    } catch (e) {
      ui.showToast('Failed to clear index', 'error');
    }
  });

  // ── JD Textarea ─────────────────────────────────────────
  jdTextarea.addEventListener('input', () => {
    charCount.textContent = `${jdTextarea.value.length} chars`;
    updateAnalyzeBtn();
  });

  function updateAnalyzeBtn() {
    const count = parseInt((indexCount.textContent || '0').match(/\d+/)?.[0] || '0');
    analyzeBtn.disabled = jdTextarea.value.trim().length < 20 || count === 0;
  }

  // ── Sample JD ───────────────────────────────────────────
  $('sampleJdBtn').addEventListener('click', () => {
    jdTextarea.value = `Senior Backend Engineer

We are looking for a Senior Backend Engineer to join our platform team.

Requirements:
- 5+ years of experience in backend development
- Strong proficiency in Python, Django/Flask, and REST APIs
- Experience with PostgreSQL and Redis
- Familiarity with Docker and Kubernetes
- Experience with CI/CD pipelines (GitHub Actions, Jenkins)
- Understanding of microservices architecture

Nice to have:
- Experience with GraphQL
- Knowledge of message queues (RabbitMQ, Kafka)
- AWS or GCP cloud experience
- Open source contributions

Education: B.Tech/B.E. in Computer Science or equivalent

Red flags:
- No experience with version control
- Cannot demonstrate past project work`;
    charCount.textContent = `${jdTextarea.value.length} chars`;
    updateAnalyzeBtn();
    ui.showToast('Sample JD loaded', 'info');
  });

  // ── Analyze ─────────────────────────────────────────────
  analyzeBtn.addEventListener('click', async () => {
    const jdText = jdTextarea.value.trim();
    if (!jdText) return;

    analyzeBtn.disabled = true;
    analyzeBtn.innerHTML = '<span class="spinner"></span> Starting...';
    pipelineSection.classList.remove('hidden');
    resultsSection.classList.add('hidden');
    pipelineSection.scrollIntoView({ behavior: 'smooth', block: 'center' });

    // Reset stepper
    document.querySelectorAll('.step').forEach(s => s.classList.remove('active', 'completed', 'error'));

    try {
      const { job_id } = await api.analyzeJD(jdText);
      currentJobId = job_id;
      pipelineStatusText.textContent = 'Pipeline started...';
      monitorPipeline(job_id);
    } catch (e) {
      ui.showToast('Failed to start analysis: ' + e.message, 'error');
      analyzeBtn.disabled = false;
      analyzeBtn.innerHTML = '🚀 Analyze & Shortlist';
    }
  });

  // ── Pipeline Monitor ───────────────────────────────────
  function monitorPipeline(jobId) {
    if (sseSource) sseSource.close();

    sseSource = api.subscribeToPipeline(jobId, (event) => {
      console.log('SSE event:', event);
      switch (event.type) {
        case 'agent_start':
          ui.updatePipeline(event.data.agent, null);
          pipelineStatusText.textContent = `Running: ${event.data.name}...`;
          break;

        case 'agent_complete':
          const nextAgent = event.data.agent + 1;
          ui.updatePipeline(nextAgent > 5 ? 5 : nextAgent, null);
          break;

        case 'status':
          const fill = document.getElementById('progressBarFill');
          if (fill) fill.style.width = `${event.data.progress}%`;
          if (event.data.current_agent) {
            pipelineStatusText.textContent = event.data.current_agent;
          }
          // Check if status says completed
          if (event.data.status === 'completed') {
            if (sseSource) sseSource.close();
            ui.completePipeline();
            pipelineStatusText.textContent = '✅ Pipeline complete!';
            loadResults(jobId);
          } else if (event.data.status === 'error') {
            if (sseSource) sseSource.close();
            ui.setPipelineError();
            pipelineStatusText.textContent = '❌ Pipeline failed';
            analyzeBtn.disabled = false;
            analyzeBtn.innerHTML = '🚀 Analyze & Shortlist';
          }
          break;

        case 'pipeline_complete':
          if (sseSource) sseSource.close();
          ui.completePipeline();
          pipelineStatusText.textContent = '✅ Pipeline complete!';
          loadResults(jobId);
          break;

        case 'pipeline_error':
        case 'error':
          if (sseSource) sseSource.close();
          ui.setPipelineError();
          pipelineStatusText.textContent = '❌ Error: ' + (event.data.error || 'Unknown error');
          ui.showToast('Pipeline failed: ' + (event.data.error || ''), 'error');
          analyzeBtn.disabled = false;
          analyzeBtn.innerHTML = '🚀 Analyze & Shortlist';
          break;
      }
    });

    // Fallback: poll every 3s in case SSE events are missed
    const pollInterval = setInterval(async () => {
      try {
        const data = await api.getResults(jobId);
        if (data.status === 'completed') {
          clearInterval(pollInterval);
          if (sseSource) sseSource.close();
          ui.completePipeline();
          pipelineStatusText.textContent = '✅ Pipeline complete!';
          loadResults(jobId);
        } else if (data.status === 'error') {
          clearInterval(pollInterval);
          if (sseSource) sseSource.close();
          ui.setPipelineError();
          pipelineStatusText.textContent = '❌ Error: ' + (data.error || 'Unknown');
          analyzeBtn.disabled = false;
          analyzeBtn.innerHTML = '🚀 Analyze & Shortlist';
        }
      } catch (e) { /* ignore poll errors */ }
    }, 3000);
  }

  // ── Load Results ───────────────────────────────────────
  async function loadResults(jobId) {
    try {
      const data = await api.getResults(jobId);
      if (data.status === 'completed' && data.results) {
        const results = data.results;
        const summary = results.summary_data || {};

        resultsSection.classList.remove('hidden');
        resultsSection.classList.add('fade-in');

        ui.renderStats(summary);
        if (results.jd_parsed) ui.renderJDPreview(results.jd_parsed);
        if (summary.top_candidates) ui.renderCandidates(summary.top_candidates);
        if (results.markdown_report) {
          markdownReport = results.markdown_report;
          ui.renderReport(results.markdown_report);
        }

        resultsSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
        ui.showToast(`Analysis complete! ${summary.shortlisted_count || 0} candidate(s) shortlisted.`, 'success');
      }
    } catch (e) {
      ui.showToast('Failed to load results', 'error');
    } finally {
      analyzeBtn.disabled = false;
      analyzeBtn.innerHTML = '🚀 Analyze & Shortlist';
    }
  }

  // ── Copy Report ────────────────────────────────────────
  $('copyReportBtn').addEventListener('click', () => {
    if (markdownReport) {
      navigator.clipboard.writeText(markdownReport)
        .then(() => ui.showToast('Report copied to clipboard!', 'success'))
        .catch(() => ui.showToast('Failed to copy', 'error'));
    }
  });

  // ── Boot ───────────────────────────────────────────────
  init();
})();
