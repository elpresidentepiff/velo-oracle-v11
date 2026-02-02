# VÉLØ Oracle Engine v11

**The Oracle of Odds.** A sophisticated horse racing analysis engine powered by structural data (Speed, Ratings, Form) and market intelligence.

## 🚀 Quick Start for Agents

The VÉLØ Engine now features a **Unified Ingestion Engine** that automates the entire data pipeline. No more manual parsing.

### 1. Drop Your Files
Place your race card PDFs (Standard, Top Speed, Ratings, etc.) into the `upload/` directory.
- The engine automatically detects "clusters" of files for the same meeting.
- Supports multi-race cards.

### 2. Run the Engine
Execute the automated ingestion script:
```bash
python3.11 scripts/auto_ingest.py
```

### 3. Get the Verdict
The engine will generate a report `TODAY_BETTING_SUGGESTIONS.md` with:
- **Verdict:** The strategic call (Back, Lay, No Bet).
- **Target:** The "Dominant Engine" (Best Horse).
- **Strategy:** The recommended attack doctrine.

---

## 📂 File Structure
- `app/core/ingestion.py`: The brain of the parser. Handles PDF text extraction and multi-file merging.
- `app/oracle/services/oracle_analyzer.py`: The intelligence layer. Calculates edges and verdicts.
- `scripts/auto_ingest.py`: The main entry point for automation.

## 🛠️ Configuration
- **Live Odds:** To get precise betting suggestions, create a `leopardstown_live_odds.json` (or similar) with current prices.
- **Database:** Uses SQLite by default (`vetp_memory.db`).

## 🤝 Contributing
Push your improvements to the `velo-oracle-v11` repository.
- **Branch:** `main`
- **Style:** PEP 8

*“We don’t chase wins—we trap them.”* — VÉLØ
