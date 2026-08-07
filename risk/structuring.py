import pandas as pd
from datetime import timedelta
from typing import List, Dict, Any
from graph.graph_builder import GraphBuilder
import config

class StructuringDetector:
    """
    Detects transactional structuring: series of transactions just below
    a reporting threshold (default: $10,000) within a short window.
    Optimized with vectorized datetime conversion and sliding window.
    """
    def __init__(self, builder: GraphBuilder):
        self.builder = builder
        self.threshold = config.STRUCTURING_THRESHOLD
        self.ratio = config.STRUCTURING_RATIO
        self.window_hours = 24

    def detect(self) -> List[Dict[str, Any]]:
        detected = []
        edges_list = []
        
        # Collect raw edge properties (avoid heavy operations in loop)
        for u, v, key, data in self.builder.G.edges(data=True, keys=True):
            if data.get("type") == "TRANSFER":
                edges_list.append({
                    "from_id": u,
                    "to_id": v,
                    "txn_id": key,
                    "amount": data["amount"],
                    "timestamp": data["timestamp"]  # keep raw string first
                })
                
        if not edges_list:
            return []
            
        df = pd.DataFrame(edges_list)
        
        # Vectorized datetime conversion (blazing fast compared to loop-by-loop)
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        
        # 1. Filter globally for transactions within structuring range
        df_target = df[
            (df["amount"] >= self.threshold * self.ratio) & 
            (df["amount"] < self.threshold)
        ].copy()
        
        if df_target.empty:
            return []
            
        # 2. Sort by timestamp
        df_target = df_target.sort_values(by="timestamp")
        
        # 3. Group by sender/receiver pairs
        grouped = df_target.groupby(["from_id", "to_id"])
        
        for (from_id, to_id), group in grouped:
            if len(group) < 3:
                continue
                
            # Convert to fast native list arrays for O(N) sliding window
            times = group["timestamp"].tolist()
            amounts = group["amount"].tolist()
            tx_ids = group["txn_id"].tolist()
            
            for i in range(len(times) - 2):
                if times[i+2] - times[i] <= timedelta(hours=self.window_hours):
                    trigger_txs = []
                    j = i
                    while j < len(times) and times[j] - times[i] <= timedelta(hours=self.window_hours):
                        trigger_txs.append({
                            "from_id": from_id,
                            "to_id": to_id,
                            "txn_id": tx_ids[j],
                            "amount": amounts[j],
                            "timestamp": times[j].isoformat()
                        })
                        j += 1
                        
                    detected.append({
                        "pattern": "structuring",
                        "from_id": from_id,
                        "to_id": to_id,
                        "transactions": trigger_txs,
                        "total_amount": sum(tx["amount"] for tx in trigger_txs),
                        "risk_score": 90.0,
                        "confidence": 0.85,
                        "explanation": (
                            f"Detected {len(trigger_txs)} transfers totaling "
                            f"${sum(tx['amount'] for tx in trigger_txs):,.2f} between {from_id} and {to_id} "
                            f"inside a {self.window_hours}h window, all just below the ${self.threshold:,.2f} threshold."
                        )
                    })
                    break  # Trigger once per pair, then continue
                    
        return detected
