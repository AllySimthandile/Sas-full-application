import requests
import os
import time
from dotenv import load_dotenv
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

load_dotenv()

# Load all LLM configurations
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
HUGGINGFACE_API_KEY = os.getenv("HUGGINGFACE_API_KEY")
USE_OLLAMA = os.getenv("USE_OLLAMA", "false").lower() == "true"
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")

# Gemini: primary + fallback model IDs
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash-exp").strip()
GEMINI_MODEL_FALLBACK = os.getenv("GEMINI_MODEL_FALLBACK", "gemini-1.5-flash-exp").strip()

logger.info(f"LLM Config loaded - Groq: {bool(GROQ_API_KEY)}, Gemini: {bool(GEMINI_API_KEY)}, Ollama: {USE_OLLAMA}")

# Determine which LLM to use (priority order)
def get_active_llm():
    """Determine which LLM service to use based on configuration"""
    if USE_OLLAMA:
        return "ollama"
    elif GEMINI_API_KEY and GEMINI_API_KEY != "your_api_key_here":
        return "gemini"
    elif GROQ_API_KEY and GROQ_API_KEY != "your_groq_key_here":
        return "groq"
    elif HUGGINGFACE_API_KEY and HUGGINGFACE_API_KEY != "your_hf_key_here":
        return "huggingface"
    else:
        return None

