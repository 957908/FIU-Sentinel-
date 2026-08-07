import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, Any, List
from graph.graph_builder import GraphBuilder
import config

class VelocityAnalyzer:
    """
    Analyzes transaction frequencies and volume spikes over sliding time windows.
    """
    def __init__(self, builder: GraphBuilder):
        self.builder = builder
        self.window_minutes = config.VELOCITY_WINDOW_MINUTES
        self.limit = config.VELOCITY_TX_LIMIT

    def analyze_velocity(self, account_id: str) -> Dict[str, Any]:
        """
        Scans outward transfers from the target account and checks for volume/count spikes.
        """
        result = {
            "high_velocity": False,
            "tx_count": 0,
            "total_volume": 0.0,
            "explanation": ""
        }
        
        edges = []
        for u, v, key, data in self.builder.G.edges(data=True, keys=True):
            if u == account_id and data.get("type") == "TRANSFER":
                edges.append({
                    "timestamp": pd.to_datetime(data["timestamp"]),
                    "amount": data["amount"]
                })
                
        if not edges:
            return result
            
        df = pd.DataFrame(edges).sort_values(by="timestamp")
        result["tx_count"] = len(df)
        result["total_volume"] = float(df["amount"].sum())
        
        # Check sliding window limits
        for _, row in df.iterrows():
            start = row["timestamp"]
            end = start + timedelta(minutes=self.window_minutes)
            
            window_df = df[(df["timestamp"] >= start) & (df["timestamp"] <= end)]
            if len(window_df) >= self.limit:
                result["high_velocity"] = True
                result["explanation"] = (
                    f"Spike detected: {len(window_df)} outgoing transactions "
                    f"totaling ${window_df['amount'].sum():,.2f} within a {self.window_minutes}-minute window."
                )
                break
                
        return result
