import sys
from pathlib import Path

def verify():
    print("====================================")
    print("IRIS NEXUS 2.0 -- Integrity Check")
    print("====================================\n")
    
    missing = []
    
    # Check essential folders
    folders = ["agents", "api", "memory", "tools", "utils"]
    print("[1] Checking folder structure...")
    for f in folders:
        p = Path(f)
        if p.exists() and p.is_dir() and (p / "__init__.py").exists():
            print(f"  [OK] {f}/ exists and is a package")
        else:
            print(f"  [FAIL] {f}/ missing or not a package!")
            missing.append(f)
            
    # Check Tools in Registry
    print("\n[2] Checking tool registry...")
    try:
        from tools.registry import registry
        tools = registry.all_descriptions()
        print(f"  [OK] Registry initialized with {len(tools)} tools:")
        for t in tools:
            print(f"    - {t['name']} ({len(t['actions'])} actions)")
    except Exception as e:
        print(f"  [FAIL] Error loading registry: {e}")
        missing.append("Registry")

    # Check Environment keys
    print("\n[3] Checking environment...")
    import os
    from dotenv import load_dotenv
    load_dotenv()
    
    if os.getenv("GEMINI_API_KEY") and os.getenv("GEMINI_API_KEY") != "your_key":
        print("  [OK] GEMINI_API_KEY is configured")
    else:
        print("  [FAIL] GEMINI_API_KEY is missing or invalid")
        
    if os.getenv("GROQ_API_KEY") and os.getenv("GROQ_API_KEY") != "your_key":
        print("  [OK] GROQ_API_KEY is configured")
    else:
        print("  [FAIL] GROQ_API_KEY is missing or invalid")

    print("\n====================================")
    if missing:
        print("Status: [!] Integrity Check Failed")
        sys.exit(1)
    else:
        print("Status: [OK] All Systems Nominal")
        sys.exit(0)

if __name__ == "__main__":
    verify()
