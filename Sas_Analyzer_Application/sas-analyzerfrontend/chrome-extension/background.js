// SAS Auto Analyzer - Background Service Worker
// Handles communication between content script and API

const API_BASE = "https://allyhope22-sasanalyzer.hf.space";

// Listen for tab updates (handles SPA navigation)
chrome.tabs.onUpdated.addListener((tabId, changeInfo, tab) => {
  // Only when page is fully loaded
  if (changeInfo.status === 'complete') {
    // Check if it's a SAS OnDemand page
    if (tab.url && (tab.url.includes('.sas.com') || tab.url.includes('.oda.sas.com'))) {
      console.log('SAS page detected, injecting content script...');
      
      // Inject content script
      chrome.scripting.executeScript({
        target: { tabId: tabId },
        files: ['content.js']
      }).catch(err => {
        console.log('Injection failed (might already be injected):', err);
      });
    }
  }
});

// Listen for messages from content script
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
  if (request.action === "analyzeCode") {
    analyzeSASCode(request.code)
      .then(response => sendResponse(response))
      .catch(error => sendResponse({ error: error.message }));
    return true; // Keep message channel open for async response
  }
  
  if (request.action === "getToken") {
    chrome.storage.local.get(["sasToken"], (result) => {
      sendResponse({ token: result.sasToken || null });
    });
    return true;
  }
  
  if (request.action === "setToken") {
    chrome.storage.local.set({ sasToken: request.token }, () => {
      sendResponse({ success: true });
    });
    return true;
  }
});

// Analyze SAS code
async function analyzeSASCode(code) {
  try {
    // Get token from storage
    const token = await new Promise((resolve) => {
      chrome.storage.local.get(["sasToken"], (result) => {
        resolve(result.sasToken);
      });
    });

    if (!token) {
      return {
        success: false,
        error: "No JWT token found. Please set your token in extension Options."
      };
    }

    console.log('Sending code to API:', API_BASE + '/analyze');
    
    const response = await fetch(`${API_BASE}/analyze`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "Authorization": `Bearer ${token}`
      },
      body: JSON.stringify({ sas_code: code })
    });

    console.log('API Response Status:', response.status);

    if (!response.ok) {
      let errorData;
      try {
        errorData = await response.json();
        console.error('API Error Response:', errorData);
      } catch (e) {
        errorData = { detail: response.statusText || `HTTP ${response.status}` };
      }
      
      // Extract error message safely
      let errorMsg = `HTTP ${response.status}`;
      
      if (typeof errorData === 'object' && errorData !== null) {
        errorMsg = errorData.detail || errorData.message || errorData.error || JSON.stringify(errorData);
      } else if (typeof errorData === 'string') {
        errorMsg = errorData;
      }
      
      console.error('API Error:', errorMsg);
      throw new Error(errorMsg);
    }

    const result = await response.json();
    console.log('Analysis successful:', result);
    return {
      success: true,
      data: result
    };
  } catch (error) {
    console.error("Analysis error:", error);
    console.error("Error details:", {
      message: error.message,
      stack: error.stack
    });
    return {
      success: false,
      error: error.message || 'Analysis failed'
    };
  }
}

// Check token validity on startup
chrome.runtime.onStartup.addListener(async () => {
  console.log("SAS Auto Analyzer extension started");
  
  chrome.storage.local.get(["sasToken"], async (result) => {
    if (result.sasToken) {
      try {
        const response = await fetch(`${API_BASE}/health`);
        if (response.ok) {
          console.log("Backend API is reachable");
        }
      } catch (error) {
        console.warn("Backend API not reachable:", error);
      }
    }
  });
});
