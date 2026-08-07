from typing import Dict, Any
from risk.scoring import RiskScorer

class RiskAgent:
    """
    Risk Agent: Runs AML heuristics and scoring to flag potential laundering schemes.
    """
    def __init__(self, scorer: RiskScorer):
        self.scorer = scorer

    def evaluate_risk(self, account_id: str) -> Dict[str, Any]:
        scorecard = self.scorer.calculate_score(account_id)
        
        # Log alerts in database
        db = self.scorer.builder.db
        for rule in scorecard["triggered_rules"]:
            db.log_risk_alert(
                entity_id=account_id,
                rule_name=rule["rule"],
                severity=rule["severity"],
                risk_score=rule["score"],
                confidence=rule["confidence"],
                description=rule["description"]
            )
            
        return scorecard

    def get_network_alerts(self) -> Dict[str, Any]:
        return {
            "circular_flows": self.scorer.circular.detect(),
            "structuring": self.scorer.structuring.detect(),
            "hubs": self.scorer.fan.detect()
        }
