#!/usr/bin/env python
"""
Standalone Agentic Query Interface
Provides a Command-Line Interface (CLI) to run the agentic orchestration loop,
decompose compliance questions, execute hybrid retrieval, and return structured answers.
"""
import sys
import argparse
from database.db_manager import DatabaseManager
from graph.graph_builder import GraphBuilder
from retrieval.hybrid_retriever import HybridRetriever
from retrieval.graph_retriever import GraphRetriever
from retrieval.vector_retriever import VectorRetriever
from risk.scoring import RiskScorer
from llm.llm_manager import LLMManager
from agents.planner_agent import PlannerAgent
from agents.explanation_agent import ExplanationAgent
from agents.memory_agent import MemoryAgent

def main():
    parser = argparse.ArgumentParser(description="Financial Risk Intelligence Agentic Query Interface")
    parser.add_argument(
        "--question", "-q", 
        type=str, 
        required=True,
        help="The compliance query / investigator question to resolve."
    )
    args = parser.parse_args()

    print("\n" + "="*80)
    print("=== FINANCIAL RISK INTELLIGENCE PLATFORM - AGENTIC QUERY INTERFACE ===")
    print("="*80)
    print(f"Question: {args.question}\n")

    # Initialize components
    print("[1/3] Initializing intelligence engines and database connectivity...")
    db = DatabaseManager()
    builder = GraphBuilder(db)
    scorer = RiskScorer(builder)
    g_retriever = GraphRetriever(builder)
    v_retriever = VectorRetriever(db)
    h_retriever = HybridRetriever(g_retriever, v_retriever, scorer)
    
    llm = LLMManager()
    planner = PlannerAgent()
    explainer = ExplanationAgent(llm)
    memory = MemoryAgent(db)
    
    # Run the orchestrator
    print("[2/3] Executing agentic planner and hybrid search...")
    plan = planner.plan(args.question)
    
    context = h_retriever.retrieve_context(
        query=plan["search_term"] or args.question,
        source_acct=plan["source_acct"],
        target_acct=plan["target_acct"]
    )
    
    # Generate explanation
    final_report = explainer.explain_case(args.question, context)
    
    # Save to history memory
    risk_score = context.get("risk_profile", {}).get("risk_score", 0.0)
    confidence = context.get("risk_profile", {}).get("confidence", 1.0)
    memory.save_case_history(args.question, final_report, risk_score, confidence)
    
    # Output the result
    print("[3/3] Resolution complete! Findings summarized below:")
    print("-" * 80)
    print(final_report)
    print("-" * 80)
    
    # Print metrics
    print(f"Aggregate Risk Rating: {risk_score:.1f}/100")
    print(f"Path Confidence:       {confidence:.2f}")
    
    # Print topological path details if any were discovered
    paths = context.get("graph_evidence", {}).get("paths", [])
    if paths:
        print("\nIdentified Topological Path Trails:")
        for idx, path in enumerate(paths, 1):
            print(f"  {idx}. {' -> '.join(path)}")
            
    # Print active risk alerts related to the query
    alerts = context.get("risk_profile", {}).get("triggered_rules", [])
    if alerts:
        print("\nTriggered AML/Compliance Risk Warnings:")
        for alert in alerts:
            print(f"  - [{alert.get('rule', 'RULE')}] Severity: {alert.get('severity', 'MEDIUM')} | Score: {alert.get('score', 0.0)} | {alert.get('description', '')}")
            
    print("=" * 80 + "\n")

if __name__ == "__main__":
    main()
