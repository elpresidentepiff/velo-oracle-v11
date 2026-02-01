"""
UNIFIED INGESTION ENGINE
------------------------
Parses raw PDF race cards (Standard, TS, PM, OR) and extracts structured data.
Supports Multi-Race Cards.
"""

import re
import os
from typing import List, Dict, Optional
from datetime import datetime
from pypdf import PdfReader
from .race import Race, Runner

class RaceCardParser:
    def __init__(self):
        self.runners_cache = {} # Map: race_time -> {runner_name -> data}
        self.race_meta = {} # Map: race_time -> {name, distance, etc}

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

    def _extract_race_blocks(self, text: str) -> Dict[str, str]:
        """Split text into blocks by race time"""
        # Pattern: "12.40" or "1:10" at start of line
        blocks = {}
        current_time = None
        lines = text.split('\n')
        
        for line in lines:
            # Look for time pattern: 12.40, 1.10
            # TS file format: "12.40 2m 2f ..."
            time_match = re.search(r'^\s*(\d{1,2}[\.:]\d{2})', line)
            if time_match:
                current_time = time_match.group(1).replace(':', '.')
                if current_time not in blocks:
                    blocks[current_time] = ""
            
            if current_time:
                blocks[current_time] += line + "\n"
                
        return blocks

    def parse_ts_card(self, text: str, is_primary: bool = False):
        """Parse Top Speed ratings (Multi-Race)"""
        race_blocks = self._extract_race_blocks(text)
        
        for time_key, block in race_blocks.items():
            if is_primary:
                if time_key not in self.runners_cache:
                    self.runners_cache[time_key] = {}
                
                # Extract Race Meta
                meta_match = re.search(r'^\s*\d{1,2}[\.:]\d{2}\s+(.*)', block.split('\n')[0])
                if meta_match:
                    self.race_meta[time_key] = {"name": meta_match.group(1).strip()}

            if time_key not in self.runners_cache:
                continue

            lines = block.split('\n')
            for line in lines:
                # TS Line Format: [History] [Name] [Wgt] [OR] ... [Base] [Master]
                # e.g. "212117hy ... Whimsy 11-4 122 ... 131"
                
                # Regex to capture Name, Wgt, OR
                # Name can be multiple words. Wgt is \d+-\d+. OR is \d+.
                # We look for the Wgt pattern as an anchor.
                
                wgt_match = re.search(r'\s+(\d+-\d+)\s+(\d+)\s+', line)
                if wgt_match:
                    wgt = wgt_match.group(1)
                    or_val = int(wgt_match.group(2))
                    
                    # Name is before Wgt
                    pre_text = line[:wgt_match.start()].strip()
                    # Remove history codes from start of name
                    # History codes are like "212117hy"
                    # Name is usually at the end of pre_text
                    
                    # Split pre_text by spaces and take the last few words?
                    # Or look for the history string end.
                    # History string ends with a lowercase letter (y, s, g, d, h, f)
                    
                    # Let's try to extract name by removing the history part
                    # History part is a long string of digits and chars
                    
                    name_match = re.search(r'([A-Za-z\s\']+)$', pre_text)
                    if name_match:
                        name = name_match.group(1).strip()
                        
                        if name not in self.runners_cache[time_key]:
                            self.runners_cache[time_key][name] = {}
                            
                        self.runners_cache[time_key][name]['official_rating'] = or_val
                        
                        # Extract TS (last number in line)
                        try:
                            parts = line.strip().split()
                            if parts[-1].isdigit():
                                self.runners_cache[time_key][name]['ts'] = int(parts[-1])
                        except:
                            pass

    def parse_pm_card(self, text: str):
        """Parse Racing Post Ratings (Multi-Race)"""
        race_blocks = self._extract_race_blocks(text)
        
        for time_key, block in race_blocks.items():
            # Fuzzy match time key
            target_key = time_key.replace(':', '.')
            if target_key not in self.runners_cache:
                found = False
                for k in self.runners_cache.keys():
                    if k.replace(':', '.') == target_key:
                        target_key = k
                        found = True
                        break
                if not found:
                    continue
                
            lines = block.split('\n')
            for line in lines:
                # Similar format to TS
                wgt_match = re.search(r'\s+(\d+-\d+)\s+(\d+)\s+', line)
                if wgt_match:
                    pre_text = line[:wgt_match.start()].strip()
                    name_match = re.search(r'([A-Za-z\s\']+)$', pre_text)
                    if name_match:
                        name = name_match.group(1).strip()
                        
                        # Fuzzy match name in cache
                        target_name = name
                        if name not in self.runners_cache[target_key]:
                            # Try simple fuzzy match
                            for n in self.runners_cache[target_key].keys():
                                if name in n or n in name:
                                    target_name = n
                                    break
                        
                        if target_name in self.runners_cache[target_key]:
                            try:
                                parts = line.strip().split()
                                if parts[-1].isdigit():
                                    self.runners_cache[target_key][target_name]['rpr'] = int(parts[-1])
                            except:
                                pass

    def build_races(self, date_str: str = "01.02.26") -> List[Race]:
        """Construct Race objects from aggregated data"""
        races = []
        
        for time_key, runners_dict in self.runners_cache.items():
            try:
                time_parts = time_key.split('.')
                hour = int(time_parts[0])
                if hour < 11: hour += 12 # PM logic
                minute = int(time_parts[1])
                day, month, year = map(int, date_str.split('.'))
                race_time = datetime(2000+year, month, day, hour, minute)
            except:
                race_time = datetime.now()
                
            race_name = self.race_meta.get(time_key, {}).get("name", "Unknown Race")
            
            runner_objs = []
            for i, (name, data) in enumerate(runners_dict.items()):
                runner = Runner(
                    id=f"{time_key}_{i+1}",
                    name=name,
                    number=i+1,
                    draw=data.get('draw', 0),
                    jockey=data.get('jockey', 'Unknown'),
                    trainer=data.get('trainer', 'Unknown'),
                    form=data.get('form', ''),
                    official_rating=data.get('official_rating', 0),
                    rpr=data.get('rpr'),
                    ts=data.get('ts'),
                    odds=0.0
                )
                runner_objs.append(runner)
                
            if runner_objs:
                race = Race(
                    id=f"RACE_{date_str}_{time_key}".replace('.', ''),
                    venue="Leopardstown",
                    time=race_time,
                    name=race_name,
                    distance="2m", 
                    going="Soft", 
                    class_rating=1, 
                    surface="Turf",
                    runners=runner_objs
                )
                races.append(race)
                
        return races

def ingest_cluster(file_paths: List[str]) -> List[Race]:
    """
    Ingest a cluster of files and return list of Races.
    """
    parser = RaceCardParser()
    
    ts_files = []
    other_files = []
    
    for path in file_paths:
        text = parser.parse_pdf(path)
        ftype = parser.identify_file_type(os.path.basename(path), text)
        if ftype == "TS":
            ts_files.append((path, text))
        else:
            other_files.append((path, text, ftype))
            
    # Parse TS first as Primary
    for path, text in ts_files:
        parser.parse_ts_card(text, is_primary=True)
        
    # Parse others
    for path, text, ftype in other_files:
        if ftype == "PM":
            parser.parse_pm_card(text)
        elif ftype == "OR":
            # parser.parse_or_card(text)
            pass
            
    return parser.build_races()
