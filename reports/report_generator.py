import io
import json
import pandas as pd
from datetime import datetime
from typing import Dict, Any, List
from fpdf import FPDF
from database.db_manager import DatabaseManager
from graph.graph_export import GraphExporter

class FIUPDFReport(FPDF):
    def header(self):
        self.set_font("helvetica", "B", 12)
        self.cell(0, 10, "FINANCIAL CRIME INTELLIGENCE COMPLIANCE REPORT", border=False, new_x="LMARGIN", new_y="NEXT", align="C")
        self.line(10, 20, 200, 20)
        self.ln(10)
        
    def footer(self):
        self.set_y(-15)
        self.set_font("helvetica", "I", 8)
        self.cell(0, 10, f"Page {self.page_no()}/{{nb}} - FIU CONFIDENTIAL AUDIT SUMMARY", align="C")

class ReportGenerator:
    """
    Orchestrates GEXF, JSON, CSV, and PDF exports for investigations.
    """
    def __init__(self, db_manager: DatabaseManager, exporter: GraphExporter):
        self.db = db_manager
        self.exporter = exporter

    def export_csv_ledger(self) -> bytes:
        txs = self.db.fetch_all_transactions()
        df = pd.DataFrame(txs)
        if df.empty:
            return b""
        csv_buffer = io.StringIO()
        df.to_csv(csv_buffer, index=False)
        return csv_buffer.getvalue().encode("utf-8")

    def export_pdf_report(self, query: str, response_text: str, risk_score: float, confidence: float) -> bytes:
        pdf = FIUPDFReport()
        pdf.alias_nb_pages()
        pdf.add_page()
        
        pdf.set_font("helvetica", "B", 14)
        pdf.cell(0, 8, "FIU Compliance Case Assessment", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(4)
        
        pdf.set_font("helvetica", "", 10)
        pdf.cell(0, 6, f"Generated On: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", new_x="LMARGIN", new_y="NEXT")
        pdf.cell(0, 6, f"Auditor: Riya Brijeshkumar Modi", new_x="LMARGIN", new_y="NEXT")
        pdf.cell(0, 6, f"Triggered Risk Rating: {risk_score:.1f}/100", new_x="LMARGIN", new_y="NEXT")
        pdf.cell(0, 6, f"Path Confidence Rating: {confidence:.2f}", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(10)
        
        pdf.set_font("helvetica", "B", 12)
        pdf.cell(0, 8, "1. Executive Case Findings", new_x="LMARGIN", new_y="NEXT")
        pdf.line(10, pdf.get_y(), 200, pdf.get_y())
        pdf.ln(4)
        
        pdf.set_font("helvetica", "", 10)
        clean_text = response_text.replace("### ", "").replace("#### ", "").replace("**", "")
        pdf.multi_cell(0, 6, clean_text)
        
        return pdf.output()
