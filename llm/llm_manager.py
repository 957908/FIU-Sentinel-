import logging
from typing import Optional, Dict, Any, List
from llm.gemini_client import GeminiClient
from llm.openai_client import OpenAIClient
from llm.rule_engine import LocalRuleEngine
from utils.logger import setup_logger

logger = setup_logger("llm_manager", "llm.log")

class LLMManager:
    """
    Manages API keys and coordinates active LLM wrappers.
    Provides automatic fallback to LocalRuleEngine if no API keys are configured.
    """
    def __init__(self):
        self.gemini = GeminiClient()
        self.openai = OpenAIClient()
        self.local_rules = LocalRuleEngine()

    def generate_response(self, prompt: str, temperature: float = 0.2) -> str:
        """
        Attempts execution using Gemini, falling back to OpenAI, and finally logs a local fallback warning.
        """
        # Try Gemini
        if self.gemini.api_key:
            res = self.gemini.generate_text(prompt, temperature)
            if res:
                return res
                
        # Try OpenAI
        if self.openai.api_key:
            res = self.openai.generate_text(prompt, temperature)
            if res:
                return res

        logger.warning("No LLM API keys found or connections failed. Execution operating in local heuristics mode.")
        return ""

    def enrich_entity_profile(self, name: str, memo_notes: List[str]) -> Dict[str, Any]:
        """
        Uses LLM parsing to categorize entity profiles, falling back to local heuristics.
        """
        if not self.gemini.api_key and not self.openai.api_key:
            return self.local_rules.enrich_entity_heuristics(name, memo_notes)
            
        prompt = f"""
        Categorize the entity '{name}' based on the historical transaction notes:
        {", ".join(memo_notes)}

        Format the output strictly as a JSON object containing keys:
        - "category": (str describing the core activity)
        - "risk_indicators": (list of potential warning strings)
        - "manual_audit_required": (boolean)
        """
        res = self.generate_response(prompt)
        if res:
            try:
                # Extract JSON block
                import re
                json_match = re.search(r"\{.*\}", res, re.DOTALL)
                if json_match:
                    return json.loads(json_match.group(0))
            except Exception:
                pass
                
        return self.local_rules.enrich_entity_heuristics(name, memo_notes)