SAS_ANALYSIS_PROMPT = """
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

def _gemini_is_rate_limited(response, result_json):
    """Detect quota / rate limit from HTTP status or JSON error."""
    if response is not None and response.status_code == 429:
        return True
    if not result_json or "error" not in result_json:
        return False
    err = result_json["error"]
    status = (err.get("status") or "").upper()
    msg = (err.get("message") or "").lower()
    if status == "RESOURCE_EXHAUSTED":
        return True
    if "429" in msg or "quota" in msg or ("rate" in msg and "limit" in msg):
        return True
    return False


def _gemini_backoff_sleep(response, attempt):
    seconds = 8 * (2**attempt)
    try:
        ra = response.headers.get("Retry-After") if response is not None else None
        if ra is not None:
            seconds = max(seconds, int(ra))
    except (TypeError, ValueError):
        pass
    seconds = min(seconds, 120)
    logger.warning(f"Gemini: rate limited — waiting {seconds}s before retry")
    time.sleep(seconds)


def analyze_with_gemini(code, max_retries=3):
    """Analyze code using Google Gemini API (retries + model fallback)."""
    if not GEMINI_API_KEY:
        return None

    prompt = SAS_ANALYSIS_PROMPT.format(code=code)
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.3,
            "maxOutputTokens": 2048,
        },
    }

    models = []
    for m in (GEMINI_MODEL, GEMINI_MODEL_FALLBACK):
        if m and m not in models:
            models.append(m)

    last_error_message = None

    for model_id in models:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_id}:generateContent?key={GEMINI_API_KEY}"
        logger.info(f"Gemini: using model {model_id}")

        for attempt in range(max_retries + 1):
            response = None
            result = None
            try:
                logger.info(
                    f"Gemini ({model_id}): request attempt {attempt + 1}/{max_retries + 1}"
                )
                response = requests.post(url, json=payload, timeout=45)
                try:
                    result = response.json()
                except Exception:
                    result = None

                if _gemini_is_rate_limited(response, result):
                    if attempt < max_retries:
                        _gemini_backoff_sleep(response, attempt)
                        continue
                    last_error_message = (
                        "Error: Gemini rate limit exceeded (quota). "
                        "Please wait a few minutes and try again, or configure GROQ_API_KEY for automatic fallback."
                    )
                    break

                response.raise_for_status()

                if result and "error" in result:
                    error_msg = result["error"].get("message", "Unknown error")
                    logger.error(f"Gemini API error: {error_msg}")
                    last_error_message = f"Error from Gemini API: {error_msg}"
                    break

                if result and "candidates" in result and len(result["candidates"]) > 0:
                    analysis = result["candidates"][0]["content"]["parts"][0]["text"]
                    logger.info("Gemini: Successfully received analysis")
                    return analysis

                last_error_message = "Error: No analysis generated from Gemini."
                break

            except requests.exceptions.Timeout:
                logger.error(f"Gemini: Timeout (attempt {attempt + 1})")
                if attempt == max_retries:
                    last_error_message = "Error: Gemini request timed out."
            except requests.exceptions.HTTPError as e:
                logger.error(f"Gemini: HTTP error: {e}")
                if response is not None and response.status_code == 429:
                    if attempt < max_retries:
                        _gemini_backoff_sleep(response, attempt)
                        continue
                    last_error_message = (
                        "Error: Gemini rate limit exceeded (quota). "
                        "Please wait a few minutes and try again, or configure GROQ_API_KEY for automatic fallback."
                    )
                    break
                if attempt == max_retries and response is not None:
                    last_error_message = f"Error: Gemini HTTP {response.status_code}"
            except Exception as e:
                logger.error(f"Gemini: Unexpected error: {e}")
                last_error_message = f"Error: {str(e)}"
                break

        # If this model did not succeed, try the next model (fallback).
        if last_error_message and last_error_message.startswith("Error: Gemini rate limit"):
            continue

    return last_error_message or "Error: Gemini analysis failed."

def analyze_with_groq(code, max_retries=2):
    """Analyze code using Groq API (very fast, free tier)"""
    if not GROQ_API_KEY:
        return None
    
    url = "https://api.groq.com/openai/v1/chat/completions"
    
    prompt = SAS_ANALYSIS_PROMPT.format(code=code)
    
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": "llama-3.3-70b-versatile",
        "messages": [
            {"role": "system", "content": "You are an expert SAS programmer."},
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.3,
        "max_tokens": 2048
    }
    
    for attempt in range(max_retries + 1):
        try:
            logger.info(f"Groq: Sending request (attempt {attempt + 1})")
            response = requests.post(url, json=payload, headers=headers, timeout=30)
            response.raise_for_status()
            
            result = response.json()
            
            if "choices" in result and len(result["choices"]) > 0:
                analysis = result["choices"][0]["message"]["content"]
                logger.info("Groq: Successfully received analysis")
                return analysis
            else:
                if attempt == max_retries:
                    return "Error: No analysis generated from Groq."
                    
        except requests.exceptions.Timeout:
            logger.error(f"Groq: Timeout (attempt {attempt + 1})")
            if attempt == max_retries:
                return "Error: Groq request timed out."
        except requests.exceptions.HTTPError as e:
            logger.error(f"Groq: HTTP error: {e}")
            if response.status_code == 429:
                if attempt == max_retries:
                    return "Error: Groq rate limit exceeded."
            elif attempt == max_retries:
                return f"Error: Groq HTTP {response.status_code}"
        except Exception as e:
            logger.error(f"Groq: Unexpected error: {e}")
            if attempt == max_retries:
                return f"Error: {str(e)}"
    
    return None

def analyze_with_huggingface(code, max_retries=2):
    """Analyze code using HuggingFace API (free tier)"""
    if not HUGGINGFACE_API_KEY:
        return None
    
    # Using Mistral model (good for code analysis)
    url = "https://api-inference.huggingface.co/models/mistralai/Mistral-7B-Instruct-v0.3"
    
    prompt = SAS_ANALYSIS_PROMPT.format(code=code)
    
    headers = {
        "Authorization": f"Bearer {HUGGINGFACE_API_KEY}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "inputs": prompt,
        "parameters": {
            "max_new_tokens": 2048,
            "temperature": 0.3,
            "return_full_text": False
        }
    }
    
    for attempt in range(max_retries + 1):
        try:
            logger.info(f"HuggingFace: Sending request (attempt {attempt + 1})")
            response = requests.post(url, json=payload, headers=headers, timeout=60)
            response.raise_for_status()
            
            result = response.json()
            
            if isinstance(result, list) and len(result) > 0:
                analysis = result[0].get("generated_text", "")
                logger.info("HuggingFace: Successfully received analysis")
                return analysis
            else:
                if attempt == max_retries:
                    return "Error: No analysis generated from HuggingFace."
                    
        except requests.exceptions.Timeout:
            logger.error(f"HuggingFace: Timeout (attempt {attempt + 1})")
            if attempt == max_retries:
                return "Error: HuggingFace request timed out."
        except requests.exceptions.HTTPError as e:
            logger.error(f"HuggingFace: HTTP error: {e}")
            if response.status_code == 503:
                if attempt == max_retries:
                    return "Error: HuggingFace model is loading. Try again in a moment."
            elif attempt == max_retries:
                return f"Error: HuggingFace HTTP {response.status_code}"
        except Exception as e:
            logger.error(f"HuggingFace: Unexpected error: {e}")
            if attempt == max_retries:
                return f"Error: {str(e)}"
    
    return None

def analyze_with_ollama(code, max_retries=2):
    """Analyze code using local Ollama (100% free, no limits)"""
    if not USE_OLLAMA:
        return None
    
    url = f"{OLLAMA_URL}/api/generate"
    
    prompt = SAS_ANALYSIS_PROMPT.format(code=code)
    
    payload = {
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0.3,
            "num_predict": 2048
        }
    }
    
    for attempt in range(max_retries + 1):
        try:
            logger.info(f"Ollama: Sending request (attempt {attempt + 1})")
            response = requests.post(url, json=payload, timeout=120)
            response.raise_for_status()
            
            result = response.json()
            
            if "response" in result:
                analysis = result["response"]
                logger.info("Ollama: Successfully received analysis")
                return analysis
            else:
                if attempt == max_retries:
                    return "Error: No analysis generated from Ollama."
                    
        except requests.exceptions.Timeout:
            logger.error(f"Ollama: Timeout (attempt {attempt + 1})")
            if attempt == max_retries:
                return "Error: Ollama request timed out. Make sure Ollama is running."
        except requests.exceptions.ConnectionError:
            logger.error(f"Ollama: Connection error. Is Ollama running at {OLLAMA_URL}?")
            if attempt == max_retries:
                return f"Error: Cannot connect to Ollama at {OLLAMA_URL}. Run: ollama serve"
        except Exception as e:
            logger.error(f"Ollama: Unexpected error: {e}")
            if attempt == max_retries:
                return f"Error: {str(e)}"
    
    return None

def analyze_code(code):
    """
    Main function to analyze SAS code using the configured LLM.
    Automatically falls back to other LLMs if the primary one fails.
    """
    if not code or not code.strip():
        return "Error: No code provided for analysis."
    
    active_llm = get_active_llm()
    
    if not active_llm:
        return """Error: No LLM configured. Please set up at least one option in .env file:

