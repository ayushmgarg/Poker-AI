# 🃏 Poker AI: Algorithmic Decision-Making in Texas Hold'em

A complete implementation of Texas Hold'em poker featuring four distinct AI algorithms that make decisions using classical AI techniques—no machine learning required.

![Python](https://img.shields.io/badge/python-3.10+-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)
![Status](https://img.shields.io/badge/status-active-success.svg)

## Overview

This project explores how different algorithmic approaches handle decision-making under uncertainty in poker. Each AI uses a fundamentally different strategy, from simple heuristics to game-theoretic search algorithms.

## Screenshots

### Main Interface
![Gameplay](images/1.png)

### AI Decision Analysis
![AI Analysis](images/2.png)


**What makes this interesting?** Poker combines hidden information, probability, and strategic reasoning—making it harder for AI than games like chess. This project demonstrates how classical algorithms tackle these challenges.

## Features

- 🎮 **Full Texas Hold'em Implementation** - Complete game rules with blinds, betting rounds, and showdown
- 🤖 **Four Distinct AI Algorithms** - Each with unique decision-making approaches
- 📊 **Real-time Analysis Panel** - See how each AI reasons about its decisions
- ⚡ **Performance Metrics** - Compare speed, iterations, and decision quality
- 🎯 **Interactive Gameplay** - Play against AI with keyboard shortcuts
- 🔄 **Hot-Swap Algorithms** - Switch AI opponents mid-game to compare strategies

## The Four Algorithms

### 1. Rule-Based AI (Heuristic)
Uses hand strength evaluation and pot odds calculation with predefined thresholds.

```
Decision Logic:
├─ Calculate hand strength (0-100%)
├─ Compute pot odds (risk/reward ratio)
└─ Apply betting rules based on thresholds
```

**Best for:** Baseline performance, ultra-fast decisions  
**Speed:** ~0.001s per decision

### 2. Monte Carlo Simulation
Runs thousands of random game simulations to estimate win probability.

```
Process:
├─ Deal random opponent cards
├─ Complete remaining community cards
├─ Evaluate winner 1000+ times
└─ Calculate win percentage
```

**Best for:** Accurate probability estimation  
**Speed:** ~0.5-2s per decision

### 3. Monte Carlo Tree Search (MCTS)
Builds a decision tree by balancing exploration and exploitation using the UCB1 formula.

```
Four Phases (repeated 500+ times):
├─ Selection: Navigate tree using UCB1
├─ Expansion: Add new node
├─ Simulation: Random playout
└─ Backpropagation: Update statistics
```

**Best for:** Multi-step strategic planning  
**Speed:** ~1-3s per decision  
**Note:** Same technique used in AlphaGo

### 4. Expectiminimax
Game-theoretic approach that models opponent as adversarial while handling chance nodes.

```
Tree Structure:
├─ MAX nodes: Your optimal moves
├─ MIN nodes: Opponent's counter-strategy
├─ CHANCE nodes: Random card deals
└─ Alpha-beta pruning for efficiency
```

**Best for:** Game theory optimal play  
**Speed:** ~2-5s per decision

### 5. Hybrid Adaptive AI ⭐ (Custom Algorithm)
Hybrid Multi-Strategy with Opponent Modeling

**How it works:**
Tracks opponent behavior patterns

Aggression level (raise frequency)
Fold tendency
Action history


Dynamically selects play style:

AGGRESSIVE: Short stack or big stack dominance
CONSERVATIVE: Against aggressive opponents
EXPLOITATIVE: Against predictable opponents
BALANCED: Default strategy


Combines techniques:

Monte Carlo simulation (quick estimates)
Rule-based decision making
Psychological pressure tactics
Adaptive thresholds


Implements "mood system":

Confidence level affects bluffing
Tilt factor after losing streaks
Winning momentum increases aggression

## Installation

### Prerequisites
- Python 3.10 or higher
- tkinter (usually included with Python)

### Quick Start

```bash
# Clone the repository
git clone https://github.com/yourusername/poker-ai-project.git
cd poker-ai-project

# Run the game
python main.py
```

No external dependencies required—uses only Python standard library!

## How to Play

### Controls
| Key | Action |
|-----|--------|
| `F` | Fold (give up hand) |
| `C` | Call/Check (match bet or pass) |
| `R` | Raise (increase bet) |

### Game Flow
1. You and the AI each start with $1,000 in chips
2. Blinds are posted ($10 small blind, $20 big blind)
3. Two hole cards are dealt to each player
4. Betting rounds occur after: preflop → flop (3 cards) → turn (1 card) → river (1 card)
5. Best 5-card hand wins at showdown

### Menu Options
- **Game → Settings**: Adjust AI algorithm, timeout, and display options
- **AI → Switch to [Algorithm]**: Change opponent mid-game
- **Help → About**: View project information

## Project Structure

```
poker-ai-project/
├── src/
│   ├── ai/                      # AI algorithm implementations
│   │   ├── base_ai.py           # Abstract base class
│   │   ├── rule_based_ai.py     # Heuristic approach
│   │   ├── monte_carlo_ai.py    # Simulation-based
│   │   ├── mcts_ai.py           # Tree search
│   │   └── expectiminimax_ai.py # Game theory
│   │
│   ├── game/                    # Core game logic
│   │   ├── card.py              # Card and deck classes
│   │   ├── hand_evaluator.py   # Poker hand rankings
│   │   ├── player.py            # Player state management
│   │   └── poker_game.py        # Game flow and rules
│   │
│   ├── gui/                     # User interface
│   │   └── main_window.py       # Tkinter GUI
│   │
│   └── utils/                   # Helper modules
│       ├── logger.py            # Game logging
│       └── timer.py             # Move timer
│
├── main.py                      # Entry point
└── README.md
```

## Algorithm Comparison

| Algorithm | Speed | Accuracy | Complexity | Memory Usage |
|-----------|-------|----------|------------|--------------|
| **Rule-Based** | ⚡⚡⚡⚡⚡ | ⭐⭐⭐ | Low | Minimal |
| **Monte Carlo** | ⚡⚡⚡ | ⭐⭐⭐⭐ | Medium | Low |
| **MCTS** | ⚡⚡ | ⭐⭐⭐⭐ | High | Medium |
| **Expectiminimax** | ⚡ | ⭐⭐⭐⭐⭐ | Very High | High |

### When to Use Each Algorithm

**Rule-Based:** When speed is critical and you need predictable behavior  
**Monte Carlo:** When you want accurate probability estimates with reasonable speed  
**MCTS:** When you need to plan multiple moves ahead with good performance  
**Expectiminimax:** When you want game-theoretic optimal decisions (slower but strongest)

## Technical Highlights

### Key Algorithms & Techniques

- **Alpha-Beta Pruning**: Optimizes minimax search by eliminating branches
- **UCB1 Formula**: Balances exploration vs exploitation in MCTS
- **Determinization**: Handles hidden information by sampling possible states
- **Pot Odds Calculation**: Mathematical foundation for profitable decisions
- **Hand Evaluation**: Ranks poker hands from high card to royal flush

### Design Patterns

- **Strategy Pattern**: Swappable AI algorithms via abstract base class
- **State Pattern**: Game state management across betting rounds
- **Observer Pattern**: Real-time progress updates during AI computation
- **Factory Pattern**: Card and deck generation

## Example Output

```
=== MONTE CARLO SIMULATION ANALYSIS ===

📊 WIN PROBABILITY: 67.3%
   [████████████████████░░░░░░░░░░]

🎲 Simulations: 1,247
⏱️  Time: 0.834s
⚡ Speed: 1,495 sims/sec

💰 POT ODDS ANALYSIS
   Required equity: 28.6%
   Our win rate:    67.3%
   Call amount:     $40
   ✅ Edge: +38.7% (PROFITABLE CALL)

🎯 DECISION
   Action: RAISE
   Logic: Win prob 67.3% >> pot odds 28.6% - raising
```

## Future Enhancements

- [ ] Opponent modeling and adaptation
- [ ] Multi-player support (3+ players)
- [ ] Tournament mode with chip tracking
- [ ] Hand history replay and analysis
- [ ] Configurable betting structures
- [ ] Advanced algorithms (CFR, Neural Networks)
- [ ] Performance benchmarking suite


## Contributing

This is an educational project, but improvements are welcome! Areas for contribution:
- Bug fixes and performance optimizations
- Additional AI algorithms
- Enhanced visualization and statistics
- Documentation improvements

## License

MIT License - Feel free to use this code for learning and projects.

## Acknowledgments

- Algorithm concepts from "Artificial Intelligence: A Modern Approach" by Russell & Norvig
- MCTS implementation inspired by AlphaGo papers
- Poker hand evaluation based on standard Cactus Kev algorithm principles

