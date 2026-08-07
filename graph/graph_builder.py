import networkx as nx
import logging
from typing import Dict, Any, List
from database.db_manager import DatabaseManager
from utils.logger import setup_logger

logger = setup_logger("graph_builder", "graph.log")

class GraphBuilder:
    """
    Constructs and updates a heterogeneous transaction NetworkX graph
    containing accounts and associated metadata (IPs, Devices, Locations, Cards, UPIs).
    """
    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager
        self.G = nx.MultiDiGraph()
        self.rebuild_graph()

    def rebuild_graph(self) -> None:
        """
        Loads all transaction and entity relationship records from SQLite to rebuild the network.
        """
        self.G.clear()
        
        # 1. Fetch transactions
        txs = self.db.fetch_all_transactions()
        for tx in txs:
            from_id = tx["from_id"]
            to_id = tx["to_acct_id"]
            
            # Nodes creation
            if not self.G.has_node(from_id):
                self.G.add_node(from_id, type="account", name=tx["from_acct_name"], risk_score=tx.get("risk_score", 0.0))
            if not self.G.has_node(to_id):
                self.G.add_node(to_id, type="account", name=tx["to_acct_name"], risk_score=0.0)
                
            # Directed Edge creation
            self.G.add_edge(
                from_id,
                to_id,
                key=tx["txn_id"],
                amount=tx["amount"],
                timestamp=tx["txn_timestamp"],
                note=tx["note"],
                channel=tx["channel"],
                type="TRANSFER"
            )

        # 2. Fetch entity connections
        conn = self.db.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT entity_id, rel_type, rel_value, confidence FROM entity_relationships")
            rows = cursor.fetchall()
            for row in rows:
                ent_id = row["entity_id"]
                rel_type = row["rel_type"]
                rel_val = row["rel_value"]
                conf = row["confidence"]
                
                # Check target property node
                if not self.G.has_node(ent_id):
                    self.G.add_node(ent_id, type="account", name=ent_id, risk_score=0.0)
                if not self.G.has_node(rel_val):
                    self.G.add_node(rel_val, type=rel_type)
                    
                # Link type normalization
                link_edge_type = f"SHARED_{rel_type.upper()}"
                if rel_type == "card":
                    link_edge_type = "OWNS_CARD"
                elif rel_type == "wallet":
                    link_edge_type = "USES_WALLET"
                
                # Add link as undirected (both directions in directed graph)
                self.G.add_edge(ent_id, rel_val, type=link_edge_type, confidence=conf)
                self.G.add_edge(rel_val, ent_id, type=link_edge_type, confidence=conf)
        except Exception as e:
            logger.error("Failed to build link relationships: %s", str(e))
        finally:
            conn.close()
        logger.info("Graph rebuilt successfully with %d nodes and %d edges.", len(self.G.nodes), len(self.G.edges))

    def detect_shared_entity_links(self) -> List[Dict[str, Any]]:
        """
        Finds all accounts connected by a shared entity (e.g. same device, IP, etc.)
        """
        detected = []
        property_nodes = [n for n, attr in self.G.nodes(data=True) if attr.get("type") in ["device", "ip", "location", "email", "phone", "wallet", "card", "upi"]]
        for prop in property_nodes:
            # Find accounts connected to this property
            neighbors = [nb for nb in self.G.neighbors(prop) if self.G.nodes[nb].get("type") == "account"]
            if len(neighbors) > 1:
                detected.append({
                    "pattern": "shared_entity",
                    "entity_type": self.G.nodes[prop].get("type"),
                    "entity_value": prop,
                    "connected_accounts": neighbors,
                    "risk_score": 65.0 if self.G.nodes[prop].get("type") in ["device", "ip", "wallet"] else 40.0,
                    "confidence": 0.95,
                    "explanation": f"Multiple accounts ({', '.join(neighbors)}) share the same {self.G.nodes[prop].get('type')}: {prop}."
                })
        return detected