Option 1: Groq (Recommended - Fast & Free)
- Sign up at: https://console.groq.com/
- Add to .env: GROQ_API_KEY=your_key_here

Option 2: Gemini (Google - Free tier)
- Get key from: https://makersuite.google.com/app/apikey
- Already configured in your .env

Option 3: HuggingFace (Free tier)
- Get key from: https://huggingface.co/settings/tokens
- Add to .env: HUGGINGFACE_API_KEY=your_key_here

Option 4: Ollama (100% Free, Local, No limits!)
- Download: https://ollama.ai
- Run: ollama pull llama3.2
- Set in .env: USE_OLLAMA=true"""
    
    logger.info(f"Using LLM: {active_llm}")
    
    # Try the active LLM first
    result = None
    if active_llm == "gemini":
        result = analyze_with_gemini(code)
    elif active_llm == "groq":
        result = analyze_with_groq(code)
    elif active_llm == "huggingface":
        result = analyze_with_huggingface(code)
    elif active_llm == "ollama":
        result = analyze_with_ollama(code)
    
    # If failed, try fallbacks
    if result and result.startswith("Error:"):
        logger.warning(f"{active_llm} failed, trying fallbacks...")
        
        # Try Groq
        if active_llm != "groq" and GROQ_API_KEY:
            logger.info("Trying Groq as fallback...")
            result = analyze_with_groq(code)
            if result and not result.startswith("Error:"):
                return result
        
        # Try HuggingFace
        if active_llm != "huggingface" and HUGGINGFACE_API_KEY:
            logger.info("Trying HuggingFace as fallback...")
            result = analyze_with_huggingface(code)
            if result and not result.startswith("Error:"):
                return result
        
        # Try Ollama
        if active_llm != "ollama" and USE_OLLAMA:
            logger.info("Trying Ollama as fallback...")
            result = analyze_with_ollama(code)
            if result and not result.startswith("Error:"):
                return result
    
    return result if result else "Error: All LLM services failed. Check configuration."
