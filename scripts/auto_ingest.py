"""
Automated Ingestion Script
--------------------------
Scans the upload directory for PDFs, parses them, and runs the Oracle analysis.
"""

import sys
import os
import glob
import json
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.core.ingestion import ingest_files
from app.oracle.services.oracle_analyzer import OracleAnalyzer
from app.core.database import SessionLocal

def run_auto_ingest():
    print("🚀 Starting Automated Ingestion...")
    
    # 1. Find PDF files
    upload_dir = "/home/ubuntu/upload"
    pdf_files = glob.glob(os.path.join(upload_dir, "*.pdf"))
    
    if not pdf_files:
        print("❌ No PDF files found in upload directory.")
        return
        
    print(f"📂 Found {len(pdf_files)} PDF files: {[os.path.basename(f) for f in pdf_files]}")
    
    # 2. Ingest Files
    print("⚙️ Parsing files...")
    race = ingest_files(pdf_files)
    
    if not race.runners:
        print("❌ No runners extracted. Check PDF format.")
        return
        
    print(f"✅ Extracted Race: {race.name} ({race.time})")
    print(f"✅ Found {len(race.runners)} runners.")
    
    # 3. Prepare Data for Oracle
    race_data = {
        "race_id": race.id,
        "meeting": race.venue,
        "off_time": race.time,
        "distance_furlongs": 7.0, # Should extract
        "class_band": f"Class {race.class_rating}",
        "surface": race.surface,
        "runners": [r.dict() for r in race.runners]
    }
    
    runners_data = [r.dict() for r in race.runners]
    for r in runners_data:
        r['horse'] = r['name']
        r['odds_decimal'] = r['odds'] if r['odds'] > 0 else 10.0 # Default if missing

    # Mock market data if not extracted (TODO: Extract from screenshots)
    market_data = {
        "fav_name": race.runners[0].name if race.runners else "Unknown",
        "fav_odds": 3.0,
        "fav_implied_prob": 0.33,
        "overround_pct": 115.0,
        "place_terms": "1/5 1-3"
    }

    # 4. Run Oracle Analysis
    print("\n🔮 Running Oracle Intelligence Layer...")
    db = SessionLocal()
    try:
        oracle = OracleAnalyzer(vetp_db_session=db)
        report = oracle.analyze_race(race_data, runners_data, market_data)
        
        dossier = report.oracle_view
        
        print(f"   MPI Score: {dossier.manipulation.mpi_score}/100")
        print(f"   Narrative Score: {dossier.narrative.narrative_disruption_score}/100")
        print(f"   Verdict: {dossier.verdict.oracle_sentence}")
        
        # Save Output
        output = {
            "race": race.id,
            "report": report.dict()
        }
        
        output_file = f"analysis_{race.id}.json"
        with open(output_file, "w") as f:
            json.dump(output, f, indent=2, default=str)
            
        print(f"\n✅ Analysis Complete. Results saved to {output_file}")
        
    finally:
        db.close()

if __name__ == "__main__":
    run_auto_ingest()
