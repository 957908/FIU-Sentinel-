import matplotlib.pyplot as plt
import matplotlib.patches as patches

def generate_diagram():
    fig, ax = plt.subplots(figsize=(12, 8))
    ax.set_facecolor("#0E1117")
    fig.patch.set_facecolor("#0E1117")
    
    # Define styles
    box_color = "#1F2937"
    border_color = "#374151"
    text_color = "#F3F4F6"
    arrow_color = "#10B981"
    
    # Helper to draw boxes
    def draw_box(x, y, w, h, title, subtitle):
        rect = patches.FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.1",
            facecolor=box_color,
            edgecolor=border_color,
            linewidth=2
        )
        ax.add_patch(rect)
        ax.text(x + w/2, y + h*0.65, title, color="#58A6FF", fontsize=10, weight="bold", ha="center", va="center")
        ax.text(x + w/2, y + h*0.35, subtitle, color=text_color, fontsize=8, ha="center", va="center")

    # Helper to draw arrows
    def draw_arrow(x, y, dx, dy):
        ax.arrow(x, y, dx, dy, color=arrow_color, head_width=0.15, length_includes_head=True, linewidth=1.5)

    # Title
    ax.text(6, 7.5, "Financial Risk Intelligence Platform Architecture", color="#58A6FF", fontsize=14, weight="bold", ha="center")

    # Ingestion Layer
    draw_box(0.5, 5.0, 2.5, 1.2, "NDJSON Stream", "HTTP /consume Feed\n(Real-time 20 txs/s)")
    draw_arrow(3.2, 5.6, 1.2, 0)
    
    draw_box(4.6, 5.0, 2.8, 1.2, "Ingestion Daemon", "ingest.py (Daemon Thread)\nEntity Normalizer")
    draw_arrow(7.6, 5.6, 1.2, 0)
    
    draw_box(9.0, 5.0, 2.5, 1.2, "SQLite Storage", "transactions.db (WAL Mode)\nConcurrent Read/Write")

    # Data Flow from DB to Graph & Vector
    draw_arrow(10.25, 4.8, 0, -1.0) # Down to Graph/Vector
    
    # Hybrid Retrieval Layer
    draw_box(2.0, 2.8, 3.5, 1.2, "NetworkX Graph Engine", "graph_analyzer.py\nMulti-Hop Link Traversal")
    draw_box(6.5, 2.8, 3.5, 1.2, "Vector Search Engine", "vector_search.py\nSentenceTransformers (L6)")
    
    # Arrows from DB to Engines
    ax.annotate("", xy=(3.75, 4.0), xytext=(9.0, 5.6),
                arrowprops=dict(arrowstyle="->", color=arrow_color, lw=1.5))
    ax.annotate("", xy=(8.25, 4.0), xytext=(10.25, 5.0),
                arrowprops=dict(arrowstyle="->", color=arrow_color, lw=1.5))

    # Multi-Agent Layer
    draw_box(3.25, 0.6, 5.5, 1.5, "Multi-Agent Orchestrator", 
             "Planner Agent | Graph Retrieval Agent\n"
             "Vector Retrieval Agent | Risk Agent\n"
             "Entity Agent | Explanation Agent\n"
             "Timeline Agent | Visualization Agent")
             
    # Connect Graph/Vector to Orchestrator
    draw_arrow(3.75, 2.6, 0, -0.6)
    draw_arrow(8.25, 2.6, 0, -0.6)

    # Streamlit UI
    draw_box(9.25, 0.6, 2.2, 1.5, "Streamlit Dashboard", "app.py\nInvestigator Interface\nAlerts, Chat & PDF")

    # Connection Orchestrator <-> UI
    ax.annotate("", xy=(9.25, 1.35), xytext=(8.85, 1.35),
                arrowprops=dict(arrowstyle="<->", color=arrow_color, lw=1.5))

    ax.set_xlim(0, 12)
    ax.set_ylim(0, 8)
    ax.axis("off")
    
    plt.tight_layout()
    plt.savefig("architecture_diagram.png", dpi=150, facecolor=fig.get_facecolor(), edgecolor="none")
    plt.close()

if __name__ == "__main__":
    generate_diagram()
