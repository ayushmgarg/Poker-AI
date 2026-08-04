import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import time
import threading
from typing import Optional, Dict

from src.game.poker_game import PokerGame, BettingRound
from src.game.player import Player
from src.ai.rule_based_ai import RuleBasedAI
from src.ai.monte_carlo_ai import MonteCarloAI
from src.ai.mcts_ai import MCTSAI
from src.ai.expectiminimax_ai import ExpectiminimaxAI
from src.utils.logger import GameLogger
from src.utils.timer import Timer
from src.ai.hybrid_adaptive_ai import HybridAdaptiveAI

class PokerGUI:
    """Main poker GUI application."""
    
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Poker AI - Texas Hold'em")
        self.root.geometry("1200x800")
        
        self.game: Optional[PokerGame] = None
        self.human_player: Optional[Player] = None
        self.ai_player: Optional[Player] = None
        self.current_ai = None
        self.logger = GameLogger()
        self.timer = Timer()
        self.is_first_hand = True
        
        self.ai_algorithms = {
            "Rule-Based": RuleBasedAI(),
            "Monte Carlo": MonteCarloAI(default_simulations=1000),
            "MCTS": MCTSAI(iterations=500),
            "Expectiminimax": ExpectiminimaxAI(max_depth=3),
            "Hybrid Adaptive": HybridAdaptiveAI()
        }
        self.selected_ai_name = "Hybrid Adaptive"
        self.timeout_seconds = 10.0
        self.show_ai_reasoning = True
        self.theme = "light"
        
        self.waiting_for_player = False
        self.action_buttons_enabled = False
        self._ai_generation = 0  # invalidates in-flight AI thinking on game reset

        self._create_ui()
        self._initialize_game()
    
    def _create_ui(self):
        style = ttk.Style()
        style.theme_use('clam')
        
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(1, weight=1)
        
        self._create_menu_bar()
        
        left_panel = ttk.LabelFrame(main_frame, text="Poker Table", padding="10")
        left_panel.grid(row=0, column=0, rowspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), padx=5)
        self._create_table_view(left_panel)
        
        center_panel = ttk.LabelFrame(main_frame, text="Your Hand", padding="10")
        center_panel.grid(row=0, column=1, sticky=(tk.W, tk.E, tk.N, tk.S), padx=5)
        self._create_player_area(center_panel)
        
        right_panel = ttk.LabelFrame(main_frame, text="AI Decision Analysis", padding="10")
        right_panel.grid(row=0, column=2, rowspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), padx=5)
        self._create_ai_panel(right_panel)
        
        bottom_panel = ttk.LabelFrame(main_frame, text="Game Log", padding="10")
        bottom_panel.grid(row=1, column=1, sticky=(tk.W, tk.E, tk.N, tk.S), padx=5, pady=5)
        self._create_log_panel(bottom_panel)
    
    def _create_menu_bar(self):
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        game_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Game", menu=game_menu)
        game_menu.add_command(label="New Game", command=self._new_game)
        game_menu.add_command(label="Settings", command=self._show_settings)
        game_menu.add_separator()
        game_menu.add_command(label="Exit", command=self.root.quit)
        
        ai_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="AI", menu=ai_menu)
        for ai_name in self.ai_algorithms.keys():
            ai_menu.add_command(
                label=f"Switch to {ai_name}",
                command=lambda name=ai_name: self._switch_ai(name)
            )
        
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Help", menu=help_menu)
        help_menu.add_command(label="About", command=self._show_about)
    
    def _create_table_view(self, parent):
        self.community_frame = ttk.Frame(parent)
        self.community_frame.pack(pady=10)
        
        ttk.Label(self.community_frame, text="Community Cards:", 
                 font=('Arial', 12, 'bold')).pack()
        
        self.community_cards_labels = []
        cards_container = ttk.Frame(self.community_frame)
        cards_container.pack()
        
        for i in range(5):
            label = ttk.Label(cards_container, text="[ ]", font=('Courier', 16),
                            relief=tk.RAISED, padding=5)
            label.pack(side=tk.LEFT, padx=5)
            self.community_cards_labels.append(label)
        
        pot_frame = ttk.Frame(parent)
        pot_frame.pack(pady=20)
        
        ttk.Label(pot_frame, text="POT:", font=('Arial', 14, 'bold')).pack()
        self.pot_label = ttk.Label(pot_frame, text="$0", 
                                   font=('Arial', 20, 'bold'),
                                   foreground='green')
        self.pot_label.pack()
        
        opponent_frame = ttk.LabelFrame(parent, text="Opponent (AI)", padding="10")
        opponent_frame.pack(pady=10, fill=tk.X)
        
        self.ai_chips_label = ttk.Label(opponent_frame, text="Chips: $1000",
                                       font=('Arial', 11))
        self.ai_chips_label.pack()
        
        self.ai_bet_label = ttk.Label(opponent_frame, text="Current bet: $0",
                                     font=('Arial', 10))
        self.ai_bet_label.pack()
        
        self.opponent_read_label = ttk.Label(
            opponent_frame, 
            text="",
            font=('Arial', 9, 'italic'),
            foreground='blue'
        )
        self.opponent_read_label.pack(pady=2)

        self.ai_cards_label = ttk.Label(opponent_frame, text="🂠 🂠",
                                       font=('Arial', 20))
        self.ai_cards_label.pack(pady=5)
    
    def _create_player_area(self, parent):
        info_frame = ttk.Frame(parent)
        info_frame.pack(pady=5)
        
        self.player_chips_label = ttk.Label(info_frame, text="Your chips: $1000",
                                           font=('Arial', 12, 'bold'))
        self.player_chips_label.pack()
        
        self.player_bet_label = ttk.Label(info_frame, text="Current bet: $0",
                                         font=('Arial', 10))
        self.player_bet_label.pack()
        
        hand_frame = ttk.Frame(parent)
        hand_frame.pack(pady=10)
        
        ttk.Label(hand_frame, text="Your Hand:", font=('Arial', 11)).pack()
        
        self.player_cards_frame = ttk.Frame(hand_frame)
        self.player_cards_frame.pack()
        
        self.player_card_labels = []
        for i in range(2):
            label = ttk.Label(self.player_cards_frame, text="[ ]",
                            font=('Courier', 18, 'bold'),
                            relief=tk.RAISED, padding=10)
            label.pack(side=tk.LEFT, padx=5)
            self.player_card_labels.append(label)
        
        self.hand_strength_label = ttk.Label(parent, text="",
                                            font=('Arial', 10, 'italic'))
        self.hand_strength_label.pack(pady=5)
        
        self.timer_label = ttk.Label(parent, text="Time remaining: --",
                                    font=('Arial', 10))
        self.timer_label.pack(pady=5)
        
        button_frame = ttk.Frame(parent)
        button_frame.pack(pady=15)
        
        self.fold_button = ttk.Button(button_frame, text="Fold (F)",
                                      command=lambda: self._player_action('fold'),
                                      width=12)
        self.fold_button.pack(side=tk.LEFT, padx=5)
        
        self.call_button = ttk.Button(button_frame, text="Call (C)",
                                      command=self._call_check_action,
                                      width=12)
        self.call_button.pack(side=tk.LEFT, padx=5)
        
        self.raise_button = ttk.Button(button_frame, text="Raise (R)",
                                       command=self._show_raise_dialog,
                                       width=12)
        self.raise_button.pack(side=tk.LEFT, padx=5)
        
        self.root.bind('<Key-f>', lambda e: self._player_action('fold'))
        self.root.bind('<Key-c>', lambda e: self._call_check_action())
        self.root.bind('<Key-r>', lambda e: self._show_raise_dialog())
        
        self._disable_action_buttons()
    
    def _create_ai_panel(self, parent):
        self.ai_name_label = ttk.Label(parent, text="Current AI: Rule-Based",
                                       font=('Arial', 11, 'bold'))
        self.ai_name_label.pack(pady=5)
        
        self.ai_decision_text = tk.Text(parent, height=20, width=35,
                                       wrap=tk.WORD, font=('Courier', 9))
        self.ai_decision_text.pack(pady=10, fill=tk.BOTH, expand=True)
        
        scrollbar = ttk.Scrollbar(parent, command=self.ai_decision_text.yview)
        self.ai_decision_text.config(yscrollcommand=scrollbar.set)
    
    def _create_log_panel(self, parent):
        self.log_text = tk.Text(parent, height=10, width=60,
                               wrap=tk.WORD, font=('Courier', 9))
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        scrollbar = ttk.Scrollbar(parent, command=self.log_text.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.log_text.config(yscrollcommand=scrollbar.set)
    
    def _initialize_game(self):
        self.human_player = Player("You", chips=1000, is_ai=False)
        self.ai_player = Player("AI", chips=1000, is_ai=True)
        self.game = PokerGame(self.human_player, self.ai_player,
                             small_blind=10, big_blind=20)
        self.current_ai = self.ai_algorithms[self.selected_ai_name]
        
        self._log_message("Welcome to Poker AI!")
        self._log_message(f"AI opponent: {self.selected_ai_name}")
        self._start_new_hand()
    
    def _start_new_hand(self):
        # Check if either player is out of chips (skip on first hand)
        if not self.is_first_hand:
            if self.human_player.chips <= 0 or self.ai_player.chips <= 0:
                return
        
        # IMPORTANT: Hide AI cards at start of hand
        self.ai_cards_label.config(text="🂠 🂠")
        
        self.game.start_new_hand()
        self._update_display()
        self._log_message("\n=== NEW HAND ===")
        self._log_message(f"Blinds posted: SB ${self.game.small_blind}, BB ${self.game.big_blind}")
        
        self._next_action()
    
    def _next_action(self):
        if self.game.is_betting_round_complete():
            self._update_display()
            
            # Check if we need to advance to next round
            continues = self.game.advance_to_next_round()
            
            if not continues:
                self._showdown()
                return
            else:
                # Log new round and show cards
                round_name = self.game.current_round.value.upper()
                self._log_message(f"\n--- {round_name} ---")
                
                # Show the newly dealt cards
                if self.game.current_round.value == 'flop':
                    cards_str = ' '.join(str(c) for c in self.game.community_cards[:3])
                    self._log_message(f"Flop: {cards_str}")
                    delay = 1200
                elif self.game.current_round.value == 'turn':
                    if len(self.game.community_cards) >= 4:
                        self._log_message(f"Turn: {str(self.game.community_cards[3])}")
                    delay = 1200
                elif self.game.current_round.value == 'river':
                    if len(self.game.community_cards) >= 5:
                        self._log_message(f"River: {str(self.game.community_cards[4])}")
                    delay = 1500  # longer delay for river to ensure visibility
                else:
                    delay = 1000
                
                self._update_display()
                
                # Delay before next action (longer for river)
                self.root.after(delay, self._continue_betting)
                return
        
        current_player = self.game.get_current_player()
        
        if current_player.is_ai:
            self._ai_turn()
        else:
            self._player_turn()
    
    def _continue_betting(self):
        """Continue to next betting action after round transition."""
        current_player = self.game.get_current_player()
        
        if current_player.is_ai:
            self._ai_turn()
        else:
            self._player_turn()
    
    def _player_turn(self):
        self.waiting_for_player = True
        self._enable_action_buttons()
        self._log_message("Your turn...")
        
        self.timer.start(self.timeout_seconds)
        self._update_timer()
    
    def _update_timer(self):
        if not self.waiting_for_player:
            return
        
        remaining = self.timer.remaining()
        if remaining <= 0:
            self._log_message("Time's up! Auto-folding...")
            self._player_action('fold')
            return
        
        self.timer_label.config(text=f"Time remaining: {remaining:.1f}s")
        self.root.after(100, self._update_timer)
    
    def _ai_turn(self):
        """AI's turn - runs the decision in a background thread so the GUI stays
        responsive and progress/analysis update live as the AI thinks."""
        self._log_message("AI is thinking...")
        self._update_display()

        # Show an immediate live "thinking" state in the analysis panel
        if self.show_ai_reasoning:
            self.ai_decision_text.delete(1.0, tk.END)
            self.ai_decision_text.insert(1.0, f"Algorithm: {self.current_ai.get_algorithm_name()}\n")
            self.ai_decision_text.insert(tk.END, "Status: Thinking...\n")

        generation = self._ai_generation

        # Progress updates from the worker thread are marshalled to the main thread
        def progress_callback(message: str):
            self.root.after(0, lambda: self._update_ai_progress(message))

        self.current_ai.set_progress_callback(progress_callback)

        # Snapshot the state the AI needs on the main thread before threading out
        game_state = self.game.get_game_state_for_player(1)

        def worker():
            result = {}
            start_time = time.time()
            try:
                result['decision'] = self.current_ai.decide(game_state, self.timeout_seconds)
            except Exception as e:
                result['error'] = e
                import traceback
                traceback.print_exc()  # Full error to console for debugging
            result['elapsed'] = time.time() - start_time
            # Hand back to the main thread for all game/UI mutation
            self.root.after(0, lambda: self._finish_ai_turn(result, generation))

        threading.Thread(target=worker, daemon=True).start()

    def _finish_ai_turn(self, result: Dict, generation: int):
        """Apply the AI's decision on the main thread after the worker finishes."""
        self.current_ai.set_progress_callback(None)

        # Ignore stale results (e.g. a New Game started while the AI was thinking)
        if generation != self._ai_generation:
            return

        elapsed = result.get('elapsed', 0)
        action = 'fold'
        amount = 0

        if 'error' in result:
            self._log_message(f"AI error: {str(result['error'])}. Auto-folding...")
        elif elapsed > self.timeout_seconds * 1.1:  # 10% grace period
            self._log_message(f"AI timeout ({elapsed:.2f}s > {self.timeout_seconds}s)! Auto-folding...")
        else:
            decision = result.get('decision', {})
            action = decision.get('action', 'fold')
            amount = decision.get('amount', 0)

            # Normalize call/check action based on game state
            call_amount = self.game.get_call_amount(self.ai_player)
            if action == 'call' and call_amount == 0:
                action = 'check'
                amount = 0
            elif action == 'check' and call_amount > 0:
                action = 'call'
                amount = call_amount

            # Validate action exists
            if not action or action not in ['fold', 'check', 'call', 'raise']:
                self._log_message(f"AI returned invalid action '{action}'. Auto-folding...")
                action = 'fold'
                amount = 0

            if self.show_ai_reasoning:
                try:
                    reasoning = self.current_ai.explain()
                    self._display_ai_reasoning(reasoning, elapsed)
                except Exception as explain_error:
                    self._log_message(f"Could not get AI explanation: {explain_error}")
                    basic_info = f"Action: {action.upper()}\nTime: {elapsed:.3f}s"
                    self._display_ai_reasoning(basic_info, elapsed)

        # Process the action
        success, message = self.game.process_action(self.ai_player, action, amount)

        if success:
            self._log_message(f"AI: {message} (took {elapsed:.2f}s)")
        else:
            # If action failed, force fold
            self._log_message(f"AI action '{action}' failed: {message}. Force folding...")
            success, message = self.game.process_action(self.ai_player, 'fold', 0)
            self._log_message(f"AI: {message}")

        self._update_display()

        # Switch to other player and continue
        self.game.current_player_idx = 1 - self.game.current_player_idx
        self.root.after(800, self._next_action)

    def _call_check_action(self):
        """Handle call/check button - determines correct action based on game state."""
        if not self.waiting_for_player:
            return
        
        call_amount = self.game.get_call_amount(self.human_player)
        if call_amount == 0:
            self._player_action('check', 0)
        else:
            self._player_action('call', call_amount)
    
    def _player_action(self, action: str, amount: int = 0):
        if not self.waiting_for_player:
            return
        
        self.timer.stop()
        self.waiting_for_player = False
        self._disable_action_buttons()
        
        # Amount is already set correctly by the calling function
        pass
        
        success, message = self.game.process_action(self.human_player, action, amount)
        
        if success:
            if isinstance(self.current_ai, HybridAdaptiveAI):
                self.current_ai.opponent_actions.append(action)
                
                # Update opponent metrics
                if action == 'raise':
                    self.current_ai.opponent_aggression = min(1.0, 
                        self.current_ai.opponent_aggression * 0.9 + 0.1)
                elif action == 'fold':
                    self.current_ai.opponent_fold_rate = min(1.0,
                        self.current_ai.opponent_fold_rate * 0.9 + 0.1)
                else:  # call or check
                    self.current_ai.opponent_aggression = max(0.0,
                        self.current_ai.opponent_aggression * 0.95)
            self._log_message(f"You: {message}")
            self._update_display()
            
            self.game.current_player_idx = 1 - self.game.current_player_idx
            self.root.after(500, self._next_action)
        else:
            self._log_message(f"Invalid action: {message}")
            self.waiting_for_player = True
            self._enable_action_buttons()
    
    def _show_raise_dialog(self):
        if not self.waiting_for_player:
            return
        
        min_raise = self.game.get_min_raise_amount(self.human_player)
        max_raise = self.human_player.chips + self.human_player.current_bet
        
        amount = simpledialog.askinteger(
            "Raise Amount",
            f"Enter raise amount (min: ${min_raise}, max: ${max_raise}):",
            minvalue=min_raise,
            maxvalue=max_raise
        )
        
        if amount:
            self._player_action('raise', amount)
    
    def _showdown(self):
        winner, description = self.game.determine_winner()
        self.game.award_pot(winner)

        if isinstance(self.current_ai, HybridAdaptiveAI):
            self.current_ai.chips_history.append(self.ai_player.chips)
            
            # Update winning/losing streaks
            if winner == self.ai_player:
                self.current_ai.winning_streak += 1
                self.current_ai.losing_streak = 0
                self.current_ai.update_style_performance(won=True)
                
                # Check if last action was a bluff that succeeded
                if hasattr(self.current_ai, 'last_decision_meta'):
                    meta = self.current_ai.last_decision_meta
                    if meta.get('action') == 'raise':
                        # Bluff = raising with weak hand
                        if meta.get('hand_strength', 1.0) < 0.4:
                            self.current_ai.update_bluff_tracking(True)
                
            elif winner == self.human_player:
                self.current_ai.losing_streak += 1
                self.current_ai.winning_streak = 0
                self.current_ai.update_style_performance(won=False)
                
                # Check if bluff failed
                if hasattr(self.current_ai, 'last_decision_meta'):
                    meta = self.current_ai.last_decision_meta
                    if meta.get('action') == 'raise':
                        if meta.get('hand_strength', 1.0) < 0.4:
                            self.current_ai.update_bluff_tracking(False)
            else:  # Tie
                pass
        self._log_message(f"\n=== SHOWDOWN ===")
        
        ai_cards_str = ' '.join(str(c) for c in self.ai_player.hole_cards)
        self.ai_cards_label.config(text=ai_cards_str)
        
        if len(self.game.community_cards) == 5:
            from src.game.hand_evaluator import HandEvaluator
            evaluator = HandEvaluator()
            
            if not self.human_player.folded:
                h_rank, h_tie, h_cards = evaluator.best_hand(
                    self.human_player.hole_cards,
                    self.game.community_cards
                )
                self._log_message(f"Your hand: {evaluator.hand_rank_name(h_rank)}")
            
            if not self.ai_player.folded:
                a_rank, a_tie, a_cards = evaluator.best_hand(
                    self.ai_player.hole_cards,
                    self.game.community_cards
                )
                self._log_message(f"AI hand: {evaluator.hand_rank_name(a_rank)}")
        
        self._log_message(description)
        self._update_display()
        
        # Ask user if they want to play again after every hand
        def ask_play_again():
            self.is_first_hand = False

            if self.human_player.chips <= 0:
                result = messagebox.askyesno("Game Over", 
                    "You're out of chips!\n\nStart a new game?")
            elif self.ai_player.chips <= 0:
                result = messagebox.askyesno("You Win!", 
                    "AI is out of chips! You won!\n\nStart a new game?")
            else:
                result = messagebox.askyesno("Hand Complete", 
                    f"You: ${self.human_player.chips} | AI: ${self.ai_player.chips}\n\nPlay another hand?")
            
            if result:
                if self.human_player.chips <= 0 or self.ai_player.chips <= 0:
                    self._new_game()
                else:
                    self._start_new_hand()
            else:
                self.root.quit()
        
        self.root.after(2000, ask_play_again)
    
    def _update_display(self):
        self.pot_label.config(text=f"${self.game.pot}")
        
        self.player_chips_label.config(text=f"Your chips: ${self.human_player.chips}")
        self.player_bet_label.config(text=f"Current bet: ${self.human_player.current_bet}")
        
        self.ai_chips_label.config(text=f"Chips: ${self.ai_player.chips}")
        self.ai_bet_label.config(text=f"Current bet: ${self.ai_player.current_bet}")
        
        if self.human_player.hole_cards:
            for i, card in enumerate(self.human_player.hole_cards):
                self.player_card_labels[i].config(text=str(card))
        
        for i in range(5):
            if i < len(self.game.community_cards):
                self.community_cards_labels[i].config(
                    text=str(self.game.community_cards[i])
                )
            else:
                self.community_cards_labels[i].config(text="[ ]")
        
        # Show hand strength if all community cards are dealt
        if len(self.game.community_cards) == 5 and self.human_player.hole_cards:
            from src.game.hand_evaluator import HandEvaluator
            evaluator = HandEvaluator()
            rank, _, _ = evaluator.best_hand(
                self.human_player.hole_cards,
                self.game.community_cards
            )
            self.hand_strength_label.config(
                text=f"Current hand: {evaluator.hand_rank_name(rank)}"
            )
        elif self.human_player.hole_cards:
            self.hand_strength_label.config(text="")

        if isinstance(self.current_ai, HybridAdaptiveAI):
            opponent_read = self.current_ai._read_opponent()
            self.opponent_read_label.config(text=f"🔍 AI reads you as: {opponent_read}")
        else:
            self.opponent_read_label.config(text="")
    
    def _enable_action_buttons(self):
        valid_actions = self.game.get_valid_actions(self.human_player)
        
        self.fold_button.config(state='normal' if 'fold' in valid_actions else 'disabled')
        
        if 'call' in valid_actions:
            call_amount = self.game.get_call_amount(self.human_player)
            self.call_button.config(text=f"Call ${call_amount}", state='normal')
        elif 'check' in valid_actions:
            self.call_button.config(text="Check", state='normal')
        else:
            self.call_button.config(state='disabled')
        
        self.raise_button.config(state='normal' if 'raise' in valid_actions else 'disabled')
    
    def _disable_action_buttons(self):
        self.fold_button.config(state='disabled')
        self.call_button.config(state='disabled')
        self.raise_button.config(state='disabled')
    
    def _update_ai_progress(self, message: str):
        """Update AI progress display in real-time."""
        current_text = self.ai_decision_text.get(1.0, tk.END).strip()
        
        if not current_text:
            # First progress update
            self.ai_decision_text.insert(1.0, f"Algorithm: {self.selected_ai_name}\n")
            self.ai_decision_text.insert(tk.END, f"Status: Computing...\n")
            self.ai_decision_text.insert(tk.END, f"\n{message}\n")
        else:
            lines = current_text.split('\n')
            
            # Update or add progress line
            progress_found = False
            for i, line in enumerate(lines):
                if line.startswith("Simulations:") or line.startswith("MCTS Iterations:") or \
                line.startswith("Determinization") or line.startswith("Progress:"):
                    lines[i] = message
                    progress_found = True
                    break
            
            if not progress_found:
                # Add progress after "Status:" line
                for i, line in enumerate(lines):
                    if line.startswith("Status:"):
                        lines.insert(i + 1, message)
                        break
            
            self.ai_decision_text.delete(1.0, tk.END)
            self.ai_decision_text.insert(1.0, '\n'.join(lines))
        
        self.ai_decision_text.see(tk.END)
    
    def _display_ai_reasoning(self, reasoning: str, elapsed: float):
        """Display the final AI reasoning after decision is made."""
        self.ai_decision_text.delete(1.0, tk.END)
        
        # Format the output nicely - USE CORRECT AI NAME
        output = f"{reasoning}\n"
        output += f"\n{'='*40}\n"
        output += f"Algorithm: {self.current_ai.get_algorithm_name()}\n"  # ← FIX: Use actual name
        output += f"Total Time: {elapsed:.3f} seconds\n"
        
        self.ai_decision_text.insert(1.0, output)
        self.ai_decision_text.see(1.0)
    
    def _log_message(self, message: str):
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
    
    def _new_game(self):
        self._ai_generation += 1  # invalidate any in-flight AI thinking
        self.human_player.chips = 1000
        self.ai_player.chips = 1000
        self.log_text.delete(1.0, tk.END)
        self._log_message("New game started!")
        self._start_new_hand()
    
    def _switch_ai(self, ai_name: str):
        """Switch to a different AI algorithm and reset the game."""
        if ai_name == self.selected_ai_name:
            return  # Already using this AI
        
        self.selected_ai_name = ai_name
        self.current_ai = self.ai_algorithms[ai_name]
        self.ai_name_label.config(text=f"Current AI: {ai_name}")
        
        # Clear AI decision display
        self.ai_decision_text.delete(1.0, tk.END)
        
        self._log_message(f"\n{'='*40}")
        self._log_message(f"Switched to {ai_name} AI")
        self._log_message(f"{'='*40}")
        
        # Reset the game with fresh chips
        self._new_game()
    
    def _show_settings(self):
        settings_window = tk.Toplevel(self.root)
        settings_window.title("Settings")
        settings_window.geometry("400x300")
        
        ttk.Label(settings_window, text="Settings", 
                 font=('Arial', 14, 'bold')).pack(pady=10)
        
        ttk.Label(settings_window, text="AI Algorithm:").pack(pady=5)
        ai_var = tk.StringVar(value=self.selected_ai_name)
        ai_combo = ttk.Combobox(settings_window, textvariable=ai_var,
                               values=list(self.ai_algorithms.keys()),
                               state='readonly')
        ai_combo.pack()
        
        ttk.Label(settings_window, text="Move Timeout (seconds):").pack(pady=5)
        timeout_var = tk.DoubleVar(value=self.timeout_seconds)
        timeout_spin = ttk.Spinbox(settings_window, from_=5, to=60, 
                                   textvariable=timeout_var, increment=5)
        timeout_spin.pack()
        
        reasoning_var = tk.BooleanVar(value=self.show_ai_reasoning)
        ttk.Checkbutton(settings_window, text="Show AI reasoning",
                       variable=reasoning_var).pack(pady=5)
        
        def save_settings():
            self.selected_ai_name = ai_var.get()
            self.timeout_seconds = timeout_var.get()
            self.show_ai_reasoning = reasoning_var.get()
            self._switch_ai(self.selected_ai_name)
            settings_window.destroy()
        
        ttk.Button(settings_window, text="Save", 
                  command=save_settings).pack(pady=10)
    
    def _show_about(self):
        about = """Poker AI Project

A complete poker AI implementation with
multiple algorithmic strategies:
- Rule-Based (heuristics)
- Monte Carlo Simulation
- MCTS (Monte Carlo Tree Search)
- Expectiminimax

No machine learning - pure algorithms!

Version 1.0
"""
        messagebox.showinfo("About", about)
    
    def run(self):
        self.root.mainloop()
