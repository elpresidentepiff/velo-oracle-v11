"""
Automated Ingestion Script
--------------------------
Scans the upload directory for PDF clusters, parses them (Multi-Race), and runs the Oracle analysis.
"""

import sys
import os
import glob
import json
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.core.ingestion import ingest_cluster
from app.oracle.services.oracle_analyzer import OracleAnalyzer
from app.core.database import SessionLocal

def run_auto_ingest():
    print("🚀 Starting Automated Cluster Ingestion (Multi-Race)...")
    
    # 1. Find PDF files (Filter for Leopardstown only)
    upload_dir = "/home/ubuntu/upload"
    # Only pick files with "LEO" or "Leopardstown" in name
    all_pdfs = glob.glob(os.path.join(upload_dir, "*.pdf"))
    pdf_files = [f for f in all_pdfs if "LEO" in f or "Leopardstown" in f]
    
    if not pdf_files:
        print("❌ No Leopardstown PDF files found in upload directory.")
        return
        
    print(f"📂 Found {len(pdf_files)} Leopardstown PDF files in cluster.")
    
    # 2. Ingest Cluster
    print("⚙️ Parsing file cluster...")
    races = ingest_cluster(pdf_files)
    
    if not races:
        print("❌ No races extracted. Check PDF format.")
        return
        
    print(f"✅ Extracted {len(races)} Races.")
    
    all_reports = []
    
    # 3. Run Oracle for each race
    print("\n🔮 Running Oracle Intelligence Layer...")
    db = SessionLocal()
    try:
        oracle = OracleAnalyzer(vetp_db_session=db)
        
        for race in races:
            print(f"\n--- Analyzing {race.time.strftime('%H:%M')} {race.name} ---")
            
            race_data = {
                "race_id": race.id,
                "meeting": race.venue,
                "off_time": race.time,
                "distance_furlongs": 16.0, # Placeholder
                "class_band": "Grade 1", # Placeholder
                "surface": race.surface,
                "runners": [r.model_dump() for r in race.runners]
            }
            
            runners_data = [r.model_dump() for r in race.runners]
            for r in runners_data:
                r['horse'] = r['name']
                r['odds_decimal'] = 10.0 # Default

            # Mock market data
            market_data = {
                "fav_name": race.runners[0].name if race.runners else "Unknown",
                "fav_odds": 3.0,
                "fav_implied_prob": 0.33,
                "overround_pct": 115.0,
                "place_terms": "1/5 1-3"
            }
            
            try:
                report = oracle.analyze_race(race_data, runners_data, market_data)
                dossier = report.oracle_view
                
                verdict_text = dossier.verdict.oracle_sentence
                print(f"   Verdict: {verdict_text}")
                
                # Safely access attributes
                dominant_engine = getattr(dossier.verdict, 'dominant_engine', 'N/A')
                attack_doctrine = getattr(dossier.verdict, 'attack_doctrine', 'N/A')
                
                all_reports.append({
                    "race": race.name,
                    "time": race.time.strftime('%H:%M'),
                    "verdict": verdict_text,
                    "dominant_engine": dominant_engine,
                    "attack_doctrine": attack_doctrine
                })
            except Exception as e:
                print(f"   ❌ Analysis Failed: {e}")
            
        # Save Summary
        with open("TOMORROW_BETTING_SUGGESTIONS.md", "w") as f:
            f.write("# VÉLØ Oracle: Strategic Betting Suggestions\n")
            f.write(f"**Date:** {races[0].time.strftime('%d %b %Y')}\n\n")
            
            # Sort by time
            all_reports.sort(key=lambda x: x['time'])
            
            for rep in all_reports:
                f.write(f"## {rep['time']} {rep['race']}\n")
                f.write(f"**Verdict:** {rep['verdict']}\n")
                f.write(f"**Target:** {rep['dominant_engine']}\n")
                f.write(f"**Strategy:** {rep['attack_doctrine']}\n\n")
                
        print(f"\n✅ Full Card Analysis Complete. Report saved to TOMORROW_BETTING_SUGGESTIONS.md")
        
    finally:
        db.close()

if __name__ == "__main__":
    run_auto_ingest()
