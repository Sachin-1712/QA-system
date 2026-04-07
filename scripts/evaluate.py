import requests
import json

API_URL = "http://localhost:8000"

QUESTIONS = [
    {"q": "Show me resources about Athena Swan in Higher Education.", "mode": "metadata"},
    {"q": "Find case studies about promoting EDI.", "mode": "metadata"},
    {"q": "What is the EDI Hub+?", "mode": "rag"},
    {"q": "How can higher education institutions implement better inclusion policies?", "mode": "rag"},
    {"q": "What is the Adoption Readiness Level for the Athena Swan charter according to the resources?", "mode": "rag"},
    {"q": "List literature reviews regarding early career researchers.", "mode": "metadata"},
    {"q": "Can you summarize the evaluation evidence for the resources on race equity?", "mode": "rag"},
    {"q": "I want resources specifically for the engineering sector.", "mode": "metadata"},
    {"q": "Does EDI Hub+ have resources authored by EPSRC?", "mode": "metadata"},
    {"q": "What are some practical tools or toolkits available for evaluating EDI?", "mode": "rag"}
]

def main():
    print(f"Starting Evaluation against {API_URL}...")
    
    passed = 0
    results = []

    for idx, item in enumerate(QUESTIONS):
        q = item["q"]
        mode = item["mode"]
        print(f"\n[{idx+1}/{len(QUESTIONS)}] Testing: '{q}' (Mode: {mode})")
        
        try:
            res = requests.post(f"{API_URL}/ask", json={"query": q, "mode": mode, "metadata_filters": {}})
            if res.status_code == 200:
                data = res.json()
                print(f"  -> Success! Mode used: {data.get('mode_used')}")
                if mode == "metadata":
                    print(f"  -> Found {len(data.get('resources', []))} matching resources.")
                else:
                    print(f"  -> Generated answer length: {len(data.get('answer', ''))} chars")
                    print(f"  -> Citations found: {len(data.get('citations', []))}")
                passed += 1
                results.append({"query": q, "status": "pass", "details": data})
            else:
                print(f"  -> Failed: {res.status_code} - {res.text}")
                results.append({"query": q, "status": "fail", "error": res.text})
        except Exception as e:
            print(f"  -> Error: {e}")
            results.append({"query": q, "status": "error", "error": str(e)})

    print(f"\nEvaluation Complete. {passed}/{len(QUESTIONS)} queries succeeded.")
    
if __name__ == "__main__":
    main()
