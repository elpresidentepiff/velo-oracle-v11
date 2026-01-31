"""
Integration Test for V11 Engine Pipeline
Uses Newcastle 19:25 analysis data to test the full flow.
"""

import sys
import os
import json
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.ml.v11_engine import V11Engine
from app.core.database import SessionLocal

def run_test():
    print("🚀 Starting V11 Pipeline Integration Test...")
    
    # 1. Load Analysis Data
    try:
        with open("newcastle_1925_analysis.json", "r") as f:
            data = json.load(f)
            print("✅ Loaded Newcastle analysis data")
    except FileNotFoundError:
        print("❌ Analysis file not found. Run ingest_newcastle_1925.py first.")
        return

    oracle_dossier = data['report']['oracle_view']
    
    # 2. Simulate Base Model Probabilities (Mocking Phase 1)
    # In production, this comes from the loaded .pkl model
    print("🤖 Simulating Base Model (SQPE v17) output...")
    base_model_probs = {
        "Lord Capulet": 0.35,
        "Ana Emaraaty": 0.15,
        "Book Of Life": 0.10,
        "Coramento": 0.08,
        "Minshaar": 0.05,
        "Ardaddy": 0.05,
        "Instant Bond": 0.04,
        "Pit Boss": 0.08,
        "Amelias Joy": 0.02,
        "Serengeti Sunrise": 0.01
    }
    
    # 3. Prepare Market Data
    market_data = {
        "Lord Capulet": 2.76,
        "Ana Emaraaty": 7.4,
        "Book Of Life": 11.5,
        "Coramento": 11.0,
        "Minshaar": 13.5,
        "Ardaddy": 15.0,
        "Instant Bond": 18.5,
        "Pit Boss": 10.5,
        "Amelias Joy": 46.0,
        "Serengeti Sunrise": 67.0
    }
    
    # 4. Initialize Engine
    db = SessionLocal()
    engine = V11Engine(db)
    
    # 5. Run Pipeline
    print("\n⚙️ Running V11 Engine Pipeline...")
    results = engine.run_pipeline(
        race_data={}, # Not strictly needed for this test part
        oracle_dossier=oracle_dossier,
        base_model_probs=base_model_probs,
        market_data=market_data
    )
    
    # 6. Display Results
    print("\n🧠 Meta-Brain Output:")
    print(f"   Regime: {results['meta_brain']['regime']}")
    print(f"   Weights: {results['meta_brain']['weights_used']}")
    
    print("\n💡 Betting Decisions:")
    for decision in results['decisions']:
        print(f"   [{decision['bet_type']}] {decision['runner_id']}")
        print(f"     Stake: {decision['stake_units']} units ({decision['confidence']})")
        print(f"     Reason: {decision['reasoning']}")
        
    # 7. Test Learning Loop (Mock Result)
    print("\n🔄 Testing Learning Loop (Simulating Lord Capulet Win)...")
    prediction = {
        "primary_selection": "Lord Capulet",
        "stake": 10.0
    }
    result = {
        "winner": "Lord Capulet",
        "winner_odds": 2.76,
        "course": "Newcastle (AW)",
        "code": "Flat-AW"
    }
    
    learn_result = engine.close_loop("NCS_20260131_1925", prediction, result)
    print(f"   Logged: {learn_result['learning']}")
    print(f"   PnL: {learn_result['pnl']}")
    
    db.close()
    print("\n✅ Integration Test Complete.")

if __name__ == "__main__":
    run_test()
