"""
Monte Carlo Tree Search AI adapted for poker.
"""

import random
import time
import math
from typing import Dict, Any, List, Optional
from src.ai.base_ai import BasePokerAI
from src.game.card import Card, Rank, Suit
from src.game.hand_evaluator import HandEvaluator

class MCTSNode:
    """Node in the MCTS tree."""
    
    def __init__(self, action: Optional[str] = None, parent: Optional['MCTSNode'] = None):
        self.action = action
        self.parent = parent
        self.children: List['MCTSNode'] = []
        self.visits = 0
        self.value = 0.0
        self.untried_actions: List[str] = ['fold', 'call', 'raise']
        
        if parent is None:
            self.untried_actions = ['call', 'raise']
    
    def is_fully_expanded(self) -> bool:
        return len(self.untried_actions) == 0
    
    def best_child(self, exploration_constant: float = 1.41) -> 'MCTSNode':
        best_score = float('-inf')
        best_child = None
        
        for child in self.children:
            if child.visits == 0:
                uct_score = float('inf')
            else:
                exploit = child.value / child.visits
                explore = exploration_constant * math.sqrt(math.log(self.visits) / child.visits)
                uct_score = exploit + explore
            
            if uct_score > best_score:
                best_score = uct_score
                best_child = child
        
        return best_child
    
    def most_visited_child(self) -> 'MCTSNode':
        return max(self.children, key=lambda c: c.visits)

