"""
V11 PHASE 3: DECISION & STAKING LAYER
-------------------------------------
Converts probabilities into actionable bets with Kelly Criterion sizing.
"""

from typing import Dict, List, Any
from dataclasses import dataclass

@dataclass
class BetRecommendation:
    runner_id: str
    bet_type: str # BACK, LAY, EW
    stake_units: float
    confidence: str
    reasoning: str

class DecisionEngine:
    def __init__(self, bankroll: float = 1000.0):
        self.bankroll = bankroll
        self.kelly_fraction = 0.25 # Conservative Kelly

    def calculate_kelly_stake(self, prob: float, odds: float) -> float:
        """
        Calculate Kelly Criterion stake size.
        f* = (bp - q) / b
        where b = odds - 1, p = probability, q = 1 - p
        """
        if prob <= 0 or odds <= 1:
            return 0.0
            
        b = odds - 1
        q = 1 - prob
        f_star = (b * prob - q) / b
        
        return max(0.0, f_star * self.kelly_fraction)

    def generate_decision(
        self, 
        meta_brain_output: Dict, 
        market_data: Dict[str, float]
    ) -> List[BetRecommendation]:
        """
        Generate betting decisions based on Meta-Brain probabilities and market odds.
        """
        recommendations = []
        probs = meta_brain_output.get('final_probabilities', {})
        regime = meta_brain_output.get('regime', 'standard')
        
        for runner_id, prob in probs.items():
            odds = market_data.get(runner_id, 0.0)
            if odds <= 1.0:
                continue
                
            # Value detection
            implied_prob = 1.0 / odds
            edge = prob - implied_prob
            
            if edge > 0.05: # 5% edge required
                stake_pct = self.calculate_kelly_stake(prob, odds)
                stake_units = stake_pct * self.bankroll
                
                if stake_units > 0:
                    rec = BetRecommendation(
                        runner_id=runner_id,
                        bet_type="BACK",
                        stake_units=round(stake_units, 2),
                        confidence="HIGH" if edge > 0.1 else "MEDIUM",
                        reasoning=f"Value detected: Model {prob:.2f} vs Market {implied_prob:.2f} (Edge: {edge:.2f}) [{regime} regime]"
                    )
                    recommendations.append(rec)
            
            # Lay logic (Simplified)
            elif edge < -0.15 and odds < 4.0 and regime == "manipulated":
                 rec = BetRecommendation(
                    runner_id=runner_id,
                    bet_type="LAY",
                    stake_units=1.0, # Fixed liability unit
                    confidence="HIGH",
                    reasoning=f"Lay candidate: Overbet in manipulated regime. Model {prob:.2f} vs Market {implied_prob:.2f}"
                )
                 recommendations.append(rec)
                 
        return recommendations
