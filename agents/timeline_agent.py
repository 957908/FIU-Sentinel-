from typing import List, Dict, Any
from database.db_manager import DatabaseManager

class TimelineAgent:
    """
    Timeline Agent: Builds chronologically ordered ledger logs of node activities.
    """
    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager

    def build_timeline(self, account_id: str) -> List[Dict[str, Any]]:
        all_txs = self.db.fetch_all_transactions()
        related = []
        for tx in all_txs:
            if tx["from_id"] == account_id or tx["to_acct_id"] == account_id:
                related.append({
                    "txn_id": tx["txn_id"],
                    "from": tx["from_id"],
                    "to": tx["to_acct_id"],
                    "amount": tx["amount"],
                    "timestamp": tx["txn_timestamp"],
                    "direction": "OUT" if tx["from_id"] == account_id else "IN",
                    "note": tx["note"]
                })
        related.sort(key=lambda x: x["timestamp"])
        return related
