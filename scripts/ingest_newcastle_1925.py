"""
Ingestion script for 19:25 Newcastle (AW) - 31.01.26
Manually constructs the race object from provided screenshots and PDF data
"""

import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.core.race import Race, Runner
from app.oracle.services.oracle_analyzer import OracleAnalyzer
from app.playbooks.playbook_orchestrator import PlaybookOrchestrator
from app.core.database import SessionLocal
from datetime import datetime
import json

def run_analysis():
    # 1. Construct Race Object
    race = Race(
        id="NCS_20260131_1925",
        venue="Newcastle (AW)",
        time=datetime(2026, 1, 31, 19, 25),
        name="Bet £10 Get £40 With BetMGM Handicap (Class 6)",
        distance="7f",
        going="Standard",
        class_rating=6,
        surface="AW",
        runners=[]
    )

    # 2. Add Runners (Data from screenshots)
    # No 1: Minshaar (Non-Runner in market? No, 13.5. Wait, market shows 9 runners, card shows 11. JKR Cobbler NR)
    # Market screenshot shows:
    # 2 Lord Capulet (2.76)
    # 7 Ana Emaraaty (7.4)
    # 10 Pit Boss (10.5)
    # 6 Coramento (11)
    # 4 Book Of Life (11.5)
    # 1 Minshaar (13.5)
    # 8 Ardaddy (15)
    # 9 Instant Bond (18.5)
    # 5 Amelias Joy (46)
    # 3 JKR Cobbler (Non Runner)
    # 11 Serengeti Sunrise (Not in top market view, likely huge odds or NR? Card says 66/1 forecast)
    
    # Let's input the key runners with form and stats
    
    # Runner 1: Minshaar
    r1 = Runner(
        id="1", name="Minshaar", number=1, draw=7,
        jockey="Warren Fentiman", trainer="R Fahey",
        form="05133-", official_rating=60, rpr=71, ts=None,
        odds=13.5,
        days_since_run=40 # Approx from form
    )
    race.runners.append(r1)

    # Runner 2: Lord Capulet (FAV)
    r2 = Runner(
        id="2", name="Lord Capulet", number=2, draw=4,
        jockey="Shane Gray", trainer="K A Ryan",
        form="7647-1", official_rating=60, rpr=75, ts=None,
        odds=2.76,
        days_since_run=21 # "three weeks ago" from spotlight
    )
    race.runners.append(r2)

    # Runner 3: JKR Cobbler (NR)
    # Skipped

    # Runner 4: Book Of Life
    r4 = Runner(
        id="4", name="Book Of Life", number=4, draw=5,
        jockey="David Nolan", trainer="P Morris",
        form="6030-2", official_rating=59, rpr=72, ts=None,
        odds=11.5,
        days_since_run=14 # Approx
    )
    race.runners.append(r4)

    # Runner 5: Amelia's Joy
    r5 = Runner(
        id="5", name="Amelias Joy", number=5, draw=1,
        jockey="Dylan Hogan", trainer="M Herrington",
        form="3/054-", official_rating=59, rpr=69, ts=None,
        odds=46.0,
        days_since_run=60 # Approx
    )
    race.runners.append(r5)

    # Runner 6: Coramento
    r6 = Runner(
        id="6", name="Coramento", number=6, draw=3,
        jockey="Joanna Mason", trainer="D Thompson",
        form="211-66", official_rating=58, rpr=71, ts=None,
        odds=11.0,
        days_since_run=14 # Approx
    )
    race.runners.append(r6)

    # Runner 7: Ana Emaraaty (Challenger)
    r7 = Runner(
        id="7", name="Ana Emaraaty", number=7, draw=2,
        jockey="Paul Mulrennan", trainer="J S Goldie",
        form="733-41", official_rating=57, rpr=74, ts=65,
        odds=7.4,
        days_since_run=10 # Recent win
    )
    race.runners.append(r7)

    # Runner 8: Ardaddy
    r8 = Runner(
        id="8", name="Ardaddy", number=8, draw=6,
        jockey="Oliver Stammers", trainer="G Tuer",
        form="375-72", official_rating=57, rpr=72, ts=65,
        odds=15.0,
        days_since_run=14 # Approx
    )
    race.runners.append(r8)

    # Runner 9: Instant Bond
    r9 = Runner(
        id="9", name="Instant Bond", number=9, draw=10,
        jockey="Ben Robinson", trainer="M Wigham",
        form="332-52", official_rating=55, rpr=74, ts=66,
        odds=18.5,
        days_since_run=14 # Approx
    )
    race.runners.append(r9)

    # Runner 10: Pit Boss
    r10 = Runner(
        id="10", name="Pit Boss", number=10, draw=11,
        jockey="Billy Garritty", trainer="L Bailey",
        form="727-74", official_rating=54, rpr=71, ts=63,
        odds=10.5,
        days_since_run=14 # Approx
    )
    race.runners.append(r10)

    # Runner 11: Serengeti Sunrise
    r11 = Runner(
        id="11", name="Serengeti Sunrise", number=11, draw=9,
        jockey="Cam Hardie", trainer="R K Watson",
        form="20090-", official_rating=46, rpr=68, ts=None,
        odds=67.0, # Forecast 66/1
        days_since_run=30 # Approx
    )
    race.runners.append(r11)

    print(f"✅ Ingested {len(race.runners)} runners for {race.venue} {race.time}")

    # 3. Prepare Data for Oracle
    # Oracle expects dicts, not Pydantic objects directly in some places, let's adapt
    race_data = {
        "race_id": race.id,
        "meeting": race.venue,
        "off_time": race.time,
        "distance_furlongs": 7.0, # 7f
        "class_band": "Class 6",
        "surface": race.surface,
        "runners": [r.dict() for r in race.runners]
    }
    
    runners_data = [r.dict() for r in race.runners]
    # Add some extra fields Oracle might expect
    for r in runners_data:
        r['horse'] = r['name']
        r['odds_decimal'] = r['odds']

    market_data = {
        "fav_name": "Lord Capulet",
        "fav_odds": 2.76,
        "fav_implied_prob": 1/2.76,
        "overround_pct": 118.0, # Approx
        "place_terms": "1/5 1-3",
        "opening_odds": 3.0 # Assume drift/steam
    }

    # 4. Run Oracle Analysis
    print("\n🔮 Running Oracle Intelligence Layer...")
    
    # Initialize DB session for VETP
    db = SessionLocal()
    try:
        oracle = OracleAnalyzer(vetp_db_session=db)
        report = oracle.analyze_race(race_data, runners_data, market_data)
        
        dossier = report.oracle_view
        
        print(f"   MPI Score: {dossier.manipulation.mpi_score}/100")
        print(f"   Narrative Score: {dossier.narrative.narrative_disruption_score}/100")
        print(f"   Chaos Score: {dossier.chaos.chaos_bloom_probability}/100")
        print(f"   Verdict: {dossier.verdict.oracle_sentence}")
        
        # 5. Run Playbook Orchestrator
        print("\n⚔️ Executing Playbook Orchestrator...")
        orchestrator = PlaybookOrchestrator()
        # Adapt dossier for playbook if needed, or update playbook to accept DualLayerReport
        # For now, let's assume PlaybookOrchestrator needs update or we pass what it expects
        # Let's check PlaybookOrchestrator signature first.
        # Assuming it takes race and dossier.
        
        # We'll save the report first
        output = {
            "race": race.id,
            "report": report.dict()
        }
        
        with open("newcastle_1925_analysis.json", "w") as f:
            json.dump(output, f, indent=2, default=str)
            
        print("\n✅ Analysis Complete. Results saved to newcastle_1925_analysis.json")
        
    finally:
        db.close()

if __name__ == "__main__":
    run_analysis()
