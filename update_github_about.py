#!/usr/bin/env python
"""
Helper Script to programmatically update GitHub Repository About Metadata (description, website, and topics).
"""
import urllib.request
import json
import ssl

def update_repo():
    print("="*60)
    print("GITHUB REPOSITORY ABOUT METADATA UPDATER")
    print("="*60)
    
    owner = "957908"
    repo = "FIU-Sentinel-"
    
    print("To update the GitHub description automatically, we need a GitHub Personal Access Token (PAT).")
    print("If you do not have one, create it here: https://github.com/settings/tokens (requires 'repo' scope)")
    token = input("\nEnter your GitHub PAT: ").strip()
    if not token:
        print("Error: Token cannot be empty.")
        return
        
    headers = {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github.v3+json",
        "Content-Type": "application/json",
        "User-Agent": "Python-urllib"
    }
    
    # 1. Update Description and Website
    url_repo = f"https://api.github.com/repos/{owner}/{repo}"
    body_repo = {
        "description": "An enterprise-grade financial risk intelligence and anti-money laundering (AML) platform powered by GraphRAG, multi-agent orchestration, and interactive vis.js topological loop visualization.",
        "homepage": f"https://github.com/957908/{repo}"
    }
    
    req_repo = urllib.request.Request(
        url_repo,
        data=json.dumps(body_repo).encode("utf-8"),
        headers=headers,
        method="PATCH"
    )
    
    # 2. Update Topics
    url_topics = f"https://api.github.com/repos/{owner}/{repo}/topics"
    body_topics = {
        "names": ["aml", "graphrag", "multi-agent", "knowledge-graph", "fiu", "financial-crime", "money-laundering", "fraud-detection", "streamlit", "visjs", "networkx"]
    }
    
    req_topics = urllib.request.Request(
        url_topics,
        data=json.dumps(body_topics).encode("utf-8"),
        headers=headers,
        method="PUT"
    )
    
    # Disable SSL verification for ease on local python setups
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    
    try:
        print("\nUpdating repository description and website...")
        with urllib.request.urlopen(req_repo, context=ctx) as response:
            if response.status == 200:
                print("✓ Description & website updated successfully!")
            else:
                print(f"Failed to update description. Status code: {response.status}")
                
        print("\nUpdating repository topics...")
        with urllib.request.urlopen(req_topics, context=ctx) as response:
            if response.status == 200:
                print("✓ Topics updated successfully!")
            else:
                print(f"Failed to update topics. Status code: {response.status}")
                
    except Exception as e:
        print(f"\nError: API call failed. Verify your token has 'repo' scopes. Details: {str(e)}")

if __name__ == "__main__":
    update_repo()
