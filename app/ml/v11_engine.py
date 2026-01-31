"""
V11 ENGINE: UNIFIED PREDICTION PIPELINE
---------------------------------------
Integrates all 4 phases into a single callable engine.
"""

from typing import Dict, Any
from sqlalchemy.orm import Session
from .v11_phase2_meta_brain import SQPEMetaBrain
from .v11_phase3_decision import DecisionEngine
from .v11_phase4_learning import LearningLoop
# Assuming Phase 1 is v11_signal_engines.py or similar

class V11Engine:
    def __init__(self, db_session: Session):
        self.meta_brain = SQPEMetaBrain()
        self.decision_engine = DecisionEngine()
        self.learning_loop = LearningLoop(db_session)
        
    def run_pipeline(
        self, 
        race_data: Dict, 
        oracle_dossier: Dict, 
        base_model_probs: Dict[str, float],
        market_data: Dict[str, float]
    ) -> Dict[str, Any]:
        """
        Run the full V11 prediction pipeline.
        """
        # Phase 2: Meta-Brain Synthesis
        meta_output = self.meta_brain.synthesize_signals(
            base_model_probs, 
            oracle_dossier, 
            {} # VETP links would be passed here
        )
        
        # Phase 3: Decision Making
        decisions = self.decision_engine.generate_decision(
            meta_output, 
            market_data
        )
        
        return {
            "meta_brain": meta_output,
            "decisions": [d.__dict__ for d in decisions]
        }
        
    def close_loop(self, race_id: str, prediction: Dict, result: Dict):
        """
        Run Phase 4: Learning Loop
        """
        return self.learning_loop.process_result(race_id, prediction, result)
