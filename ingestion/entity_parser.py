import re
from typing import Dict, Any, List

class EntityParser:
    """
    Parses unstructured text fields to extract and normalize finance identifiers.
    """
    def __init__(self):
        self.email_regex = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
        self.phone_regex = re.compile(r"\b\+?[1-9]\d{1,14}\b")
        self.upi_regex = re.compile(r"\b[a-zA-Z0-9._%+-]+@[a-zA-Z]{3,}\b")
        self.card_regex = re.compile(r"\b(?:4[0-9]{12}(?:[0-9]{3})?|5[1-5][0-9]{14}|3[47][0-9]{13})\b")
        self.crypto_wallet_regex = re.compile(r"\b(0x[a-fA-F0-9]{40}|[13][a-km-zA-HJ-NP-Z1-9]{26,33}|bc1[a-z0-9]{39,59})\b")
        self.org_keywords = ["corp", "inc", "llc", "ltd", "co", "associates", "group", "ventures", "technologies"]

    def parse_memo(self, note: str) -> Dict[str, List[str]]:
        """
        Scans transaction notes and extracts normalized financial entity tokens.
        """
        extracted = {
            "email": [],
            "phone": [],
            "upi": [],
            "card": [],
            "wallet": [],
            "merchant": [],
            "org": []
        }
        
        if not note:
            return extracted

        # Regex Matches
        extracted["email"] = self.email_regex.findall(note)
        extracted["phone"] = self.phone_regex.findall(note)
        extracted["upi"] = self.upi_regex.findall(note)
        extracted["card"] = self.card_regex.findall(note)
        extracted["wallet"] = self.crypto_wallet_regex.findall(note)

        # Keyword Extraction for Merchants
        merchant_match = re.search(r"(?:merchant|store|shop|at|to)\s+([a-zA-Z0-9\s&]{3,20})", note, re.IGNORECASE)
        if merchant_match:
            merchant_name = merchant_match.group(1).strip()
            # Exclude common noise words
            if merchant_name.lower() not in ["the", "my", "your", "an", "a", "pay", "buy", "purchase", "rent", "concert", "pizza", "car wash"]:
                extracted["merchant"].append(merchant_name)

        # Keyword Extraction for Organizations
        words = note.lower().split()
        for word in words:
            clean_word = re.sub(r"[^\w]", "", word)
            if clean_word in self.org_keywords:
                # Grab surrounding phrase if organizational indicator
                match = re.search(r"\b([a-zA-Z0-9\s]{3,25})\b\s+" + clean_word, note, re.IGNORECASE)
                if match:
                    extracted["org"].append(match.group(0).strip())
                else:
                    extracted["org"].append(clean_word.upper())
                    
        return extracted
