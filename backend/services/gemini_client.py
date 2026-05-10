"""
Gemini API Client — Wrapper around google-generativeai SDK.
Handles JSON generation, text generation, and retry logic.
"""
import json
import time
import re
import google.generativeai as genai
import config


def _ensure_configured():
    """Ensure genai is configured with the latest API key."""
    genai.configure(api_key=config.GEMINI_API_KEY)


def _get_model(system_instruction=None):
    """Create a GenerativeModel instance with optional system instruction."""
    _ensure_configured()
    return genai.GenerativeModel(
        model_name=config.GEMINI_FLASH_MODEL,
        system_instruction=system_instruction
    )


def _extract_json_from_text(text):
    """
    Attempt to extract JSON from a text response that may contain
    markdown code fences or extra preamble.
    """
    # Try to find JSON in code fences first
    patterns = [
        r'```json\s*([\s\S]*?)\s*```',
        r'```\s*([\s\S]*?)\s*```',
        r'(\{[\s\S]*\})',
        r'(\[[\s\S]*\])',
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                continue
    # Last resort: try parsing the entire text
    return json.loads(text)


def generate_json(prompt, system_prompt=None, max_retries=3):
    """
    Call Gemini to generate a JSON response.
    Uses response_mime_type='application/json' for structured output.
    Retries with exponential backoff on failure.
    
    Args:
        prompt: User prompt text
        system_prompt: System instruction for the model
        max_retries: Number of retry attempts
        
    Returns:
        dict: Parsed JSON response
    """
    model = _get_model(system_instruction=system_prompt)
    
    for attempt in range(max_retries):
        try:
            response = model.generate_content(
                prompt,
                generation_config=genai.GenerationConfig(
                    response_mime_type="application/json",
                    temperature=0.1,  # Low temp for consistent structured output
                )
            )
            
            if response.text:
                try:
                    return json.loads(response.text)
                except json.JSONDecodeError:
                    return _extract_json_from_text(response.text)
                    
        except Exception as e:
            if attempt < max_retries - 1:
                # Wait longer for rate limit errors
                if '429' in str(e):
                    wait_time = 25 + (attempt * 10)
                    print(f"[GeminiClient] Rate limited. Waiting {wait_time}s...")
                else:
                    wait_time = (2 ** attempt) + 1
                    print(f"[GeminiClient] Attempt {attempt + 1} failed: {e}. Retrying in {wait_time}s...")
                time.sleep(wait_time)
            else:
                raise Exception(f"Gemini API failed after {max_retries} attempts: {e}")
    
    raise Exception("Gemini API returned no response")


def generate_text(prompt, system_prompt=None, max_retries=3):
    """
    Call Gemini to generate a freeform text response (e.g., markdown reports).
    
    Args:
        prompt: User prompt text
        system_prompt: System instruction for the model
        max_retries: Number of retry attempts
        
    Returns:
        str: Generated text
    """
    model = _get_model(system_instruction=system_prompt)
    
    for attempt in range(max_retries):
        try:
            response = model.generate_content(
                prompt,
                generation_config=genai.GenerationConfig(
                    temperature=0.3,
                )
            )
            
            if response.text:
                return response.text
                
        except Exception as e:
            if attempt < max_retries - 1:
                if '429' in str(e):
                    wait_time = 25 + (attempt * 10)
                    print(f"[GeminiClient] Rate limited. Waiting {wait_time}s...")
                else:
                    wait_time = (2 ** attempt) + 1
                    print(f"[GeminiClient] Attempt {attempt + 1} failed: {e}. Retrying in {wait_time}s...")
                time.sleep(wait_time)
            else:
                raise Exception(f"Gemini API failed after {max_retries} attempts: {e}")
    
    raise Exception("Gemini API returned no response")
