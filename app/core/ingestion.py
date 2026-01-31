"""
UNIFIED INGESTION ENGINE
------------------------
Parses raw PDF race cards (Standard, TS, PM, OR) and extracts structured data.
"""

import re
import os
from typing import List, Dict, Optional
from datetime import datetime
from pypdf import PdfReader
from .race import Race, Runner

class RaceCardParser:
    def __init__(self):
        self.runners_cache = {} # Map: name -> Runner data dict

    def parse_pdf(self, file_path: str) -> str:
        """Extract text from PDF"""
        try:
            reader = PdfReader(file_path)
            text = ""
            for page in reader.pages:
                text += page.extract_text() + "\n"
            return text
        except Exception as e:
            print(f"Error reading PDF {file_path}: {e}")
            return ""

    def identify_file_type(self, filename: str, text: str) -> str:
        """Identify if file is Standard, TS, PM, or OR"""
        if "_TS_" in filename or "topspeedratings" in text.lower():
            return "TS"
        if "_PM_" in filename or "racingpostratings" in text.lower():
            return "PM" # RPR
        if "_OR_" in filename or "officialratings" in text.lower():
            return "OR"
        return "STD" # Standard card

    def parse_standard_card(self, text: str):
        """Parse standard race card text"""
        # Extract Runners
        # Pattern: "Name Weight (OR) Drawn"
        runner_pattern = re.compile(
            r'(?P<name>[\w\s\']+) (?P<weight>\d+-\d+|[0-9]+) \(OR (?P<or>\d+)\) Drawn (?P<draw>\d+)'
        )
        
        matches = list(runner_pattern.finditer(text))
        for i, match in enumerate(matches):
            name = match.group('name').strip()
            if name not in self.runners_cache:
                self.runners_cache[name] = {}
            
            self.runners_cache[name]['draw'] = int(match.group('draw'))
            self.runners_cache[name]['official_rating'] = int(match.group('or'))
            
            # Extract Context
            start_idx = match.start()
            end_idx = matches[i+1].start() if i + 1 < len(matches) else len(text)
            block = text[start_idx:end_idx]
            
            # Form
            form_match = re.search(r'Placings:\s+([0-9\-/PBU]+)', block)
            if form_match:
                self.runners_cache[name]['form'] = form_match.group(1)
                
            # Trainer/Jockey
            trainer_match = re.search(r'Trainer:\s+(.*?)\s+(?:14-days|Jockey)', block)
            if trainer_match:
                self.runners_cache[name]['trainer'] = trainer_match.group(1).strip()
                
            jockey_match = re.search(r'Jockey:\s+(.*?)\s+(?:Dam|Owner)', block)
            if jockey_match:
                self.runners_cache[name]['jockey'] = jockey_match.group(1).strip()

    def parse_ts_card(self, text: str):
        """Parse Top Speed ratings"""
        # Line format: [History] [Name] [Wgt] [OR] ... [Base] [Master]
        # We look for lines containing known runner names or structure
        lines = text.split('\n')
        for line in lines:
            # Heuristic: Find line with horse name
            for name in self.runners_cache.keys():
                if name in line:
                    # Extract TS ratings
                    # Usually at the end of the line
                    # "Minshaar 9-9 60 ... 51 51 46 51"
                    # The last number is often Master TS
                    try:
                        parts = line.strip().split()
                        if parts[-1].isdigit():
                            self.runners_cache[name]['ts'] = int(parts[-1])
                    except:
                        pass

    def parse_pm_card(self, text: str):
        """Parse Racing Post Ratings (PM/RPR)"""
        # Similar to TS
        lines = text.split('\n')
        for line in lines:
            for name in self.runners_cache.keys():
                if name in line:
                    try:
                        parts = line.strip().split()
                        if parts[-1].isdigit():
                            self.runners_cache[name]['rpr'] = int(parts[-1])
                    except:
                        pass

    def parse_or_card(self, text: str):
        """Parse Official Ratings history"""
        # Similar structure
        pass

    def build_race(self, text_std: str) -> Race:
        """Construct Race object from aggregated data"""
        # Extract Header from Standard Text
        race_name_match = re.search(r'(\d+\.\d+)\s+(.*?Handicap.*?\(Class \d+\))', text_std, re.IGNORECASE)
        race_time_str = race_name_match.group(1) if race_name_match else "00.00"
        race_name = race_name_match.group(2) if race_name_match else "Unknown Race"
        
        date_match = re.search(r'(\d{2}\.\d{2}\.\d{2})', text_std)
        race_date_str = date_match.group(1) if date_match else datetime.now().strftime("%d.%m.%y")
        
        try:
            time_parts = race_time_str.split('.')
            hour = int(time_parts[0]) + 12
            minute = int(time_parts[1])
            day, month, year = map(int, race_date_str.split('.'))
            race_time = datetime(2000+year, month, day, hour, minute)
        except:
            race_time = datetime.now()

        runners = []
        for i, (name, data) in enumerate(self.runners_cache.items()):
            runner = Runner(
                id=str(i+1),
                name=name,
                number=i+1,
                draw=data.get('draw', 0),
                jockey=data.get('jockey', 'Unknown'),
                trainer=data.get('trainer', 'Unknown'),
                form=data.get('form', ''),
                official_rating=data.get('official_rating', 0),
                rpr=data.get('rpr'),
                ts=data.get('ts'),
                odds=0.0 # Placeholder
            )
            runners.append(runner)
            
        return Race(
            id=f"RACE_{race_date_str}_{race_time_str}".replace('.', ''),
            venue="Newcastle (AW)",
            time=race_time,
            name=race_name,
            distance="7f",
            going="Standard",
            class_rating=6,
            surface="AW",
            runners=runners
        )

def ingest_cluster(file_paths: List[str]) -> Race:
    """
    Ingest a cluster of files (Standard, TS, PM, OR).
    """
    parser = RaceCardParser()
    
    # 1. First pass: Identify Standard cards to populate runner names
    std_files = []
    other_files = []
    
    for path in file_paths:
        text = parser.parse_pdf(path)
        ftype = parser.identify_file_type(os.path.basename(path), text)
        if ftype == "STD":
            std_files.append((path, text))
        else:
            other_files.append((path, text, ftype))
            
    # Parse Standard first
    full_std_text = ""
    for path, text in std_files:
        parser.parse_standard_card(text)
        full_std_text += text + "\n"
        
    # 2. Second pass: Parse specialized files
    for path, text, ftype in other_files:
        if ftype == "TS":
            parser.parse_ts_card(text)
        elif ftype == "PM":
            parser.parse_pm_card(text)
        elif ftype == "OR":
            parser.parse_or_card(text)
            
    return parser.build_race(full_std_text)
