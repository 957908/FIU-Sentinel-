import json
import urllib.request
import logging
from typing import Optional
from utils.logger import setup_logger
import config

logger = setup_logger("openai_client", "llm.log")

class OpenAIClient:
    """
    Standard REST client calling OpenAI GPT endpoints if keys are available.
    """
    def __init__(self, api_key: Optional[str] = config.OPENAI_API_KEY):
        self.api_key = api_key

    def generate_text(self, prompt: str, temperature: float = config.TEMPERATURE) -> Optional[str]:
        if not self.api_key:
            return None
            
        url = "https://api.openai.com/v1/chat/completions"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }
        
        body = {
            "model": "gpt-4o-mini",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": temperature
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
                text = res_data["choices"][0]["message"]["content"]
                return text.strip()
        except Exception as e:
            logger.error("OpenAI REST call failed: %s", str(e))
            return None
