import random
import time
from typing import Dict, Any, List, Set
from src.ai.base_ai import BasePokerAI
from src.game.card import Card, Deck, Rank, Suit
from src.game.hand_evaluator import HandEvaluator

class MonteCarloAI(BasePokerAI):
    """Monte Carlo simulation AI."""
    
    def __init__(self, name: str = "Monte Carlo AI", 
                 default_simulations: int = 1000,
                 confidence_threshold: float = 0.02):
        super().__init__(name)
        self.default_simulations = default_simulations
        self.confidence_threshold = confidence_threshold
    
    def decide(self, game_state: Dict, timeout_seconds: float = 10.0) -> Dict[str, Any]:
        start_time = time.time()
        
        player = game_state['player']
        opponent = game_state['opponent']
        pot = game_state['pot']
        call_amount = game_state['call_amount']
        min_raise = game_state['min_raise']
        community_cards = game_state['community_cards']
        
        win_prob, simulations_run = self._simulate_win_probability(
            player['hole_cards'],
            community_cards,
            timeout_seconds,
            start_time
        )
        
        elapsed = time.time() - start_time
        
        pot_odds = 0.0
        if call_amount > 0:
            pot_odds = call_amount / (pot + call_amount)
        
        decision = self._make_decision_from_probability(
            win_prob,
            pot_odds,
            call_amount,
            min_raise,
            player['chips']
        )
        
        # IMPORTANT: Always set last_decision_meta BEFORE returning
        self.last_decision_meta = {
            'win_probability': win_prob,
            'simulations': simulations_run,
            'time_elapsed': elapsed,
            'pot_odds': pot_odds,
            'reasoning': decision['reasoning'],
            'action': decision['action'],
            'pot': pot,
            'call_amount': call_amount
        }
        
        return decision
    
    def _simulate_win_probability(self, hole_cards: List[Card],
                                   community_cards: List[Card],
                                   timeout_seconds: float,
                                   start_time: float) -> tuple:
        if len(community_cards) < 3:
            return (self._preflop_win_estimate(hole_cards), 0)
        
        wins = 0
        ties = 0
        simulations = 0
        evaluator = HandEvaluator()
        
        known_cards = set(hole_cards + community_cards)
        
        remaining_cards = [
            Card(rank, suit)
            for rank in Rank
            for suit in Suit
            if Card(rank, suit) not in known_cards
        ]
        
        cards_needed = 5 - len(community_cards)
        
        target_sims = self.default_simulations
        
        for sim in range(target_sims):
            # Strict timeout check
            if time.time() - start_time > timeout_seconds * 0.9:
                break
            
            random.shuffle(remaining_cards)
            
            simulated_community = community_cards + remaining_cards[:cards_needed]
            
            opponent_cards = remaining_cards[cards_needed:cards_needed + 2]
            
            my_rank, my_tie, _ = evaluator.best_hand(hole_cards, simulated_community)
            opp_rank, opp_tie, _ = evaluator.best_hand(opponent_cards, simulated_community)
            
            result = evaluator.compare_hands(my_rank, my_tie, opp_rank, opp_tie)
            
            if result > 0:
                wins += 1
            elif result == 0:
                ties += 1
            
            simulations += 1
            
            # Report progress every 100 simulations
            if simulations % 100 == 0:
                win_rate = (wins + ties * 0.5) / simulations
                progress = f"Simulations: {simulations}/{target_sims} | Win rate: {win_rate:.1%}"
                self.report_progress(progress)
            
            if simulations >= 100 and simulations % 50 == 0:
                current_win_rate = (wins + ties * 0.5) / simulations
                std_err = (current_win_rate * (1 - current_win_rate) / simulations) ** 0.5
                if std_err < self.confidence_threshold:
                    break
        
        if simulations == 0:
            return (0.5, 0)
        
        win_probability = (wins + ties * 0.5) / simulations
        return (win_probability, simulations)
    
    def _preflop_win_estimate(self, hole_cards: List[Card]) -> float:
        if len(hole_cards) != 2:
            return 0.5
        
        card1, card2 = hole_cards
        rank1, rank2 = card1.rank.value, card2.rank.value
        high_rank = max(rank1, rank2)
        low_rank = min(rank1, rank2)
        is_pair = rank1 == rank2
        is_suited = card1.suit == card2.suit
        
        if is_pair:
            if high_rank >= 13:
                return 0.85
            elif high_rank >= 10:
                return 0.75
            else:
                return 0.55 + (high_rank - 2) * 0.02
        
        if high_rank == 14:
            if low_rank >= 12:
                return 0.67 if is_suited else 0.65
            elif low_rank >= 10:
                return 0.62 if is_suited else 0.58
            else:
                return 0.55 if is_suited else 0.52
        
        if high_rank >= 11 and low_rank >= 10:
            return 0.60 if is_suited else 0.57
        
        return 0.50
    
    def _make_decision_from_probability(self, win_prob: float, pot_odds: float,
                                        call_amount: int, min_raise: int,
                                        chips: int) -> Dict[str, Any]:
        
        if call_amount == 0:
            if win_prob >= 0.65:
                raise_amount = min(min_raise, chips)
                return {
                    'action': 'raise' if raise_amount > 0 else 'check',
                    'amount': raise_amount,
                    'meta': {},
                    'reasoning': f'Win prob {win_prob:.1%} - betting for value'
                }
            else:
                return {
                    'action': 'check',
                    'amount': 0,
                    'meta': {},
                    'reasoning': f'Win prob {win_prob:.1%} - checking'
                }
        
        if win_prob > pot_odds + 0.05:
            if win_prob >= 0.75:
                raise_amount = min(min_raise, chips)
                if raise_amount > call_amount:
                    return {
                        'action': 'raise',
                        'amount': raise_amount,
                        'meta': {},
                        'reasoning': f'Win prob {win_prob:.1%} >> pot odds {pot_odds:.1%} - raising'
                    }
            
            return {
                'action': 'call',
                'amount': call_amount,
                'meta': {},
                'reasoning': f'Win prob {win_prob:.1%} > pot odds {pot_odds:.1%} - calling'
            }
        
        return {
            'action': 'fold',
            'amount': 0,
            'meta': {},
            'reasoning': f'Win prob {win_prob:.1%} < pot odds {pot_odds:.1%} - folding'
        }
    
    def explain(self) -> str:
        meta = self.last_decision_meta
        
        explanation = "╔═══════════════════════════════════════╗\n"
        explanation += "║    MONTE CARLO SIMULATION ANALYSIS    ║\n"
        explanation += "╚═══════════════════════════════════════╝\n\n"
        
        win_prob = meta.get('win_probability', 0)
        explanation += f"📊 WIN PROBABILITY: {win_prob:.1%}\n"
        
        # Visual bar
        bar_length = int(win_prob * 30)
        bar = '█' * bar_length + '░' * (30 - bar_length)
        explanation += f"   [{bar}]\n\n"
        
        explanation += f"🎲 Simulations: {meta.get('simulations', 0):,}\n"
        explanation += f"⏱️  Time: {meta.get('time_elapsed', 0):.3f}s\n"
        
        if meta.get('simulations', 0) > 0:
            sims_per_sec = meta.get('simulations', 0) / max(meta.get('time_elapsed', 0.001), 0.001)
            explanation += f"⚡ Speed: {sims_per_sec:,.0f} sims/sec\n"
        
        pot_odds = meta.get('pot_odds', 0)
        call_amount = meta.get('call_amount', 0)
        
        if pot_odds > 0:
            explanation += f"\n💰 POT ODDS ANALYSIS\n"
            explanation += f"   Required equity: {pot_odds:.1%}\n"
            explanation += f"   Our win rate:    {win_prob:.1%}\n"
            explanation += f"   Call amount:     ${call_amount}\n"
            
            diff = win_prob - pot_odds
            if diff > 0.05:
                explanation += f"   ✅ Edge: +{diff:.1%} (PROFITABLE CALL)\n"
            elif diff > 0:
                explanation += f"   ⚠️  Edge: +{diff:.1%} (Marginal)\n"
            else:
                explanation += f"   ❌ Edge: {diff:.1%} (UNPROFITABLE)\n"
        
        explanation += f"\n🎯 DECISION\n"
        explanation += f"   Action: {meta.get('action', 'N/A').upper()}\n"
        explanation += f"   Logic: {meta.get('reasoning', 'N/A')}\n"
        
        return explanation