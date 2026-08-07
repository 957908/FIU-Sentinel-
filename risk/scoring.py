import numpy as np
from typing import Dict, Any, List
from graph.graph_builder import GraphBuilder
from risk.structuring import StructuringDetector
from risk.circular_flow import CircularFlowDetector
from risk.fan_in_out import FanInOutDetector
from risk.centrality import CentralityAnalyzer
from risk.velocity import VelocityAnalyzer
import config

class RiskScorer:
    """
    Orchestrates structuring, loops, hubs, centrality, and velocity checks
    to compute a unified risk scorecard with confidence metrics.
    """
    def __init__(self, builder: GraphBuilder):
        self.builder = builder
        self.structuring = StructuringDetector(builder)
        self.circular = CircularFlowDetector(builder)
        self.fan = FanInOutDetector(builder)
        self.centrality = CentralityAnalyzer(builder)
        self.velocity = VelocityAnalyzer(builder)

    def calculate_score(self, account_id: str) -> Dict[str, Any]:
        """
        Gathers risk signals and constructs a composite scorecard.
        """
        scorecard = {
            "account_id": account_id,
            "risk_score": 0.0,
            "confidence": 1.0,
            "triggered_rules": []
        }
        
        if not self.builder.G.has_node(account_id):
            return scorecard

        triggered = []
        max_risk = 0.0

        # 1. Circular money loops
        circs = self.circular.detect()
        for c in circs:
            if account_id in c["path"]:
                triggered.append({
                    "rule": "CIRCULAR_MONEY_FLOW",
                    "severity": "HIGH",
                    "score": c["risk_score"],
                    "confidence": c["confidence"],
                    "description": "Account is involved in a cyclic transactional loop."
                })
                max_risk = max(max_risk, c["risk_score"])

        # 2. Structuring splits
        structs = self.structuring.detect()
        for s in structs:
            if account_id in [s["from_id"], s["to_id"]]:
                triggered.append({
                    "rule": "TRANSACTION_STRUCTURING",
                    "severity": "CRITICAL",
                    "score": s["risk_score"],
                    "confidence": s["confidence"],
                    "description": s["explanation"]
                })
                max_risk = max(max_risk, s["risk_score"])

        # 3. Fan-in / Fan-out hubs
        fans = self.fan.detect()
        for f in fans:
            if f.get("account_id") == account_id:
                rule_name = "FAN_IN_AGGREGATION" if f["pattern"] == "fan_in" else "FAN_OUT_DISTRIBUTION"
                triggered.append({
                    "rule": rule_name,
                    "severity": "MEDIUM",
                    "score": f["risk_score"],
                    "confidence": f["confidence"],
                    "description": f["explanation"]
                })
                max_risk = max(max_risk, f["risk_score"])

        # 4. Centrality prominence
        cent = self.centrality.analyze_node_centrality(account_id)
        if cent["is_central"]:
            triggered.append({
                "rule": "HIGH_PAGERANK_CENTRALITY",
                "severity": "MEDIUM",
                "score": 55.0,
                "confidence": 0.90,
                "description": cent["explanation"]
            })
            max_risk = max(max_risk, 55.0)

        # 5. Velocity spikes
        vel = self.velocity.analyze_velocity(account_id)
        if vel["high_velocity"]:
            triggered.append({
                "rule": "HIGH_TRANSACTION_VELOCITY",
                "severity": "MEDIUM",
                "score": 60.0,
                "confidence": 0.85,
                "description": vel["explanation"]
            })
            max_risk = max(max_risk, 60.0)

        # 6. Shared IPs, devices, or cards
        if self.builder.G.has_node(account_id):
            for neighbor in list(self.builder.G.neighbors(account_id)):
                ntype = self.builder.G.nodes[neighbor].get("type")
                if ntype in ["ip", "device", "wallet", "card"]:
                    # Check if other accounts share this
                    shared_accts = [nb for nb in self.builder.G.neighbors(neighbor) if nb != account_id and self.builder.G.nodes[nb].get("type") == "account"]
                    if shared_accts:
                        triggered.append({
                            "rule": f"SHARED_{ntype.upper()}_LINK",
                            "severity": "MEDIUM" if ntype in ["device", "ip", "wallet"] else "LOW",
                            "score": 65.0 if ntype in ["device", "ip", "wallet"] else 40.0,
                            "confidence": 0.95,
                            "description": f"Account shares a {ntype} ({neighbor}) with accounts: {', '.join(shared_accts)}."
                        })
                        max_risk = max(max_risk, 65.0 if ntype in ["device", "ip", "wallet"] else 40.0)

        # Calculate composite risk score and average confidence
        if triggered:
            # We take the maximum risk score triggered, and add a small fractional contribution from other triggers
            additional_risk = sum(t["score"] * 0.05 for t in triggered)
            composite_score = min(max_risk + additional_risk, 100.0)
            avg_confidence = float(np.mean([t["confidence"] for t in triggered]))
        else:
            composite_score = 0.0
            avg_confidence = 1.0
            
        scorecard["risk_score"] = float(composite_score)
        scorecard["confidence"] = avg_confidence
        scorecard["triggered_rules"] = triggered
        return scorecard

    def persist_scores_to_db(self) -> None:
        """
        Optimized database persistence that runs global scanners ONCE
        and updates all entities in SQLite in a single transaction O(V) time.
        """
        # Find all account nodes
        accounts = [n for n, attr in self.builder.G.nodes(data=True) if attr.get("type") == "account"]
        if not accounts:
            return
            
        # Build trigger mapping
        triggers_map = {acct: [] for acct in accounts}
        max_risk_map = {acct: 0.0 for acct in accounts}
        
        # Run global risk detectors once
        structs = self.structuring.detect()
        circs = self.circular.detect()
        fans = self.fan.detect()
        shared = self.builder.detect_shared_entity_links()
        
        # Process Circular Flow alerts
        for c in circs:
            for node in c["path"]:
                if node in triggers_map:
                    triggers_map[node].append({
                        "rule": "CIRCULAR_MONEY_FLOW",
                        "severity": "HIGH",
                        "score": c["risk_score"],
                        "confidence": c["confidence"],
                        "description": f"Account is involved in a cyclic transactional loop of {c['hops']} hops."
                    })
                    max_risk_map[node] = max(max_risk_map[node], c["risk_score"])
                    
        # Process Structuring alerts
        for s in structs:
            for node in [s["from_id"], s["to_id"]]:
                if node in triggers_map:
                    triggers_map[node].append({
                        "rule": "TRANSACTION_STRUCTURING",
                        "severity": "CRITICAL",
                        "score": s["risk_score"],
                        "confidence": s["confidence"],
                        "description": s["explanation"]
                    })
                    max_risk_map[node] = max(max_risk_map[node], s["risk_score"])
                    
        # Process Fan-In/Out hubs
        for f in fans:
            node = f.get("account_id")
            if node in triggers_map:
                rule_name = "FAN_IN_AGGREGATION" if f["pattern"] == "fan_in" else "FAN_OUT_DISTRIBUTION"
                triggers_map[node].append({
                    "rule": rule_name,
                    "severity": "MEDIUM",
                    "score": f["risk_score"],
                    "confidence": f["confidence"],
                    "description": f["explanation"]
                })
                max_risk_map[node] = max(max_risk_map[node], f["risk_score"])
                
        # Process Shared entities
        for sh in shared:
            for node in sh["connected_accounts"]:
                if node in triggers_map:
                    severity = "MEDIUM" if sh["entity_type"] in ["device", "ip", "wallet"] else "LOW"
                    score = 65.0 if sh["entity_type"] in ["device", "ip", "wallet"] else 40.0
                    triggers_map[node].append({
                        "rule": f"SHARED_{sh['entity_type'].upper()}_LINK",
                        "severity": severity,
                        "score": score,
                        "confidence": sh["confidence"],
                        "description": sh["explanation"]
                    })
                    max_risk_map[node] = max(max_risk_map[node], score)
                    
        # Process Degree Centralities
        try:
            tx_sub = nx.DiGraph()
            for u, v, key, data in self.builder.G.edges(data=True, keys=True):
                if data.get("type") == "TRANSFER":
                    tx_sub.add_edge(u, v)
            if len(tx_sub.nodes) > 1:
                deg_cent = nx.degree_centrality(tx_sub)
                for node in tx_sub.nodes:
                    if node in triggers_map and deg_cent.get(node, 0.0) > 0.1:
                        triggers_map[node].append({
                            "rule": "HIGH_TOPOLOGICAL_CENTRALITY",
                            "severity": "LOW",
                            "score": 45.0,
                            "confidence": 0.90,
                            "description": f"Account is highly central with degree centrality index: {deg_cent[node]:.3f}."
                        })
                        max_risk_map[node] = max(max_risk_map[node], 45.0)
        except Exception:
            pass

        # Write to SQLite in a single transaction
        conn = self.builder.db.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("BEGIN TRANSACTION;")
            
            # Clear previous alerts
            cursor.execute("DELETE FROM risk_alerts;")
            
            from datetime import datetime
            now_str = datetime.now().isoformat()
            
            import numpy as np
            for acct in accounts:
                triggered = triggers_map[acct]
                max_risk = max_risk_map[acct]
                
                if triggered:
                    additional_risk = sum(t["score"] * 0.05 for t in triggered)
                    composite_score = min(max_risk + additional_risk, 100.0)
                    avg_confidence = float(np.mean([t["confidence"] for t in triggered]))
                else:
                    composite_score = 0.0
                    avg_confidence = 1.0
                    
                # 1. Update entities table
                cursor.execute(
                    "UPDATE entities SET risk_score = ?, confidence_score = ?, updated_at = ? WHERE entity_id = ?;",
                    (composite_score, avg_confidence, now_str, acct)
                )
                
                # 2. Insert rule triggers into risk_alerts
                for trigger in triggered:
                    cursor.execute(
                        """
                        INSERT INTO risk_alerts (entity_id, rule_name, severity, risk_score, confidence, description, detected_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?);
                        """,
                        (
                            acct,
                            trigger["rule"],
                            trigger["severity"],
                            trigger["score"],
                            trigger["confidence"],
                            trigger["description"],
                            now_str
                        )
                    )
            
            cursor.execute("COMMIT;")
        except Exception as e:
            cursor.execute("ROLLBACK;")
            raise e
        finally:
            conn.close()
