import json
import urllib.request
import logging
from typing import Optional
from utils.logger import setup_logger
import config

logger = setup_logger("gemini_client", "llm.log")

class GeminiClient:
    """
    Direct HTTP client for Gemini 1.5 Flash REST API to keep dependencies light.
    """
    def __init__(self, api_key: Optional[str] = config.GEMINI_API_KEY):
        self.api_key = api_key

    def generate_text(self, prompt: str, temperature: float = config.TEMPERATURE) -> Optional[str]:
        if not self.api_key:
            logger.warning("No Gemini API key supplied. Skipping REST call.")
            return None
            
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={self.api_key}"
        headers = {"Content-Type": "application/json"}
        
        body = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": temperature}
        }
        
        req = urllib.request.Request(
            url, 
            data=json.dumps(body).encode("utf-8"), 
            headers=headers, 
            method="POST"
        )
        
        try:
            with urllib.request.urlopen(req, timeout=15.0) as response:
                res_data = json.loads(response.read().decode("utf-8"))
                text = res_data["candidates"][0]["content"]["parts"][0]["text"]
                return text.strip()
        except Exception as e:
            logger.error("Gemini API REST call failed: %s", str(e))
            return None
