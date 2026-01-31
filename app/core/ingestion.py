"""
UNIFIED INGESTION ENGINE
------------------------
Parses raw PDF race cards and extracts structured data for the Oracle.
"""

import re
import os
from typing import List, Dict, Optional
from datetime import datetime
from pypdf import PdfReader
from .race import Race, Runner

class RaceCardParser:
    def __init__(self):
        pass

    def parse_pdf(self, file_path: str) -> str:
        """Extract text from PDF"""
        reader = PdfReader(file_path)
        text = ""
        for page in reader.pages:
            text += page.extract_text() + "\n"
        return text

    def parse_text(self, text: str) -> Race:
        """
        Parse extracted text from PDF into a Race object.
        """
        # 1. Extract Race Header Info
        # Example: "7.25 Bet £10 Get £40 With Betmgm Handicap (Class 6)"
        race_name_match = re.search(r'(\d+\.\d+)\s+(.*?Handicap.*?\(Class \d+\))', text, re.IGNORECASE)
        race_time_str = race_name_match.group(1) if race_name_match else "00.00"
        race_name = race_name_match.group(2) if race_name_match else "Unknown Race"
        
        # Extract Date
        date_match = re.search(r'(\d{2}\.\d{2}\.\d{2})', text)
        race_date_str = date_match.group(1) if date_match else datetime.now().strftime("%d.%m.%y")
        
        # Parse datetime
        try:
            time_parts = race_time_str.split('.')
            hour = int(time_parts[0]) + 12 # Assume PM
            minute = int(time_parts[1])
            day, month, year = map(int, race_date_str.split('.'))
            race_time = datetime(2000+year, month, day, hour, minute)
        except:
            race_time = datetime.now()

        # 2. Extract Runners
        runners = []
        
        # Split text into potential runner blocks
        # We look for the pattern "Name Weight (OR) Drawn"
        # e.g. "Lord Capulet 9-9 (OR 60) Drawn 4"
        
        runner_pattern = re.compile(
            r'(?P<name>[\w\s\']+) (?P<weight>\d+-\d+|[0-9]+) \(OR (?P<or>\d+)\) Drawn (?P<draw>\d+)'
        )
        
        matches = list(runner_pattern.finditer(text))
        
        for i, match in enumerate(matches):
            start_idx = match.start()
            end_idx = matches[i+1].start() if i + 1 < len(matches) else len(text)
            block = text[start_idx:end_idx]
            
            name = match.group('name').strip()
            draw = int(match.group('draw'))
            official_rating = int(match.group('or'))
            
            # Extract Form
            # Look for "Placings: 123-456" or similar in the block
            form_match = re.search(r'Placings:\s+([0-9\-/PBU]+)', block)
            form = form_match.group(1) if form_match else ""
            
            # Extract Trainer/Jockey
            # "Trainer: Kevin Ryan ... Jockey: Shane Gray"
            trainer_match = re.search(r'Trainer:\s+(.*?)\s+(?:14-days|Jockey)', block)
            trainer = trainer_match.group(1).strip() if trainer_match else "Unknown"
            
            jockey_match = re.search(r'Jockey:\s+(.*?)\s+(?:Dam|Owner)', block)
            jockey = jockey_match.group(1).strip() if jockey_match else "Unknown"
            
            # Extract RPR/TS if available
            # "Life ... 78" -> RPR
            rpr_match = re.search(r'Life\s+\d+\s+\d+\s+\d+\s+(\d+)', block)
            rpr = int(rpr_match.group(1)) if rpr_match else None
            
            # Create Runner
            runner = Runner(
                id=str(i+1), # Temporary ID
                name=name,
                number=i+1, # Assume order is card order
                draw=draw,
                jockey=jockey,
                trainer=trainer,
                form=form,
                official_rating=official_rating,
                rpr=rpr,
                ts=None, 
                odds=0.0 # Odds come from market data
            )
            runners.append(runner)
            
        return Race(
            id=f"RACE_{race_date_str}_{race_time_str}".replace('.', ''),
            venue="Newcastle (AW)", # Hardcoded for now or extract
            time=race_time,
            name=race_name,
            distance="7f", # Extract if possible
            going="Standard",
            class_rating=6, # Extract from name
            surface="AW",
            runners=runners
        )

def ingest_files(file_paths: List[str]) -> Race:
    """
    Main entry point: Ingest list of files and return Race object.
    """
    parser = RaceCardParser()
    full_text = ""
    
    for path in file_paths:
        if path.endswith('.pdf'):
            full_text += parser.parse_pdf(path) + "\n"
            
    return parser.parse_text(full_text)
