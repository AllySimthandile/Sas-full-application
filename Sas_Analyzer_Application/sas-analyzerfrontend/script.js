const API_BASE = window.SAS_ANALYZER_CONFIG?.API_BASE_URL || "https://allyhope22-sasanalyzer.hf.space";

// Check authentication on load
window.addEventListener('load', () => {
    const token = localStorage.getItem('sas_token');
    const username = localStorage.getItem('sas_username');
    
    if (!token) {
        // If dashboard is opened directly without auth, send user to public landing page.
        window.location.href = 'landing.html';
        return;
    }
    
    // Show username in header
    if (username) {
        const usernameDisplay = document.getElementById('usernameDisplay');
        if (usernameDisplay) {
            usernameDisplay.textContent = `👤 ${username}`;
        }
    }
    
    // Initialize app
    initializeApp();
});

function initializeApp() {
    // Get DOM elements
    const btnGetReport = document.getElementById('btnGetReport');
    const codeDisplay = document.getElementById('codeDisplay');
    const reportDisplay = document.getElementById('reportDisplay');
    const statusMessage = document.getElementById('statusMessage');
    const btnThemeToggle = document.getElementById('btnThemeToggle');
    const themeIcon = document.getElementById('themeIcon');
    const themeText = document.getElementById('themeText');

    // State variables
    let currentTheme = 'dark';

    // Theme Management
    function initializeTheme() {
        const savedTheme = localStorage.getItem('sas-analyzer-theme') || 'dark';
        setTheme(savedTheme);
    }

    function setTheme(theme) {
        currentTheme = theme;
        document.documentElement.setAttribute('data-theme', theme);
        localStorage.setItem('sas-analyzer-theme', theme);
        
        if (theme === 'dark') {
            themeIcon.className = 'fas fa-sun';
            themeText.textContent = 'Light Mode';
        } else {
            themeIcon.className = 'fas fa-moon';
            themeText.textContent = 'Dark Mode';
        }
    }

    function toggleTheme() {
        const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
        setTheme(newTheme);
    }

    // Initialize theme
    initializeTheme();

    // Extension token (JWT) — show on dashboard for easy copy into Chrome extension Options
    const extensionTokenDisplay = document.getElementById('extensionTokenDisplay');
    const btnCopyExtensionToken = document.getElementById('btnCopyExtensionToken');
    const btnToggleExtensionToken = document.getElementById('btnToggleExtensionToken');
    const extensionTokenFeedback = document.getElementById('extensionTokenFeedback');

    function refreshExtensionTokenField() {
        if (!extensionTokenDisplay) return;
        const t = localStorage.getItem('sas_token') || '';
        extensionTokenDisplay.value = t;
        extensionTokenDisplay.placeholder = t ? '' : 'No token — return to auth and log in again.';
    }

    refreshExtensionTokenField();

    if (btnToggleExtensionToken && extensionTokenDisplay) {
        btnToggleExtensionToken.addEventListener('click', () => {
            const isHidden = extensionTokenDisplay.type === 'password';
            extensionTokenDisplay.type = isHidden ? 'text' : 'password';
            btnToggleExtensionToken.textContent = isHidden ? 'Hide' : 'Show';
        });
    }

    if (btnCopyExtensionToken) {
        btnCopyExtensionToken.addEventListener('click', async () => {
            const t = localStorage.getItem('sas_token');
            if (!t) {
                if (extensionTokenFeedback) {
                    extensionTokenFeedback.style.color = '#f44336';
                    extensionTokenFeedback.textContent = 'No token found. Log in again from auth.html.';
                }
                return;
            }
            try {
                await navigator.clipboard.writeText(t);
                if (extensionTokenFeedback) {
                    extensionTokenFeedback.style.color = '#4caf50';
                    extensionTokenFeedback.textContent = 'Copied. Paste into extension Options → JWT access token → Save.';
                }
            } catch (e) {
                extensionTokenDisplay.type = 'text';
                extensionTokenDisplay.select();
                try {
                    document.execCommand('copy');
                    if (extensionTokenFeedback) {
                        extensionTokenFeedback.style.color = '#4caf50';
                        extensionTokenFeedback.textContent = 'Copied (fallback). Paste into extension Options.';
                    }
                } catch (_) {
                    if (extensionTokenFeedback) {
                        extensionTokenFeedback.style.color = '#f44336';
                        extensionTokenFeedback.textContent = 'Copy blocked. Click Show, select all, Ctrl+C.';
                    }
                }
            }
        });
    }

    // Theme toggle button
    if (btnThemeToggle) {
        btnThemeToggle.addEventListener('click', toggleTheme);
    }

    // Logout button
    const btnLogout = document.getElementById('btnLogout');
    if (btnLogout) {
        btnLogout.addEventListener('click', () => {
            // Clear all stored data
            localStorage.clear();
            sessionStorage.clear();
            
            // Redirect to login page
            window.location.href = 'auth.html';
        });
    }

    // Get Report function
    async function getReport() {
        const token = localStorage.getItem('sas_token');
        if (!token) {
            window.location.href = 'auth.html';
            return;
        }

        btnGetReport.disabled = true;
        btnGetReport.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Fetching Report...';
        statusMessage.className = 'status-message';
        statusMessage.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Retrieving your analysis report...';

        try {
            const response = await fetch(`${API_BASE}/latest`, {
                headers: {
                    'Authorization': `Bearer ${token}`
                }
            });

            if (!response.ok) {
                throw new Error('Failed to fetch report');
            }

            const data = await response.json();

            if (data.code) {
                // Display code
                const lineCount = data.code.split('\n').length;
                const charCount = data.code.length;
                codeDisplay.innerHTML = `<div class="code-content">${escapeHtml(data.code)}</div>`;
                
                statusMessage.className = 'status-message success';
                statusMessage.innerHTML = `<i class="fas fa-check-circle"></i> Code loaded: ${lineCount} lines, ${charCount.toLocaleString()} characters`;
            }

            if (data.analysis) {
                // Display analysis
                reportDisplay.innerHTML = `<div class="report-content">${formatAnalysis(data.analysis)}</div>`;
            }

            if (!data.code && !data.analysis) {
                statusMessage.className = 'status-message warning';
                statusMessage.innerHTML = '<i class="fas fa-info-circle"></i> No analysis found. Send code from SAS Studio first.';
            }

        } catch (error) {
            console.error('Error:', error);
            statusMessage.className = 'status-message error';
            statusMessage.innerHTML = `<i class="fas fa-times-circle"></i> Error: ${error.message}`;
        } finally {
            btnGetReport.disabled = false;
            btnGetReport.innerHTML = '<i class="fas fa-file-alt"></i> Get Analysis Report';
        }
    }

    // Helper functions
    function escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    function formatAnalysis(analysis) {
        // Convert newlines to <br> and preserve formatting
        return analysis.split('\n').map(line => {
            if (line.startsWith('###')) {
                return `<h3>${line.replace('###', '').trim()}</h3>`;
            } else if (line.startsWith('##')) {
                return `<h4>${line.replace('##', '').trim()}</h4>`;
            } else if (line.startsWith('-') || line.startsWith('*')) {
                return `<li>${line.substring(1).trim()}</li>`;
            } else if (line.trim() === '') {
                return '<br>';
            } else {
                return `<p>${line}</p>`;
            }
        }).join('');
    }

    // Event listeners
    if (btnGetReport) {
        btnGetReport.addEventListener('click', getReport);
    }

    // Test backend connection on load
    window.addEventListener('load', async () => {
        try {
            const response = await fetch(`${API_BASE}/health`);
            if (response.ok) {
                console.log('Backend connected successfully');
            }
        } catch (error) {
            console.error('Backend not reachable:', error);
            statusMessage.className = 'status-message error';
            statusMessage.innerHTML = '<i class="fas fa-exclamation-triangle"></i> Backend connection failed. Please try again shortly.';
        }
    });

    // === SAS Settings Modal ===
    const btnSASSettings = document.getElementById('btnSASSettings');
    const sasSettingsModal = document.getElementById('sasSettingsModal');
    const btnCloseModal = document.getElementById('btnCloseModal');
    const sasConfigForm = document.getElementById('sasConfigForm');
    const sasConfigStatus = document.getElementById('sasConfigStatus');

    // Load saved SAS config
    async function loadSASConfig() {
        try {
            const token = localStorage.getItem('sas_token');
            const response = await fetch(`${API_BASE}/sas-config`, {
                headers: { 'Authorization': `Bearer ${token}` }
            });

            if (response.ok) {
                const config = await response.json();
                if (config.configured) {
                    document.getElementById('sasEmail').value = config.email || '';
                    document.getElementById('sasRegion').value = config.region || '';
                }
            }
        } catch (error) {
            console.error('Error loading SAS config:', error);
        }
    }

    // Open modal
    if (btnSASSettings) {
        btnSASSettings.addEventListener('click', () => {
            sasSettingsModal.style.display = 'flex';
            loadSASConfig();
        });
    }

    // Close modal
    if (btnCloseModal) {
        btnCloseModal.addEventListener('click', () => {
            sasSettingsModal.style.display = 'none';
            sasConfigStatus.innerHTML = '';
        });
    }

    // Close modal on outside click
    if (sasSettingsModal) {
        sasSettingsModal.addEventListener('click', (e) => {
            if (e.target === sasSettingsModal) {
                sasSettingsModal.style.display = 'none';
                sasConfigStatus.innerHTML = '';
            }
        });
    }

    // Save SAS config
    if (sasConfigForm) {
        sasConfigForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            
            const email = document.getElementById('sasEmail').value;
            const password = document.getElementById('sasPassword').value;
            const region = document.getElementById('sasRegion').value;

            sasConfigStatus.className = 'status-message';
            sasConfigStatus.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Saving configuration...';

            try {
                const token = localStorage.getItem('sas_token');
                const response = await fetch(`${API_BASE}/sas-config`, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'Authorization': `Bearer ${token}`
                    },
                    body: JSON.stringify({ email, password, region })
                });

                const data = await response.json();

                if (response.ok) {
                    sasConfigStatus.className = 'status-message success';
                    sasConfigStatus.innerHTML = `<i class="fas fa-check-circle"></i> ${data.message}`;
                    
                    // Clear password field
                    document.getElementById('sasPassword').value = '';
                    
                    // Close modal after 2 seconds
                    setTimeout(() => {
                        sasSettingsModal.style.display = 'none';
                        sasConfigStatus.innerHTML = '';
                    }, 2000);
                } else {
                    throw new Error(data.detail || 'Failed to save configuration');
                }
            } catch (error) {
                sasConfigStatus.className = 'status-message error';
                sasConfigStatus.innerHTML = `<i class="fas fa-times-circle"></i> Error: ${error.message}`;
            }
        });
    }
} // Close initializeApp function
