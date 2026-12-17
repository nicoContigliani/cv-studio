import json
import requests
import time

BASE_URL = "http://localhost:8000"

job_offers = {
    "cybersecurity": "data/job_offers/cybersecurity.txt",
    "infrastructure": "data/job_offers/infrastructure.txt",
    "teaching": "data/job_offers/teaching.txt",
    "administration": "data/job_offers/administration.txt",
    "fullstack": "data/job_offers/fullstack.txt",
    "devops": "data/job_offers/devops.txt",
    "data_ia": "data/job_offers/data_ia.txt",
}

def load_offer(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        return f.read()

def save_current_offer(text):
    """Save offer to data/job_offer.txt"""
    with open("data/job_offer.txt", 'w', encoding='utf-8') as f:
        f.write(text)

def auto_generate():
    """Call the auto-generate endpoint"""
    response = requests.post(
        f"{BASE_URL}/api/auto-generate",
        json={"photo_enabled": True},
        timeout=60
    )
    return response.json()

def main():
    results = {}
    
    for name, filepath in job_offers.items():
        print(f"\n{'='*60}")
        print(f"Generating profile for: {name}")
        print(f"{'='*60}")
        
        offer_text = load_offer(filepath)
        save_current_offer(offer_text)
        
        try:
            result = auto_generate()
            results[name] = result
            print(f"✅ {name}: {result.get('message', 'OK')}")
            print(f"   ID: {result.get('id')}")
            print(f"   Similitud: {result.get('similarity', 0)*100:.1f}%")
            print(f"   Preview: {result.get('preview_url')}")
            print(f"   PDF: {result.get('pdf_url')}")
        except Exception as e:
            results[name] = {"error": str(e)}
            print(f"❌ {name}: Error - {e}")
        
        time.sleep(1)  # Small delay between requests
    
    # Save summary
    with open("data/generation_summary.json", 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    
    print(f"\n{'='*60}")
    print("RESUMEN DE GENERACIÓN")
    print(f"{'='*60}")
    for name, result in results.items():
        if 'error' in result:
            print(f"❌ {name}: {result['error']}")
        else:
            sim = result.get('similarity', 0) * 100
            print(f"✅ {name}: {sim:.1f}% similitud - ID: {result.get('id')}")

if __name__ == "__main__":
    main()
