// SAS Auto Analyzer - Popup Script

const API_BASE = "https://allyhope22-sasanalyzer.hf.space";
const DASHBOARD_URL = "https://sas-analyzer-frontend.vercel.app";

document.addEventListener('DOMContentLoaded', () => {
  checkConnection();
  
  document.getElementById('btnOpenOptions').addEventListener('click', () => {
    chrome.runtime.openOptionsPage();
  });
  
  document.getElementById('btnOpenDashboard').addEventListener('click', () => {
    window.open(DASHBOARD_URL, '_blank');
  });
  
  document.getElementById('btnHelp').addEventListener('click', () => {
    window.open(`${DASHBOARD_URL}/landing.html#extension`, '_blank');
  });
  
  document.getElementById('linkGuide').addEventListener('click', () => {
    window.open(`${DASHBOARD_URL}/landing.html#extension`, '_blank');
  });
});

async function checkConnection() {
  const statusEl = document.getElementById('status');
  
  try {
    const response = await fetch(`${API_BASE}/health`);
    
    if (response.ok) {
      statusEl.className = 'status connected';
      statusEl.innerHTML = '✅ Backend Connected';
    } else {
      throw new Error('Server error');
    }
  } catch (error) {
    statusEl.className = 'status disconnected';
    statusEl.innerHTML = '❌ Backend Unreachable<br><small>Check your connection</small>';
  }
}