class MCTSAI(BasePokerAI):
    """MCTS AI for poker."""
    
    def __init__(self, name: str = "MCTS AI",
                 iterations: int = 1000,
                 exploration_constant: float = 1.41,
                 determinizations: int = 5):
        super().__init__(name)
        self.iterations = iterations
        self.exploration_constant = exploration_constant
        self.determinizations = determinizations
    
    def decide(self, game_state: Dict, timeout_seconds: float = 10.0) -> Dict[str, Any]:
        start_time = time.time()

        player = game_state['player']
        call_amount = game_state['call_amount']
        min_raise = game_state['min_raise']
        pot = game_state['pot']
        community_cards = game_state['community_cards']

        # Card-aware inputs, computed once and fed into the rollouts
        win_prob = self._estimate_win_probability(player['hole_cards'], community_cards)
        pot_odds = call_amount / (pot + call_amount) if call_amount > 0 else 0.0

        action_scores = {'fold': 0.0, 'call': 0.0, 'raise': 0.0}
        total_iterations = 0
        last_root_visits = 0

        for det_idx in range(self.determinizations):
            if time.time() - start_time > timeout_seconds * 0.9:
                break

            root = MCTSNode()
            # Only allow folding at the root when there is actually a bet to face
            # (folding when a free check is available is always wrong).
            root.untried_actions = ['fold', 'call', 'raise'] if call_amount > 0 else ['call', 'raise']
            iters_for_this_det = min(
                self.iterations,
                int((timeout_seconds - (time.time() - start_time)) * 100)
            )

            for iter_num in range(iters_for_this_det):
                if time.time() - start_time > timeout_seconds * 0.85:
                    break

                node = self._select_and_expand(root, game_state)
                reward = self._simulate(node, win_prob, pot_odds)
                self._backpropagate(node, reward)

                total_iterations += 1

                # Report progress every 100 iterations
                if total_iterations % 100 == 0:
                    progress = f"MCTS Iterations: {total_iterations} | Root visits: {root.visits}"
                    self.report_progress(progress)

            if root.children:
                last_root_visits = root.visits
                # Accumulate every root action's average value so the final
                # comparison reflects all options, not just the most-visited one.
                for child in root.children:
                    action_scores[child.action] += child.value / max(child.visits, 1)

        best_action = max(action_scores.items(), key=lambda x: x[1])[0]

        if best_action == 'raise':
            amount = min_raise
        elif best_action == 'call':
            amount = call_amount
        else:
            amount = 0

        elapsed = time.time() - start_time

        # IMPORTANT: Always set last_decision_meta BEFORE returning
        self.last_decision_meta = {
            'action': best_action,
            'iterations': total_iterations,
            'determinizations': self.determinizations,
            'time_elapsed': elapsed,
            'action_scores': action_scores,
            'total_visits': last_root_visits
        }

        return {
            'action': best_action,
            'amount': amount,
            'meta': {},
            'reasoning': f'MCTS chose {best_action} after {total_iterations} iterations (score: {action_scores[best_action]:.3f})'
        }

    def _estimate_win_probability(self, hole_cards: List[Card],
                                  community_cards: List[Card]) -> float:
        """Quick Monte Carlo estimate of win probability vs a random hand."""
        evaluator = HandEvaluator()
        known = set(list(hole_cards) + list(community_cards))
        deck = [Card(rank, suit) for rank in Rank for suit in Suit
                if Card(rank, suit) not in known]

        cards_needed = 5 - len(community_cards)
        simulations = 120
        score = 0.0

        for _ in range(simulations):
            random.shuffle(deck)
            board = list(community_cards) + deck[:cards_needed]
            opponent = deck[cards_needed:cards_needed + 2]

            my_rank, my_tie, _ = evaluator.best_hand(list(hole_cards), board)
            opp_rank, opp_tie, _ = evaluator.best_hand(opponent, board)
            result = evaluator.compare_hands(my_rank, my_tie, opp_rank, opp_tie)

            score += 1.0 if result > 0 else (0.5 if result == 0 else 0.0)

        return score / simulations
    
    def _select_and_expand(self, node: MCTSNode, game_state: Dict) -> MCTSNode:
        while True:
            if not node.is_fully_expanded():
                action = random.choice(node.untried_actions)
                node.untried_actions.remove(action)
                child = MCTSNode(action, parent=node)
                node.children.append(child)
                return child
            elif node.children:
                node = node.best_child(self.exploration_constant)
            else:
                return node
    
    def _simulate(self, node: MCTSNode, win_prob: float, pot_odds: float) -> float:
        actions = []
        current = node
        while current.parent is not None:
            actions.insert(0, current.action)
            current = current.parent

        # Folding forfeits the hand: neutral baseline (we lose nothing further).
        if 'fold' in actions:
            return 0.5

        # Reward is driven by the actual hand: positive edge (win_prob over the
        # equity the pot demands) pushes the value above the fold baseline.
        # Scaled so the raise bonus below stays meaningful before clamping.
        reward = 0.5 + 0.5 * (win_prob - pot_odds)

        # Raising is rewarded with strong hands and penalised with weak ones.
        if 'raise' in actions:
            reward += (win_prob - 0.5) * 0.3

        return max(0.0, min(1.0, reward))
    
    def _backpropagate(self, node: MCTSNode, reward: float) -> None:
        while node is not None:
            node.visits += 1
            node.value += reward
            node = node.parent
    
    def explain(self) -> str:
        meta = self.last_decision_meta
        
        explanation = "╔═══════════════════════════════════════╗\n"
        explanation += "║   MONTE CARLO TREE SEARCH ANALYSIS    ║\n"
        explanation += "╚═══════════════════════════════════════╝\n\n"
        
        explanation += f"🌳 Tree Statistics:\n"
        explanation += f"   Total iterations: {meta.get('iterations', 0):,}\n"
        explanation += f"   Determinizations: {meta.get('determinizations', 0)}\n"
        explanation += f"   Root visits: {meta.get('total_visits', 0):,}\n"
        explanation += f"   Time: {meta.get('time_elapsed', 0):.3f}s\n"
        
        if meta.get('iterations', 0) > 0:
            iters_per_sec = meta.get('iterations', 0) / max(meta.get('time_elapsed', 0.001), 0.001)
            explanation += f"   Speed: {iters_per_sec:,.0f} iter/sec\n"
        
        scores = meta.get('action_scores', {})
        if scores:
            explanation += f"\n📈 ACTION EVALUATION:\n"
            sorted_scores = sorted(scores.items(), key=lambda x: x[1], reverse=True)
            
            max_score = max(scores.values()) if scores.values() else 1
            
            for action, score in sorted_scores:
                percentage = (score / max_score * 100) if max_score > 0 else 0
                bar_length = int(percentage / 100 * 25)
                bar = '█' * bar_length + '░' * (25 - bar_length)
                
                icon = "🏆" if action == sorted_scores[0][0] else "  "
                explanation += f"   {icon} {action.upper():8} {score:6.3f} [{bar}] {percentage:.0f}%\n"
            
            best_action = sorted_scores[0][0]
            explanation += f"\n🎯 SELECTED ACTION: {best_action.upper()}\n"
            explanation += f"   Confidence: {sorted_scores[0][1]:.3f}\n"
        
        return explanation