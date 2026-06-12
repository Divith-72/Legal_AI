import requests
import json
import sys

API_URL = "http://127.0.0.1:8000/chat"

print("="*60)
print("⚖️ LegalAI Terminal Tester")
print("Make sure the backend is running (uvicorn main:app)!")
print("Type 'exit' or 'quit' to stop.")
print("="*60)

session_id = None

while True:
    try:
        user_input = input("\n🧑 You: ")
        if user_input.strip().lower() in ['exit', 'quit']:
            print("Goodbye!")
            break
            
        if not user_input.strip():
            continue

        print("🤖 AI is thinking...")
        
        payload = {"message": user_input}
        if session_id:
            payload["session_id"] = session_id
            
        response = requests.post(API_URL, json=payload)
        
        if response.status_code == 200:
            data = response.json()
            session_id = data.get("session_id")
            
            print("\n⚖️ LegalAI:")
            print(data.get("answer"))
            
            sources = data.get("sources", [])
            if sources:
                print("\n📚 Sources Used:")
                for s in sources:
                    print(f"  - {s['act']} Section {s['section']}: {s['title']} (Relevance: {s['relevance']:.2f})")
                    
        else:
            print(f"\n❌ Error ({response.status_code}): {response.text}")

    except requests.exceptions.ConnectionError:
        print("\n❌ Error: Could not connect to the server. Is 'uvicorn main:app' running?")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\nGoodbye!")
        break
