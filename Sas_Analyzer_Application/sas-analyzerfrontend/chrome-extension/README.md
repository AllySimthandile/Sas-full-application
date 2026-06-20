# SAS Auto Analyzer - Chrome Extension

## 🚀 Quick Start

This Chrome extension integrates with SAS OnDemand for Students to provide AI-powered code analysis.

### Backend: `https://allyhope22-sasanalyzer.hf.space`
### Frontend: `https://sas-analyzer-frontend.vercel.app`

---

## 📦 Installation Guide

### For Users: Install the Extension

**Step 1: Download the Extension**
1. Visit: `https://sas-analyzer-frontend.vercel.app/landing.html#extension`
2. Click the "Download Extension (ZIP)" button
3. Extract the ZIP file to a folder on your computer
4. **Remember this folder location!**

**Step 2: Load in Chrome**
1. Open Chrome
2. Go to: `chrome://extensions`
3. Turn ON **"Developer mode"** (toggle in top-right)
4. Click **"Load unpacked"**
5. Select the extracted folder (the one with `manifest.json`)
6. Click "Select Folder"

**Step 3: Configure**
1. Click the extension icon in your toolbar
2. Click **"Extension Options"**
3. Get your JWT token from: `https://sas-analyzer-frontend.vercel.app`
4. Paste the token in Options
5. Click **"Save Settings"**

**Step 4: Use**
1. Go to SAS OnDemand
2. Open the code editor
3. Look for **"🔍 SAS Analyzer ▾"** button in toolbar
4. Click it → "Analyze Code"
5. Get instant AI insights!

---

## ✨ Features

- ✅ **Automatic SAS code detection** - Button appears automatically in SAS editor
- ✅ **One-click AI analysis** - Instant code analysis with AI
- ✅ **Secure JWT authentication** - Safe token storage
- ✅ **Works exclusively with SAS OnDemand** - Optimized for `*.sas.com` domains
- ✅ **Real-time results** - Get feedback immediately
- ✅ **Lightweight** - No performance impact on Chrome
- ✅ **Smart detection** - Multiple methods to find your code

---

## 🔧 Troubleshooting

### Extension not working?
- ✅ Make sure you've set your JWT token in Options
- ✅ Check if the backend is reachable (click extension icon → should show green checkmark)
- ✅ Try reloading the extension in `chrome://extensions/`
- ✅ Restart Chrome completely

### Can't find the SAS Analyzer button?
- 🔄 The button only appears in the SAS code editor
- 🔄 Try refreshing the page (F5)
- 🔄 Check if the extension is enabled in `chrome://extensions`
- 🔄 Wait 1-2 seconds after page loads for button to appear
- 🔄 If still not visible, check for floating button in top-right corner

### Analysis failing?
- 🔐 Verify your JWT token is valid and not expired
- 🌐 Check your internet connection
- ⏳ Wait a moment and try again (backend might be starting up)
- 📞 Contact support if the issue persists

### Chrome running slow?
- This extension is optimized for performance
- It only activates on SAS websites
- No background processes running continuously
- If experiencing issues, try:
  - Updating Chrome to latest version
  - Disabling unused extensions
  - Restarting Chrome

---

## 🆘 Support

- 📖 **Setup Guide**: `https://sas-analyzer-frontend.vercel.app/landing.html#extension`
- 🌐 **Dashboard**: `https://sas-analyzer-frontend.vercel.app`
- 📧 **Admin**: `alpheus.mailula@umuzi.org`

---

## 🔒 Privacy & Security

- 🔐 JWT tokens are stored locally in your browser only
- 🔐 No SAS code is stored by the extension
- 🔐 All analysis is performed securely via HTTPS
- 🔐 Your code is sent directly to the backend AI analyzer
- 🔐 Never share your JWT token with anyone

---

## 📝 Technical Details

- **Manifest Version**: 3 (latest)
- **Permissions**: storage, activeTab
- **Content Script**: Activates on `*.sas.com` domains
- **Backend API**: `https://allyhope22-sasanalyzer.hf.space`
- **Frontend**: `https://sas-analyzer-frontend.vercel.app`
- **Performance**: Optimized with timeout protection and smart detection

---

## 🎉 Ready to Use!

Once installed, just:
1. Open SAS OnDemand
2. Write your code
3. Click **"🔍 SAS Analyzer ▾"** → **"Analyze Code"**
4. Get instant AI-powered insights!

**Happy coding!** 🚀
