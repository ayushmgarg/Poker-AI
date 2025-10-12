"""
Expectiminimax AI with determinization for poker.
"""

import random
import time
from typing import Dict, Any, List, Tuple, Optional
from src.ai.base_ai import BasePokerAI
from src.game.card import Card, Rank, Suit

class ExpectiminimaxAI(BasePokerAI):
    """Expectiminimax AI."""
    
    def __init__(self, name: str = "Expectiminimax AI",
                 max_depth: int = 3,
                 determinizations: int = 10):
        super().__init__(name)
        self.max_depth = max_depth
        self.determinizations = determinizations
        self.nodes_explored = 0
    
    def decide(self, game_state: Dict, timeout_seconds: float = 10.0) -> Dict[str, Any]:
        start_time = time.time()
        self.nodes_explored = 0
        
        player = game_state['player']
        call_amount = game_state['call_amount']
        min_raise = game_state['min_raise']
        community_cards = game_state['community_cards']
        
        possible_worlds = self._generate_determinizations(
            player['hole_cards'],
            community_cards,
            self.determinizations
        )
        
        actions = ['fold', 'call', 'raise']
        action_values = {}
        
        for action in actions:
            if action == 'fold':
                action_values[action] = -call_amount if call_amount > 0 else 0
                continue
            
            total_value = 0
            worlds_evaluated = 0
            
            for i, opponent_cards in enumerate(possible_worlds):
                # Strict timeout check
                if time.time() - start_time > timeout_seconds * 0.85:
                    break
                
                det_state = self._create_determinized_state(
                    game_state, 
                    opponent_cards
                )
                
                value = self._expectiminimax(
                    det_state,
                    depth=0,
                    is_maximizing=True,
                    alpha=float('-inf'),
                    beta=float('inf'),
                    action=action,
                    timeout=timeout_seconds,
                    start_time=start_time
                )
                
                total_value += value
                worlds_evaluated += 1
                
                # Report progress every few determinizations
                if (i + 1) % 2 == 0 or i == len(possible_worlds) - 1:
                    progress = f"Determinization {i + 1}/{len(possible_worlds)} | Nodes: {self.nodes_explored:,}"
                    self.report_progress(progress)
            
            if worlds_evaluated > 0:
                action_values[action] = total_value / worlds_evaluated
            else:
                action_values[action] = 0
        best_action = max(action_values.items(), key=lambda x: x[1])[0]
        
        if best_action == 'raise':
            amount = min_raise
        elif best_action == 'call':
            amount = call_amount
        else:
            amount = 0
        
        elapsed = time.time() - start_time
        
        self.last_decision_meta = {
            'action': best_action,
            'nodes_explored': self.nodes_explored,
            'determinizations': len(possible_worlds),
            'time_elapsed': elapsed,
            'action_values': action_values
        }
        
        return {
            'action': best_action,
            'amount': amount,
            'meta': {},
            'reasoning': f'Expectiminimax chose {best_action} (value: {action_values[best_action]:.2f})'
        }
    
    def _generate_determinizations(self, my_cards: List[Card],
                                    community_cards: List[Card],
                                    count: int) -> List[List[Card]]:
        known_cards = set(my_cards + community_cards)
        
        unknown_cards = [
            Card(rank, suit)
            for rank in Rank
            for suit in Suit
            if Card(rank, suit) not in known_cards
        ]
        
        possible_hands = []
        for _ in range(count):
            random.shuffle(unknown_cards)
            possible_hands.append(unknown_cards[:2].copy())
        
        return possible_hands
    
    def _create_determinized_state(self, game_state: Dict,
                                    opponent_cards: List[Card]) -> Dict:
        det_state = game_state.copy()
        det_state['opponent_cards'] = opponent_cards
        return det_state
    
    def _expectiminimax(self, state: Dict, depth: int,
                       is_maximizing: bool, alpha: float, beta: float,
                       action: str, timeout: float, start_time: float) -> float:
        self.nodes_explored += 1
        
        if time.time() - start_time > timeout * 0.9:
            return self._evaluate_state(state, action)
        
        if depth >= self.max_depth:
            return self._evaluate_state(state, action)
        
        if is_maximizing:
            max_value = float('-inf')
            
            for next_action in ['call', 'raise']:
                value = self._expectiminimax(
                    state, depth + 1, False,
                    alpha, beta, next_action,
                    timeout, start_time
                )
                max_value = max(max_value, value)
                alpha = max(alpha, value)
                
                if beta <= alpha:
                    break
            
            return max_value
        else:
            min_value = float('inf')
            
            for next_action in ['fold', 'call', 'raise']:
                value = self._expectiminimax(
                    state, depth + 1, True,
                    alpha, beta, next_action,
                    timeout, start_time
                )
                min_value = min(min_value, value)
                beta = min(beta, value)
                
                if beta <= alpha:
                    break
            
            return min_value
    
    def _evaluate_state(self, state: Dict, action: str) -> float:
        player = state['player']
        pot = state['pot']
        call_amount = state['call_amount']
        
        if action == 'fold':
            return -call_amount
        elif action == 'call':
            return pot * 0.5 - call_amount
        elif action == 'raise':
            return pot * 0.6 - call_amount * 1.5
        
        return 0.0
    
    def explain(self) -> str:
        meta = self.last_decision_meta
        
        explanation = "╔═══════════════════════════════════════╗\n"
        explanation += "║     EXPECTIMINIMAX SEARCH ANALYSIS    ║\n"
        explanation += "╚═══════════════════════════════════════╝\n\n"
        
        explanation += f"🔍 Search Parameters:\n"
        explanation += f"   Max depth: {self.max_depth} levels\n"
        explanation += f"   Nodes explored: {meta.get('nodes_explored', 0):,}\n"
        explanation += f"   Determinizations: {meta.get('determinizations', 0)}\n"
        explanation += f"   Time: {meta.get('time_elapsed', 0):.3f}s\n"
        
        if meta.get('nodes_explored', 0) > 0:
            nodes_per_sec = meta.get('nodes_explored', 0) / max(meta.get('time_elapsed', 0.001), 0.001)
            explanation += f"   Speed: {nodes_per_sec:,.0f} nodes/sec\n"
        
        values = meta.get('action_values', {})
        if values:
            explanation += f"\n📊 EXPECTED VALUES:\n"
            sorted_values = sorted(values.items(), key=lambda x: x[1], reverse=True)
            
            max_abs_val = max(abs(v) for v in values.values()) if values.values() else 1
            
            for action, value in sorted_values:
                percentage = (value / max_abs_val * 100) if max_abs_val > 0 else 0
                bar_length = int(abs(percentage) / 100 * 25)
                bar = '█' * bar_length + '░' * (25 - bar_length)
                
                icon = "🏆" if action == sorted_values[0][0] else "  "
                sign = '+' if value >= 0 else ''
                explanation += f"   {icon} {action.upper():8} {sign}{value:7.2f} [{bar}]\n"
            
            best_action = sorted_values[0][0]
            best_value = sorted_values[0][1]
            explanation += f"\n🎯 OPTIMAL ACTION: {best_action.upper()}\n"
            explanation += f"   Expected value: {best_value:+.2f}\n"
            
            if best_value > 0:
                explanation += f"   Status: ✅ Positive expectation\n"
            elif best_value < 0:
                explanation += f"   Status: ⚠️  Negative expectation\n"
            else:
                explanation += f"   Status: ➖ Neutral\n"
        
        return explanation