/**
 * API Client — Handles all HTTP requests to the Flask backend.
 */
const API_BASE = '';

const api = {
  async health() {
    const res = await fetch(`${API_BASE}/api/health`);
    return res.json();
  },

  async setApiKey(apiKey) {
    const res = await fetch(`${API_BASE}/api/set-key`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ api_key: apiKey })
    });
    return res.json();
  },

  async uploadResumes(files) {
    const formData = new FormData();
    for (const file of files) {
      formData.append('files', file);
    }
    const res = await fetch(`${API_BASE}/api/upload-resumes`, {
      method: 'POST',
      body: formData
    });
    return res.json();
  },

  async clearIndex() {
    const res = await fetch(`${API_BASE}/api/clear-index`, { method: 'POST' });
    return res.json();
  },

  async analyzeJD(jdText) {
    const res = await fetch(`${API_BASE}/api/analyze-jd`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ jd_text: jdText })
    });
    return res.json();
  },

  subscribeToPipeline(jobId, onEvent) {
    const source = new EventSource(`${API_BASE}/api/pipeline-status/${jobId}`);
    source.onmessage = (e) => {
      try {
        const data = JSON.parse(e.data);
        onEvent(data);
      } catch (err) {
        console.error('SSE parse error:', err);
      }
    };
    source.onerror = () => {
      source.close();
      onEvent({ type: 'error', data: { error: 'Connection lost' } });
    };
    return source;
  },

  async getResults(jobId) {
    const res = await fetch(`${API_BASE}/api/results/${jobId}`);
    return res.json();
  }
};
