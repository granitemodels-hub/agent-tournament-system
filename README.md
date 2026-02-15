# Agent Tournament System

A multi-agent championship framework for evaluating, ranking, and rotating ML strategy agents. Designed for production systems where model performance degrades over time and automatic replacement is critical.

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![Flask](https://img.shields.io/badge/Flask-3.0-green)
![Agents](https://img.shields.io/badge/Agents-180-orange)
![Cards](https://img.shields.io/badge/Strategy_Cards-6-purple)

## Overview

Managing a large portfolio of ML models means constantly evaluating which models are performing and which have decayed. This system automates that process with a championship tournament architecture inspired by competitive ranking systems.

Built as part of **Granite Models Automations** infrastructure for managing autonomous agent fleets.

### Key Concepts

- **Strategy Cards** — 6 categories grouping related agents (trend following, mean reversion, momentum, volatility, sentiment, multi-factor)
- **Active Slots** — 10 agents per card compete live; remaining 20 sit on a ranked bench
- **ELO Ratings** — Head-to-head matchups within active pools adjust rankings each round
- **Automatic Rotation** — Three triggers demote underperformers and promote top bench agents
- **Recency Bias** — Performance scoring weights recent rounds more heavily than old ones
### Rotation Triggers

| Trigger | Condition | Action |
|---------|-----------|--------|
| Score Decay | Agent score drops below 0.30 | Swap with top bench agent |
| Consecutive Poor | 3+ rounds below floor | Immediate demotion |
| ELO Gap | Bench agent ELO exceeds active by 80+ | Forced promotion |

## Quick Start

### Run the Tournament (CLI)
```bash
pip install -r requirements.txt
python tournament.py
```

### Run the API Server
```bash
python server.py
# Server starts on http://localhost:5001
```

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/summary` | GET | Tournament overview stats |
| `/api/standings` | GET | All 6 cards with active/bench rankings |
| `/api/standings/<card>` | GET | Single card standings |
| `/api/leaderboard?top=20` | GET | Global ELO leaderboard |
| `/api/agent/<id>` | GET | Individual agent details |
| `/api/round` | POST | Execute one tournament round |
| `/api/round/batch?count=5` | POST | Execute multiple rounds |
| `/api/rotation-log` | GET | History of all rotations |
## Architecture

```
┌─────────────────────────────────────────────┐
│            TournamentEngine                 │
│                                             │
│  ┌───────────┐  ┌───────────┐              │
│  │ Card 1    │  │ Card 2    │  ... × 6     │
│  │ Active:10 │  │ Active:10 │              │
│  │ Bench: 20 │  │ Bench: 20 │              │
│  └───────────┘  └───────────┘              │
│                                             │
│  Per Round:                                 │
│  1. Score all agents (active + bench)       │
│  2. ELO matchups within active pools        │
│  3. Check rotation triggers                 │
│  4. Swap underperformers ↔ top bench        │
│  5. Log rotations                           │
│                                             │
│  ┌───────────┐  ┌───────────┐              │
│  │ Flask API │  │ CLI Runner│              │
│  │ server.py │  │ __main__  │              │
│  └───────────┘  └───────────┘              │
└─────────────────────────────────────────────┘
```

## Example Output

```
Initialized: 180 agents across 6 cards
Active: 60

  Round   2: 3 rotation(s)
    [momentum] Rush-003 → Blitz-028 (consecutive_poor=3)
    [volatility] Storm-011 → Jolt-024 (elo_gap=92)
    [sentiment] Pulse-007 → Echo-019 (score_decay=0.218)

After 20 rounds: 26 total rotations
Top 5 by ELO:
  Fusion-002    ELO:  1342.8  Card: multi_factor
  Wave-014      ELO:  1331.2  Card: trend_following
  Anchor-009    ELO:  1318.5  Card: mean_reversion
  Storm-001     ELO:  1305.1  Card: volatility
  Surge-022     ELO:  1298.7  Card: momentum
```