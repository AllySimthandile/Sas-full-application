import requests
import os
from dotenv import load_dotenv
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not GEMINI_API_KEY:
    logger.warning("GEMINI_API_KEY not found in environment variables")

def analyze_code(code, max_retries=2):
    """
    Analyze SAS code using Gemini AI with retry logic and better error handling.
    """
    if not GEMINI_API_KEY:
        return "Error: GEMINI_API_KEY not configured. Please set it in .env file."
    
    if not code or not code.strip():
        return "Error: No code provided for analysis."
    
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={GEMINI_API_KEY}"

    prompt = f"""
You are an expert SAS programmer and code reviewer. Analyze this SAS code and provide a structured response with the following sections:

## 🔴 ERRORS & CRITICAL ISSUES
- List any syntax errors, runtime errors, or critical issues
- Explain why they are problematic

## 🟡 WARNINGS & POTENTIAL ISSUES
- List potential problems that might cause issues
- Include edge cases or data handling concerns

## 🟢 OPTIMIZATION SUGGESTIONS
- Performance improvements
- Memory efficiency tips
- Better SAS procedures or functions to use

## ✅ BEST PRACTICES
- Code style improvements
- Maintainability suggestions
- SAS programming best practices

## 📝 SUMMARY
- Brief overall assessment
- Priority actions to take

Code to analyze:
```sas
{code}
```

Provide clear, actionable feedback. Be specific and include code examples where helpful.
"""

    payload = {
        "contents": [
            {
                "parts": [{"text": prompt}]
            }
        ],
        "generationConfig": {
            "temperature": 0.3,
            "maxOutputTokens": 2048,
        }
    }

    for attempt in range(max_retries + 1):
        try:
            logger.info(f"Sending code to Gemini API (attempt {attempt + 1})")
            response = requests.post(
                url, 
                json=payload,
                timeout=30  # 30 second timeout
            )
            
            # Check for HTTP errors
            response.raise_for_status()
            
            result = response.json()
            
            # Check for API errors in response
            if "error" in result:
                error_msg = result["error"].get("message", "Unknown API error")
                logger.error(f"Gemini API error: {error_msg}")
                return f"Error from Gemini API: {error_msg}"
            
            # Extract the response text
            if "candidates" in result and len(result["candidates"]) > 0:
                analysis = result["candidates"][0]["content"]["parts"][0]["text"]
                logger.info("Successfully received analysis from Gemini")
                return analysis
            else:
                logger.warning("No candidates in Gemini response")
                return "Error: No analysis generated. Please try again."
                
        except requests.exceptions.Timeout:
            logger.error(f"Request timeout (attempt {attempt + 1})")
            if attempt == max_retries:
                return "Error: Request timed out. The code may be too long or the API is busy."
        except requests.exceptions.ConnectionError:
            logger.error(f"Connection error (attempt {attempt + 1})")
            if attempt == max_retries:
                return "Error: Cannot connect to Gemini API. Check your internet connection."
        except requests.exceptions.HTTPError as e:
            logger.error(f"HTTP error: {e}")
            if response.status_code == 401:
                return "Error: Invalid GEMINI_API_KEY. Please check your .env file."
            elif response.status_code == 429:
                return "Error: Rate limit exceeded. Please wait a moment and try again."
            elif response.status_code == 500:
                if attempt == max_retries:
                    return "Error: Gemini API server error. Please try again later."
            else:
                if attempt == max_retries:
                    return f"Error: HTTP {response.status_code} - {str(e)}"
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            if attempt == max_retries:
                return f"Error analyzing code: {str(e)}"
    
    return "Error: Failed to analyze code after multiple attempts."
