// SAS Auto Analyzer - Options Page Script

document.addEventListener('DOMContentLoaded', () => {
  loadToken();
  
  document.getElementById('optionsForm').addEventListener('submit', saveToken);
});

// Load saved token
function loadToken() {
  chrome.storage.local.get(["sasToken"], (result) => {
    if (result.sasToken) {
      document.getElementById('jwtToken').value = result.sasToken;
    }
  });
}

// Save token
async function saveToken(event) {
  event.preventDefault();
  
  const token = document.getElementById('jwtToken').value.trim();
  const saveBtn = document.getElementById('saveBtn');
  const saveStatus = document.getElementById('saveStatus');
  
  if (!token) {
    alert('Please enter your JWT token');
    return;
  }
  
  saveBtn.disabled = true;
  saveBtn.textContent = 'Saving...';
  
  try {
    // Save to storage
    await new Promise((resolve) => {
      chrome.storage.local.set({ sasToken: token }, resolve);
    });
    
    saveStatus.textContent = '✅ Saved!';
    saveStatus.style.color = '#2e7d32';
    
    // Clear after 2 seconds
    setTimeout(() => {
      saveStatus.textContent = '';
    }, 2000);
    
  } catch (error) {
    saveStatus.textContent = '❌ Error saving';
    saveStatus.style.color = '#c62828';
    console.error('Error saving token:', error);
  } finally {
    saveBtn.disabled = false;
    saveBtn.textContent = '💾 Save Settings';
  }
}
