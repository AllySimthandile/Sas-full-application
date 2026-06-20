// Authentication JavaScript
const API_BASE = window.SAS_ANALYZER_CONFIG?.API_BASE_URL || "https://allyhope22-sasanalyzer.hf.space";
const ADMIN_EMAIL = window.SAS_ANALYZER_CONFIG?.ADMIN_EMAIL || "alpheus.mailula@umuzi.org";

// Check if already logged in
window.addEventListener('load', () => {
    const token = localStorage.getItem('sas_token');
    if (token) {
        // Redirect to dashboard if already logged in
        window.location.href = 'index.html';
    }
});

// Switch between login and register tabs
function switchTab(tab) {
    const tabs = document.querySelectorAll('.tab');
    const forms = document.querySelectorAll('.form-section');
    
    tabs.forEach(t => t.classList.remove('active'));
    forms.forEach(f => f.classList.remove('active'));
    
    if (tab === 'login') {
        tabs[0].classList.add('active');
        document.getElementById('loginForm').classList.add('active');
    } else {
        tabs[1].classList.add('active');
        document.getElementById('registerForm').classList.add('active');
    }
    
    hideMessage();
}

// Show message
function showMessage(text, type = 'success') {
    const messageEl = document.getElementById('message');
    messageEl.textContent = text;
    messageEl.className = `message ${type}`;
}

// Hide message
function hideMessage() {
    const messageEl = document.getElementById('message');
    messageEl.className = 'message';
    messageEl.textContent = '';
}

// Handle login
async function handleLogin(event) {
    event.preventDefault();
    
    const email = document.getElementById('loginEmail').value;
    const password = document.getElementById('loginPassword').value;
    const loginBtn = document.getElementById('loginBtn');
    
    // Disable button and show loading
    loginBtn.disabled = true;
    loginBtn.innerHTML = '<span class="spinner"></span> Logging in...';
    
    try {
        const response = await fetch(`${API_BASE}/auth/login`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ email, password })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            // Save token and user info
            localStorage.setItem('sas_token', data.access_token);
            localStorage.setItem('sas_user_id', data.user_id);
            localStorage.setItem('sas_username', data.username);
            localStorage.setItem('sas_email', data.email);
            
            showMessage('✅ Login successful! Redirecting...', 'success');
            
            // Redirect based on email
            setTimeout(() => {
                if (email === ADMIN_EMAIL) {
                    // Admin goes to admin dashboard
                    window.location.href = 'admin.html';
                } else {
                    // Regular users go to SAS Analyzer
                    window.location.href = 'index.html';
                }
            }, 1000);
        } else {
            showMessage(`❌ ${data.detail || 'Login failed'}`, 'error');
            loginBtn.disabled = false;
            loginBtn.innerHTML = '<i class="fas fa-sign-in-alt"></i> Login';
        }
    } catch (error) {
        console.error('Login error:', error);
        showMessage('❌ Cannot connect to server. Is the backend running?', 'error');
        loginBtn.disabled = false;
        loginBtn.innerHTML = '<i class="fas fa-sign-in-alt"></i> Login';
    }
}

// Handle registration
async function handleRegister(event) {
    event.preventDefault();
    
    const username = document.getElementById('regUsername').value;
    const email = document.getElementById('regEmail').value;
    const password = document.getElementById('regPassword').value;
    const registerBtn = document.getElementById('registerBtn');
    
    // Disable button and show loading
    registerBtn.disabled = true;
    registerBtn.innerHTML = '<span class="spinner"></span> Creating account...';
    
    try {
        const response = await fetch(`${API_BASE}/auth/register`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ email, password, username })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            // Check if admin (auto-approved)
            if (email === ADMIN_EMAIL) {
                // Admin - save and redirect to admin dashboard
                showMessage('✅ Admin account created! Please log in.', 'success');
                switchTab('login');
            } else {
                // Regular user - show pending approval message
                showMessage('✅ Account created! Waiting for admin approval...', 'success');
                
                setTimeout(() => {
                    // Show pending approval message
                    document.getElementById('authForms').style.display = 'none';
                    document.getElementById('pendingMessage').style.display = 'block';
                    document.getElementById('pendingEmail').textContent = email;
                }, 1500);
            }
        } else {
            showMessage(`❌ ${data.detail || 'Registration failed'}`, 'error');
            registerBtn.disabled = false;
            registerBtn.innerHTML = '<i class="fas fa-user-plus"></i> Create Account';
        }
    } catch (error) {
        console.error('Registration error:', error);
        showMessage('❌ Cannot connect to server.', 'error');
        registerBtn.disabled = false;
        registerBtn.innerHTML = '<i class="fas fa-user-plus"></i> Create Account';
    }
}
