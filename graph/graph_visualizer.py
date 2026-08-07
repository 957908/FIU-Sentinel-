import networkx as nx
import matplotlib.pyplot as plt
import io
from typing import Dict, Any, List
from graph.graph_builder import GraphBuilder

class GraphVisualizer:
    """
    Computes visual structures and sub-graphs for investigator dashboard.
    """
    def __init__(self, builder: GraphBuilder):
        self.builder = builder

    def get_subgraph_data(self, focus_nodes: List[str]) -> Dict[str, Any]:
        """
        Retrieves nodes and edges directly connected to specified focus nodes.
        """
        nodes_set = set(focus_nodes)
        for node in focus_nodes:
            if self.builder.G.has_node(node):
                nodes_set.update(self.builder.G.neighbors(node))
                
        sub = self.builder.G.subgraph(nodes_set)
        
        nodes_list = []
        for n, attr in sub.nodes(data=True):
            nodes_list.append({
                "id": n, 
                "label": attr.get("name", n), 
                "type": attr.get("type", "account"),
                "risk_score": attr.get("risk_score", 0.0)
            })
            
        edges_list = []
        for u, v, data in sub.edges(data=True):
            edges_list.append({
                "source": u,
                "target": v,
                "type": data.get("type"),
                "amount": data.get("amount", 0.0),
                "label": data.get("note", "")
            })
            
        return {"nodes": nodes_list, "edges": edges_list}

    def render_subgraph_to_pyplot(self, focus_nodes: List[str], facecolor: str = "#0E1117") -> plt.Figure:
        """
        Renders sub-graph plot using custom Matplotlib colors and legend.
        """
        nodes_set = set(focus_nodes)
        for node in focus_nodes:
            if self.builder.G.has_node(node):
                nodes_set.update(self.builder.G.neighbors(node))
                
        fig, ax = plt.subplots(figsize=(10, 6))
        fig.patch.set_facecolor(facecolor)
        ax.set_facecolor(facecolor)
        
        if nodes_set:
            sub = self.builder.G.subgraph(nodes_set)
            pos = nx.spring_layout(sub, k=0.5, seed=42)
            
            node_colors = []
            for n in sub.nodes:
                ntype = self.builder.G.nodes[n].get("type", "account")
                if ntype == "account":
                    node_colors.append("#58A6FF") # Blue
                elif ntype == "ip":
                    node_colors.append("#39D353") # Green
                elif ntype == "device":
                    node_colors.append("#FFD60A") # Yellow
                else:
                    node_colors.append("#FF7B72") # Light Red
                    
            nx.draw(
                sub, pos, ax=ax,
                with_labels=True,
                node_color=node_colors,
                node_size=700,
                font_size=8,
                font_weight="bold",
                edge_color="#30363D",
                width=1.5,
                arrowsize=12
            )
            ax.set_title("Compliance Sub-Graph Topology Viewer", color="white", fontsize=12)
        else:
            ax.text(0.5, 0.5, "Nodes not found in active graph network.", color="white", ha="center", va="center")
            
        ax.axis("off")
        return fig

    def render_subgraph_to_vis(self, focus_nodes: List[str]) -> str:
        """
        Renders sub-graph plot as an interactive vis.js HTML string.
        """
        G = self.builder.G
        nodes_set = set()
        for node in focus_nodes:
            if G.has_node(node):
                nodes_set.add(node)
                nodes_set.update(G.neighbors(node))
                # Support incoming neighbors too
                for u, v in G.in_edges(node):
                    nodes_set.add(u)
                    
        if not nodes_set:
            return """
            <html><body style="background-color:#0b0f19; color:white; font-family:sans-serif; text-align:center; padding:100px;">
            <h3>Nodes not found in active graph network.</h3>
            </body></html>
            """
            
        sub = G.subgraph(nodes_set)
        
        # Build node objects for vis.js
        vis_nodes = []
        for node in sub.nodes:
            attr = G.nodes[node]
            ntype = attr.get("type", "account")
            label = node
            
            # Colors based on type & risk
            if ntype == "account":
                score = attr.get("risk_score", 0.0)
                if score >= 70.0:
                    color = {"background": "#F85149", "border": "#FF7B72", "highlight": {"background": "#FF7B72", "border": "#FF9E64"}}
                elif score >= 40.0:
                    color = {"background": "#FF9E64", "border": "#FFAE74", "highlight": {"background": "#FFAE74", "border": "#FFC084"}}
                else:
                    color = {"background": "#39D353", "border": "#56E373", "highlight": {"background": "#56E373", "border": "#75F090"}}
                
                size = 28 if node in focus_nodes else 20
                shape = "dot"
                title = f"<b>Account:</b> {node}<br/><b>Risk Score:</b> {score:.1f}/100"
            else:
                color = {"background": "#1F6FEB", "border": "#58A6FF", "highlight": {"background": "#58A6FF", "border": "#79C0FF"}}
                size = 15
                
                if ntype == "device":
                    shape = "triangle"
                    label = f"Device\n{node}"
                elif ntype == "ip":
                    shape = "diamond"
                    label = f"IP\n{node}"
                elif ntype == "wallet":
                    shape = "star"
                    label = f"Wallet\n{node}"
                elif ntype == "card":
                    shape = "hexagon"
                    label = f"Card\n{node}"
                else:
                    shape = "square"
                    label = f"Link\n{node}"
                title = f"<b>Linked Attribute:</b> {node}<br/><b>Type:</b> {ntype.upper()}"
                
            vis_nodes.append({
                "id": node,
                "label": label,
                "shape": shape,
                "size": size,
                "color": color,
                "title": title,
                "font": {"color": "#C9D1D9", "size": 10, "face": "Courier New"}
            })
            
        # Build edge objects
        vis_edges = []
        for u, v, key, data in sub.edges(data=True, keys=True):
            etype = data.get("type", "link")
            amount = data.get("amount")
            
            if etype == "TRANSFER":
                label = f"${amount:,.0f}"
                color = {"color": "#FF9E64", "highlight": "#FFAE74"}
                width = 2
                arrows = "to"
                title = f"<b>Transfer:</b> ${amount:,.2f}<br/><b>Time:</b> {data.get('timestamp')}<br/><b>Note:</b> {data.get('note', '')}"
            else:
                label = etype.upper()
                color = {"color": "#8B949E", "highlight": "#C9D1D9"}
                width = 1
                arrows = ""
                title = f"<b>Topological Link:</b> {etype.upper()}"
                
            vis_edges.append({
                "from": u,
                "to": v,
                "label": label,
                "color": color,
                "width": width,
                "arrows": arrows,
                "title": title,
                "font": {"color": "#8B949E", "size": 8, "align": "middle"}
            })
            
        import json
        nodes_json = json.dumps(vis_nodes)
        edges_json = json.dumps(vis_edges)
        
        vis_html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <script type="text/javascript" src="https://unpkg.com/vis-network/standalone/umd/vis-network.min.js"></script>
            <style type="text/css">
                #mynetwork {{
                    width: 100%;
                    height: 480px;
                    border: 1px solid rgba(255, 255, 255, 0.1);
                    background-color: #0b0f19;
                    border-radius: 12px;
                }}
                div.vis-tooltip {{
                    background-color: rgba(22, 27, 34, 0.95) !important;
                    border: 1px solid #30363d !important;
                    color: #c9d1d9 !important;
                    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif !important;
                    padding: 8px !important;
                    border-radius: 6px !important;
                    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.5) !important;
                }}
            </style>
        </head>
        <body>
            <div id="mynetwork"></div>
            <script type="text/javascript">
                var container = document.getElementById('mynetwork');
                var data = {{
                    nodes: new vis.DataSet({nodes_json}),
                    edges: new vis.DataSet({edges_json})
                }};
                var options = {{
                    nodes: {{
                        borderWidth: 2,
                        shadow: true,
                        font: {{
                            multi: true
                        }}
                    }},
                    edges: {{
                        shadow: true,
                        smooth: {{
                            type: 'dynamic'
                        }}
                    }},
                    physics: {{
                        barnesHut: {{
                            gravitationalConstant: -1800,
                            centralGravity: 0.3,
                            springLength: 90,
                            springConstant: 0.04,
                            damping: 0.09,
                            avoidOverlap: 0.15
                        }},
                        stabilization: {{
                            iterations: 100
                        }}
                    }},
                    interaction: {{
                        hover: true,
                        tooltipDelay: 100
                    }}
                }};
                var network = new vis.Network(container, data, options);
            </script>
        </body>
        </html>
        """
        return vis_html
