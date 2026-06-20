# SAS Auto Analyzer - Chrome Extension Installation Guide

## 📦 Quick Installation (2 Minutes)

### Step 1: Download the Extension Files

**Option A: Download from Repository**
1. Go to your Vercel deployment: `https://sas-analyzer-frontend.vercel.app`
2. Navigate to the Chrome extension folder
3. Download the entire `chrome-extension` folder as a ZIP file

**Option B: Direct Download**
- Ask your administrator for the `chrome-extension.zip` file

### Step 2: Extract the Files
1. Unzip the downloaded file to a location on your computer
2. Remember where you extracted it (you'll need this in Step 4)
3. The folder should contain these files:
   - `manifest.json`
   - `background.js`
   - `content.js`
   - `popup.html`
   - `popup.js`
   - `options.html`
   - `options.js`
   - `content.css`

### Step 3: Open Chrome Extensions Page
1. Open Google Chrome
2. Type in the address bar: `chrome://extensions`
3. Press Enter

### Step 4: Enable Developer Mode
1. Look at the top-right corner of the page
2. Find the **"Developer mode"** toggle switch
3. Turn it **ON** (click to enable)
4. Three buttons will appear at the top-left

### Step 5: Load the Extension
1. Click **"Load unpacked"** button
2. A file browser will open
3. Navigate to where you extracted the extension folder
4. **Select the entire folder** (the one containing `manifest.json`)
5. Click **"Select Folder"**

### Step 6: Verify Installation ✅
1. You should now see **"SAS Auto Analyzer"** in your extensions list
2. The extension icon should appear in your browser toolbar (top-right)
3. Make sure the "Enabled" toggle is ON

### Step 7: Configure the Extension (One-Time Setup)
1. Click the extension icon in your toolbar
2. Click **"Options"** or **"Settings"**
3. Enter your JWT access token (get this from your dashboard)
4. Click **"Save Settings"**
5. You should see "✅ Saved!" message

---

## 🎯 How to Use in SAS OnDemand

### Automatic Button Detection
When you open SAS OnDemand for Students, the extension will automatically:
1. Detect when you're on the SAS editor page
2. Add a **"🔍 SAS Analyzer ▾"** button in the toolbar
3. If no toolbar is found, it creates a floating button in the top-right corner

### Analyzing Your Code
1. **Go to SAS OnDemand**: Open your SAS project
2. **Write or paste your code**: Code as usual in the editor
3. **Click the SAS Analyzer button**: You'll see two options:
   - **Analyze Code**: Sends your code to the AI analyzer
   - **Help**: Shows setup instructions
4. **Wait for analysis**: The button will show "⏳ Analyzing..."
5. **View results**: A popup shows detailed AI analysis of your code

### Troubleshooting Button Not Appearing
If you don't see the SAS Analyzer button:
1. **Refresh the page** (F5 or Ctrl+R)
2. **Check you're on SAS OnDemand**: The extension only works on `*.sas.com` domains
3. **Verify extension is enabled**: Go to `chrome://extensions` and check it's ON
4. **Check console for errors**: Press F12, go to Console tab, look for errors

---

## ⚡ Performance Optimized

This extension is designed to:
- ✅ **Lightweight**: Minimal impact on browser performance
- ✅ **Smart detection**: Only activates on SAS websites
- ✅ **No background processes**: Runs only when needed
- ✅ **Optimized selectors**: Fast DOM element detection
- ✅ **Timeout protection**: Stops searching after 60 seconds

---

## 🔧 Troubleshooting

### Extension Not Working
1. **Check backend connection**:
   - Click extension icon
   - Should show "✅ Backend Connected"
   - If not, check your internet connection

2. **Verify token is set**:
   - Click extension icon → Options
   - Ensure JWT token is entered
   - Click "Save Settings"

3. **Reinstall extension**:
   - Go to `chrome://extensions`
   - Remove the extension
   - Follow installation steps again

### Button Appears But Analysis Fails
1. **Check your token**: Expired tokens need to be refreshed
2. **Verify internet connection**: The analyzer needs internet access
3. **Check backend status**: The Hugging Face server might be temporarily down

### Slow Performance
- The extension should not slow down Chrome
- If you experience slowdowns:
  1. Check you're using latest Chrome version
  2. Disable other extensions temporarily
  3. Restart Chrome

---

## 📝 Important Notes

- **Browser**: Works only on Google Chrome (or Chromium-based browsers)
- **Websites**: Activates on SAS OnDemand (`*.sas.com` domains)
- **Backend**: Connects to `https://allyhope22-sasanalyzer.hf.space`
- **Frontend**: Your dashboard is at `https://sas-analyzer-frontend.vercel.app`
- **Security**: Your JWT token is stored locally in the browser

---

## 🆘 Need Help?

1. Visit your dashboard: `https://sas-analyzer-frontend.vercel.app`
2. Check the landing page guide: `https://sas-analyzer-frontend.vercel.app/landing.html#extension`
3. Contact your administrator for JWT token issues

---

## 🎉 You're All Set!

Once installed and configured:
1. Open SAS OnDemand
2. Write your code
3. Click "🔍 SAS Analyzer ▾" → "Analyze Code"
4. Get instant AI-powered insights!

**Happy analyzing!** 🚀
