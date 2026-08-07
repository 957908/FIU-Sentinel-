import networkx as nx
import json
import logging
from typing import Dict, Any
from utils.logger import setup_logger
from graph.graph_builder import GraphBuilder

logger = setup_logger("graph_export", "graph.log")

class GraphExporter:
    """
    Exports Knowledge Graph topologies to standard formats.
    """
    def __init__(self, builder: GraphBuilder):
        self.builder = builder

    def export_gexf(self, path: str) -> None:
        """
        Generates standard Gephi GEXF file.
        Flattens multi-directed structures into standard attributes.
        """
        try:
            export_G = nx.DiGraph()
            for node, attr in self.builder.G.nodes(data=True):
                export_G.add_node(node, **{k: str(v) for k, v in attr.items()})
                
            edge_id = 0
            for u, v, data in self.builder.G.edges(data=True):
                cleaned = {k: str(v) for k, v in data.items()}
                cleaned["id"] = f"edge_{edge_id}"
                export_G.add_edge(u, v, **cleaned)
                edge_id += 1
                
            nx.write_gexf(export_G, path)
            logger.info("Graph exported to GEXF format at: %s", path)
        except Exception as e:
            logger.error("Failed to export GEXF graph: %s", str(e))

    def export_json(self, path: str) -> None:
        """
        Generates Cytoscape/D3 compatible JSON representation.
        """
        try:
            nodes = []
            for n, attr in self.builder.G.nodes(data=True):
                nodes.append({"id": n, **attr})
                
            links = []
            for u, v, data in self.builder.G.edges(data=True):
                links.append({"source": u, "target": v, **data})
                
            with open(path, "w", encoding="utf-8") as f:
                json.dump({"nodes": nodes, "links": links}, f, indent=2)
            logger.info("Graph exported to JSON format at: %s", path)
        except Exception as e:
            logger.error("Failed to export JSON graph: %s", str(e))
