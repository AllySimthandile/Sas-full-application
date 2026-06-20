// SAS Auto Analyzer - Content Script
// Injects SAS Analyzer button into SAS OnDemand editor

(function() {
  'use strict';
  
  let analyzerButton = null;
  let analysisMenu = null;
  let checkInterval = null;
  let lastCheckedUrl = window.location.href;

  // Aggressively check for Maximize button and create SAS button
  function checkAndCreateButton() {
    // Check if page URL changed (navigation)
    const currentUrl = window.location.href;
    if (currentUrl !== lastCheckedUrl) {
      console.log('URL changed from', lastCheckedUrl, 'to', currentUrl);
      lastCheckedUrl = currentUrl;
      // Clear old button if exists
      const oldBtn = document.getElementById('sasAnalyzerBtn');
      if (oldBtn) {
        oldBtn.remove();
        analyzerButton = null;
      }
    }
    
    // Check if button already exists in DOM
    const existingBtn = document.getElementById('sasAnalyzerBtn');
    if (existingBtn && document.body.contains(existingBtn)) {
      return; // Button exists, skip
    }
    
    // Try to create button
    createAnalyzerUI();
  }

  // Wait for SAS editor to fully load
  function waitForEditor() {
    // Check every 500ms for the first 30 seconds
    let attempts = 0;
    const maxAttempts = 60; // 30 seconds
    
    checkInterval = setInterval(() => {
      attempts++;
      checkAndCreateButton();
      
      if (attempts >= maxAttempts) {
        clearInterval(checkInterval);
        console.log('⏰ Initial check period ended');
        // Continue checking at lower frequency (every 2 seconds)
        setInterval(checkAndCreateButton, 2000);
      }
    }, 500);
  }

  // Create SAS Analyzer button
  function createAnalyzerUI() {
    // Double-check button doesn't exist
    const existingBtn = document.getElementById('sasAnalyzerBtn');
    if (existingBtn && document.body.contains(existingBtn)) {
      return;
    }
    
    // Try multiple strategies to find where to place the button
    
    // Strategy 1: Find the toolbar that contains editor buttons
    const toolbarSelectors = [
      // Common toolbar containers in SAS OnDemand
      '.toolbar',
      '.editor-toolbar',
      '[class*="toolbar"]',
      '.button-bar',
      '.menu-bar',
      // SAS-specific containers
      '[role="toolbar"]',
      '.dijitToolbar',
      // Try navigation elements
      'nav',
      '.nav-bar'
    ];
    
    let targetContainer = null;
    let placementMethod = 'append'; // 'append' or 'insertAfter'
    
    // First try to find toolbar
    for (const selector of toolbarSelectors) {
      const element = document.querySelector(selector);
      if (element) {
        targetContainer = element;
        console.log('Found toolbar using selector:', selector);
        break;
      }
    }
    
    // Strategy 2: Try to find Maximize button and get its parent container
    if (!targetContainer) {
      const maximizeButton = document.querySelector(
        '[aria-label="Maximize view"], ' +
        '[aria-label="Exit maximized view"], ' +
        '.sasMaximizeViewIcon, ' +
        '.sasNormalViewIcon'
      );
      
      if (maximizeButton) {
        const dijitContainer = maximizeButton.closest('.dijit');
        if (dijitContainer) {
          targetContainer = dijitContainer.parentNode;
          placementMethod = 'insertAfter';
          console.log('Using Maximize button parent as container');
        }
      }
    }
    
    // If no suitable location found, abort
    if (!targetContainer) {
      return;
    }
    
    // Create main button
    analyzerButton = document.createElement('button');
    analyzerButton.id = 'sasAnalyzerBtn';
    analyzerButton.innerHTML = '🔍 SAS';
    analyzerButton.style.cssText = `
      padding: 6px 12px;
      background: #1e88e5;
      color: white;
      border: none;
      border-radius: 4px;
      cursor: pointer;
      font-weight: 600;
      font-size: 12px;
      margin-left: 8px;
      position: relative;
      transition: all 0.2s;
    `;
    
    // Create dropdown container
    analysisMenu = document.createElement('div');
    analysisMenu.className = 'sas-analyzer-menu';
    analysisMenu.style.cssText = `
      display: none;
      position: absolute;
      background: white;
      border: 1px solid #ccc;
      border-radius: 4px;
      box-shadow: 0 2px 8px rgba(0,0,0,0.15);
      min-width: 180px;
      z-index: 10000;
    `;
    
    analysisMenu.innerHTML = `
      <div class="sas-analyzer-item" id="sasAnalyzeCode" style="padding: 10px 14px; cursor: pointer; border-bottom: 1px solid #eee; color: #333; font-size: 13px;">
        <i class="fas fa-chart-line" style="color: #1e88e5; margin-right: 6px;"></i>
        Analyze Code
      </div>
      <div class="sas-analyzer-item" id="sasAnalyzerHelp" style="padding: 10px 14px; cursor: pointer; color: #333; font-size: 13px;">
        <i class="fas fa-question-circle" style="color: #666; margin-right: 6px;"></i>
        Help
      </div>
    `;

    // Add hover effect
    analyzerButton.onmouseenter = () => {
      analyzerButton.style.background = '#1976d2';
    };
    analyzerButton.onmouseleave = () => {
      analyzerButton.style.background = '#1e88e5';
    };

    // Toggle menu on click
    analyzerButton.onclick = (e) => {
      e.stopPropagation();
      const isVisible = analysisMenu.style.display === 'block';
      analysisMenu.style.display = isVisible ? 'none' : 'block';
      
      if (!isVisible) {
        const rect = analyzerButton.getBoundingClientRect();
        analysisMenu.style.top = (rect.bottom + 5) + 'px';
        analysisMenu.style.left = rect.left + 'px';
      }
    };

    // Add event listeners
    analysisMenu.addEventListener('click', (e) => {
      e.stopPropagation();
      const target = e.target.closest('#sasAnalyzeCode, #sasAnalyzerHelp');
      
      if (target && target.id === 'sasAnalyzeCode') {
        analyzeCode();
        analysisMenu.style.display = 'none';
      } else if (target && target.id === 'sasAnalyzerHelp') {
        showHelp();
        analysisMenu.style.display = 'none';
      }
    });

    document.addEventListener('click', () => {
      if (analysisMenu) {
        analysisMenu.style.display = 'none';
      }
    });

    // Place button in the container
    try {
      if (placementMethod === 'append') {
        targetContainer.appendChild(analyzerButton);
      } else {
        // Insert after maximize button's parent
        const maximizeButton = document.querySelector(
          '[aria-label="Maximize view"], ' +
          '[aria-label="Exit maximized view"], ' +
          '.sasMaximizeViewIcon, ' +
          '.sasNormalViewIcon'
        );
        
        if (maximizeButton) {
          const dijitContainer = maximizeButton.closest('.dijit');
          if (dijitContainer && dijitContainer.parentNode) {
            dijitContainer.parentNode.insertBefore(analyzerButton, dijitContainer.nextSibling);
          } else {
            targetContainer.appendChild(analyzerButton);
          }
        } else {
          targetContainer.appendChild(analyzerButton);
        }
      }
      
      document.body.appendChild(analysisMenu);
      console.log('✅ Button successfully placed in toolbar');
    } catch (error) {
      console.error('Failed to place button:', error);
    }
  }

  // Create floating button (fallback)
  function createFloatingButton() {
    // Check if button already exists
    if (document.getElementById('sasAnalyzerBtn')) {
      return;
    }
    
    analyzerButton = document.createElement('button');
    analyzerButton.id = 'sasAnalyzerBtn';
    analyzerButton.innerHTML = '🔍 SAS';
    analyzerButton.style.cssText = `
      position: fixed;
      bottom: 30px;
      right: 20px;
      padding: 10px 16px;
      background: #1e88e5;
      color: white;
      border: none;
      border-radius: 6px;
      cursor: pointer;
      font-weight: 600;
      font-size: 13px;
      z-index: 999999;
      box-shadow: 0 2px 8px rgba(0,0,0,0.25);
      transition: all 0.2s ease;
      opacity: 0.95;
    `;
    
    // Create dropdown menu for floating button
    analysisMenu = document.createElement('div');
    analysisMenu.className = 'sas-analyzer-menu';
    analysisMenu.style.cssText = `
      display: none;
      position: fixed;
      bottom: 75px;
      right: 20px;
      background: white;
      border: 1px solid #ccc;
      border-radius: 6px;
      box-shadow: 0 4px 12px rgba(0,0,0,0.2);
      min-width: 180px;
      z-index: 1000000;
      overflow: hidden;
    `;
    
    analysisMenu.innerHTML = `
      <div class="sas-analyzer-item" id="sasAnalyzeCode" style="padding: 10px 14px; cursor: pointer; border-bottom: 1px solid #eee; color: #333; font-size: 13px;">
        <i class="fas fa-chart-line" style="color: #1e88e5; margin-right: 6px;"></i>
        Analyze Code
      </div>
      <div class="sas-analyzer-item" id="sasAnalyzerHelp" style="padding: 10px 14px; cursor: pointer; color: #333; font-size: 13px;">
        <i class="fas fa-question-circle" style="color: #666; margin-right: 6px;"></i>
        Help
      </div>
    `;

    // Add hover effects
    analyzerButton.onmouseenter = () => {
      analyzerButton.style.background = '#1976d2';
      analyzerButton.style.opacity = '1';
      analyzerButton.style.transform = 'translateY(-2px)';
    };
    analyzerButton.onmouseleave = () => {
      analyzerButton.style.background = '#1e88e5';
      analyzerButton.style.opacity = '0.95';
      analyzerButton.style.transform = 'translateY(0)';
    };

    // Toggle menu on click
    analyzerButton.onclick = (e) => {
      e.stopPropagation();
      const isVisible = analysisMenu.style.display === 'block';
      analysisMenu.style.display = isVisible ? 'none' : 'block';
    };

    // Add event listeners using event delegation
    analysisMenu.addEventListener('click', (e) => {
      e.stopPropagation();
      const target = e.target.closest('#sasAnalyzeCode, #sasAnalyzerHelp');
      
      if (target && target.id === 'sasAnalyzeCode') {
        analyzeCode();
        analysisMenu.style.display = 'none';
      } else if (target && target.id === 'sasAnalyzerHelp') {
        showHelp();
        analysisMenu.style.display = 'none';
      }
    });

    // Close menu when clicking outside
    document.addEventListener('click', () => {
      if (analysisMenu) {
        analysisMenu.style.display = 'none';
      }
    });

    document.body.appendChild(analyzerButton);
    document.body.appendChild(analysisMenu);
    console.log('SAS Auto Analyzer floating button created');
  }

  // Analyze code function
  async function analyzeCode() {
    console.log('=== SAS Code Analysis Started ===');
    
    // Try multiple methods to get code from editor
    let code = '';
    
    // Method 1: Try to find the actual code editor (SAS OnDemand uses CodeMirror or similar)
    const codeLines = [];
    const codeEditor = document.querySelector('.CodeMirror, .ace_editor, [class*="editor"], .monaco-editor');
    
    if (codeEditor) {
      console.log('Found code editor element');
      // Try to get code from lines
      const lines = codeEditor.querySelectorAll('.CodeMirror-line, .ace_line, .view-line');
      if (lines.length > 0) {
        lines.forEach(line => {
          const text = line.innerText || line.textContent;
          codeLines.push(text);
        });
        code = codeLines.join('\n');
        console.log('Code extracted from editor lines:', code.length, 'characters');
      }
    }
    
    // Method 2: Try textarea (fallback)
    if (!code || code.trim().length < 50) {
      const textareas = document.querySelectorAll('textarea');
      for (let textarea of textareas) {
        const val = textarea.value.trim();
        if (val && val.length > 50 && !val.includes('This program will not run properly')) {
          code = val;
          console.log('Code found in textarea:', code.length, 'characters');
          break;
        }
      }
    }
    
    // Method 3: Try contenteditable divs (fallback)
    if (!code || code.trim().length < 50) {
      const editableDivs = document.querySelectorAll('div[contenteditable="true"]');
      for (let div of editableDivs) {
        const text = (div.innerText || div.textContent || '').trim();
        if (text.length > 50 && !text.includes('This program will not run properly')) {
          code = text;
          console.log('Code found in contenteditable:', code.length, 'characters');
          break;
        }
      }
    }
    
    // Method 4: Look for any element with substantial code
    if (!code || code.trim().length < 50) {
      const allElements = document.querySelectorAll('div, pre, span');
      for (let el of allElements) {
        const text = (el.innerText || el.textContent || '').trim();
        // Check if it looks like SAS code (contains proc, data, run, etc.)
        if (text.length > 100 && 
            (text.toLowerCase().includes('proc ') || 
             text.toLowerCase().includes('data ') ||
             text.toLowerCase().includes('run;') ||
             text.toLowerCase().includes('set ')) &&
            !text.includes('This program will not run properly')) {
          code = text;
          console.log('Code found in general element:', code.length, 'characters');
          break;
        }
      }
    }
    
    // Method 5: Prompt user to paste code (last resort)
    if (!code || code.trim().length < 50) {
      console.log('No substantial code found, prompting user...');
      const userCode = prompt('Please paste your SAS code below:');
      if (!userCode) {
        console.log('User cancelled prompt');
        return;
      }
      code = userCode;
      console.log('Code provided via prompt:', code.length, 'characters');
    }

    if (!code.trim()) {
      console.log('No code to analyze');
      alert('No code to analyze. Please write or paste some SAS code first.');
      return;
    }
    
    console.log('=== Final Code Summary ===');
    console.log('Total characters:', code.length);
    console.log('First 200 chars:', code.substring(0, 200));
    console.log('Last 100 chars:', code.substring(Math.max(0, code.length - 100)));

    // Show loading
    if (analyzerButton) {
      analyzerButton.innerHTML = '⏳ Analyzing...';
      analyzerButton.disabled = true;
      analyzerButton.style.opacity = '0.6';
    }

    try {
      console.log('Sending to background script...');
      // Send to background script
      chrome.runtime.sendMessage(
        { action: 'analyzeCode', code: code },
        async (response) => {
          console.log('=== Received response from background ===');
          console.log('Response:', response);
          
          if (analyzerButton) {
            analyzerButton.innerHTML = '🔍 SAS Analyzer ▾';
            analyzerButton.disabled = false;
            analyzerButton.style.opacity = '1';
          }

          if (response && response.success) {
            console.log('Analysis successful!');
            showAnalysisResults(response.data);
          } else {
            console.error('Analysis failed:', response);
            // Handle error properly - extract error message
            let errorMsg = 'Unknown error';
            
            if (response.error) {
              // If error is an object
              if (typeof response.error === 'object') {
                errorMsg = response.error.message || 
                          response.error.detail || 
                          response.error.error || 
                          JSON.stringify(response.error);
              } else {
                errorMsg = response.error;
              }
            }
            
            alert('Analysis failed: ' + errorMsg);
          }
        }
      );
    } catch (error) {
      console.error('Error sending code for analysis:', error);
      if (analyzerButton) {
        analyzerButton.innerHTML = '🔍 SAS Analyzer ▾';
        analyzerButton.disabled = false;
        analyzerButton.style.opacity = '1';
      }
      alert('Error: Could not connect to analysis service. Please try again.');
    }
  }

  // Show analysis results
  function showAnalysisResults(data) {
    // Create results modal or panel
    const modal = document.createElement('div');
    modal.style.cssText = `
      position: fixed;
      top: 0;
      left: 0;
      width: 100%;
      height: 100%;
      background: rgba(0,0,0,0.8);
      z-index: 1000000;
      display: flex;
      align-items: center;
      justify-content: center;
    `;

    const content = document.createElement('div');
    content.style.cssText = `
      background: white;
      color: #333;
      padding: 30px;
      border-radius: 8px;
      max-width: 800px;
      max-height: 80vh;
      overflow-y: auto;
      width: 90%;
    `;

    content.innerHTML = `
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px;">
        <h2 style="color: #1e88e5; margin: 0;">SAS Code Analysis</h2>
        <button id="closeResults" style="background: none; border: none; font-size: 24px; cursor: pointer;">&times;</button>
      </div>
      <div style="line-height: 1.8;">
        ${data.analysis || data.message || 'Analysis complete'}
      </div>
    `;

    modal.appendChild(content);
    document.body.appendChild(modal);

    // Close button
    document.getElementById('closeResults').onclick = () => {
      document.body.removeChild(modal);
    };

    modal.onclick = (e) => {
      if (e.target === modal) {
        document.body.removeChild(modal);
      }
    };
  }

  // Show help
  function showHelp() {
    alert(
      'SAS Auto Analyzer Help\n\n' +
      '1. Write your SAS code in the editor\n' +
      '2. Click "SAS Analyzer" → "Analyze Code"\n' +
      '3. Wait for AI analysis results\n\n' +
      'Setup:\n' +
      '• Click extension icon → Options\n' +
      '• Paste your JWT access token\n' +
      '• Save and start analyzing!\n\n' +
      'For more help, visit the dashboard.'
    );
  }

  // Initialize when page loads
  if (document.readyState === 'complete') {
    waitForEditor();
  } else {
    window.addEventListener('load', waitForEditor);
  }

})();
