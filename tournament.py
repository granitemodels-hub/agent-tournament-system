"""
Agent Tournament System
Multi-agent championship framework for ML model evaluation and rotation.
Built by Granite Models Automations.

Architecture:
- 180 agents across 6 strategy cards (30 per card)
- 10 active slots per card, rest on ranked bench
- ELO rating system for head-to-head comparison
- Automatic rotation when active agents decay
- Condition-aware evaluation with recency-biased scoring
"""

import random
import math
from datetime import datetime
from dataclasses import dataclass, field
from typing import List, Dict, Optional


# ── Strategy Card Definitions ──
STRATEGY_CARDS = [
    {"name": "trend_following", "label": "Trend Following", "count": 30},
    {"name": "mean_reversion", "label": "Mean Reversion", "count": 30},
    {"name": "momentum", "label": "Momentum", "count": 30},
    {"name": "volatility", "label": "Volatility", "count": 30},
    {"name": "sentiment", "label": "Sentiment", "count": 30},
    {"name": "multi_factor", "label": "Multi-Factor", "count": 30},
]

@dataclass
class PerformanceRecord:
    """Single round performance snapshot for an agent."""
    round_num: int
    score: float
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class Agent:
    """Individual competing agent within a strategy card."""
    id: str
    name: str
    card: str
    elo: float = 1200.0
    score: float = 0.0
    is_active: bool = False
    rounds_played: int = 0
    wins: int = 0
    losses: int = 0
    consecutive_poor: int = 0
    history: List[PerformanceRecord] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())

    @property
    def win_rate(self) -> float:
        total = self.wins + self.losses
        return self.wins / total if total > 0 else 0.0

    @property
    def recency_score(self) -> float:
        """Weighted score favoring recent performance."""
        if not self.history:
            return 0.0
        recent = self.history[-5:]
        weights = [0.1, 0.15, 0.2, 0.25, 0.3]
        w = weights[-len(recent):]
        total_w = sum(w)
        return sum(r.score * wt for r, wt in zip(recent, w)) / total_w
    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "card": self.card,
            "elo": round(self.elo, 1),
            "score": round(self.score, 3),
            "recency_score": round(self.recency_score, 3),
            "is_active": self.is_active,
            "rounds_played": self.rounds_played,
            "wins": self.wins,
            "losses": self.losses,
            "win_rate": round(self.win_rate, 3),
            "consecutive_poor": self.consecutive_poor,
        }


class TournamentEngine:
    """
    Core championship engine managing 180 agents across 6 strategy cards.
    
    Each card has 10 active slots and 20 bench agents.
    Agents are scored each round, ELO-rated head-to-head,
    and rotated when performance decays.
    """

    ACTIVE_PER_CARD = 10
    ROTATION_TRIGGERS = {
        "score_floor": 0.3,         # Below this = candidate for demotion
        "consecutive_poor_max": 3,   # 3 bad rounds in a row = demoted
        "elo_gap_threshold": 80,     # Bench agent ELO exceeds active by this = swap
    }
    def __init__(self):
        self.agents: Dict[str, Agent] = {}
        self.round_num = 0
        self.rotation_log: List[dict] = []
        self._generate_agents()
        self._activate_initial()

    def _generate_agents(self):
        """Create 180 agents across all strategy cards."""
        prefixes = {
            "trend_following": ["TF", "Trend", "Flow", "Wave", "Drift"],
            "mean_reversion": ["MR", "Revert", "Snap", "Pull", "Anchor"],
            "momentum": ["MO", "Rush", "Surge", "Thrust", "Blitz"],
            "volatility": ["VX", "Storm", "Spike", "Flux", "Jolt"],
            "sentiment": ["SN", "Pulse", "Mood", "Vibe", "Echo"],
            "multi_factor": ["MF", "Fusion", "Blend", "Nexus", "Core"],
        }
        for card in STRATEGY_CARDS:
            card_name = card["name"]
            pfix = prefixes[card_name]
            for i in range(card["count"]):
                prefix = pfix[i % len(pfix)]
                agent_id = f"{card_name}_{i:03d}"
                agent = Agent(
                    id=agent_id,
                    name=f"{prefix}-{i:03d}",
                    card=card_name,
                    elo=1200.0 + random.gauss(0, 50),
                    score=random.uniform(0.3, 0.8),
                )
                self.agents[agent_id] = agent
    def _activate_initial(self):
        """Activate top 10 agents per card by initial ELO."""
        for card in STRATEGY_CARDS:
            card_agents = [a for a in self.agents.values() if a.card == card["name"]]
            card_agents.sort(key=lambda a: a.elo, reverse=True)
            for i, agent in enumerate(card_agents):
                agent.is_active = i < self.ACTIVE_PER_CARD

    def run_round(self) -> dict:
        """Execute one tournament round: score, rate, rotate."""
        self.round_num += 1
        round_rotations = []

        for card in STRATEGY_CARDS:
            card_name = card["name"]
            card_agents = [a for a in self.agents.values() if a.card == card_name]
            active = [a for a in card_agents if a.is_active]
            bench = [a for a in card_agents if not a.is_active]

            # Score all agents this round
            self._score_agents(active, bench)

            # ELO updates via head-to-head within active pool
            self._elo_matchups(active)

            # Check rotation triggers
            rotations = self._check_rotations(active, bench)
            round_rotations.extend(rotations)
        summary = {
            "round": self.round_num,
            "rotations": len(round_rotations),
            "rotation_details": round_rotations,
            "timestamp": datetime.now().isoformat(),
        }
        self.rotation_log.append(summary)
        return summary

    def _score_agents(self, active: list, bench: list):
        """Simulate performance scores for all agents in a card."""
        for agent in active:
            # Active agents: performance can decay over time
            base = agent.score
            noise = random.gauss(0, 0.15)
            decay = -0.02 * (agent.rounds_played / max(self.round_num, 1))
            new_score = max(0, min(1, base + noise + decay))
            agent.score = round(new_score, 4)
            agent.rounds_played += 1
            agent.history.append(PerformanceRecord(self.round_num, agent.score))

            if agent.score < self.ROTATION_TRIGGERS["score_floor"]:
                agent.consecutive_poor += 1
            else:
                agent.consecutive_poor = 0

        for agent in bench:
            # Bench agents: slight random drift, no decay
            noise = random.gauss(0, 0.08)
            agent.score = round(max(0, min(1, agent.score + noise)), 4)
            agent.rounds_played += 1
            agent.history.append(PerformanceRecord(self.round_num, agent.score))
    def _elo_matchups(self, active: list):
        """Run head-to-head ELO matchups within the active pool."""
        random.shuffle(active)
        for i in range(0, len(active) - 1, 2):
            a, b = active[i], active[i + 1]
            # Higher score this round = winner
            if a.score > b.score:
                winner, loser = a, b
            elif b.score > a.score:
                winner, loser = b, a
            else:
                continue  # Draw, no ELO change

            winner.wins += 1
            loser.losses += 1
            self._elo_update(winner, loser)

    @staticmethod
    def _elo_update(winner: Agent, loser: Agent, k: float = 32.0):
        """Standard ELO rating adjustment."""
        exp_w = 1 / (1 + math.pow(10, (loser.elo - winner.elo) / 400))
        exp_l = 1 - exp_w
        winner.elo += k * (1 - exp_w)
        loser.elo += k * (0 - exp_l)
    def _check_rotations(self, active: list, bench: list) -> list:
        """Evaluate rotation triggers and swap agents."""
        rotations = []
        if not bench:
            return rotations

        # Sort bench by recency score descending (best candidates first)
        bench_ranked = sorted(bench, key=lambda a: a.recency_score, reverse=True)

        for active_agent in sorted(active, key=lambda a: a.recency_score):
            if not bench_ranked:
                break

            should_rotate = False
            reason = ""

            # Trigger 1: Consecutive poor rounds
            if active_agent.consecutive_poor >= self.ROTATION_TRIGGERS["consecutive_poor_max"]:
                should_rotate = True
                reason = f"consecutive_poor={active_agent.consecutive_poor}"

            # Trigger 2: Score below floor AND bench has better candidate
            elif (active_agent.score < self.ROTATION_TRIGGERS["score_floor"]
                  and bench_ranked[0].recency_score > active_agent.recency_score):
                should_rotate = True
                reason = f"score_decay={active_agent.score:.3f}"

            # Trigger 3: ELO gap — bench agent significantly outranks
            elif (bench_ranked[0].elo - active_agent.elo
                  > self.ROTATION_TRIGGERS["elo_gap_threshold"]):
                should_rotate = True
                reason = f"elo_gap={bench_ranked[0].elo - active_agent.elo:.0f}"
            if should_rotate:
                replacement = bench_ranked.pop(0)

                # Swap roles
                active_agent.is_active = False
                active_agent.consecutive_poor = 0
                replacement.is_active = True
                replacement.consecutive_poor = 0

                rotations.append({
                    "card": active_agent.card,
                    "demoted": active_agent.name,
                    "demoted_score": round(active_agent.recency_score, 3),
                    "promoted": replacement.name,
                    "promoted_score": round(replacement.recency_score, 3),
                    "reason": reason,
                })

        return rotations
    # ── Query Methods ──

    def get_card_standings(self, card_name: str) -> dict:
        """Get active and bench rankings for a specific card."""
        card_agents = [a for a in self.agents.values() if a.card == card_name]
        active = sorted(
            [a for a in card_agents if a.is_active],
            key=lambda a: a.recency_score, reverse=True
        )
        bench = sorted(
            [a for a in card_agents if not a.is_active],
            key=lambda a: a.recency_score, reverse=True
        )
        return {
            "card": card_name,
            "active": [a.to_dict() for a in active],
            "bench": [a.to_dict() for a in bench],
        }

    def get_all_standings(self) -> list:
        """Get standings for all 6 strategy cards."""
        return [self.get_card_standings(c["name"]) for c in STRATEGY_CARDS]

    def get_leaderboard(self, top_n: int = 20) -> list:
        """Global leaderboard ranked by ELO across all cards."""
        all_agents = sorted(self.agents.values(), key=lambda a: a.elo, reverse=True)
        return [a.to_dict() for a in all_agents[:top_n]]

    def get_agent(self, agent_id: str) -> Optional[dict]:
        """Lookup a specific agent by ID."""
        agent = self.agents.get(agent_id)
        return agent.to_dict() if agent else None
    def get_summary(self) -> dict:
        """High-level tournament summary."""
        total_rotations = sum(r["rotations"] for r in self.rotation_log)
        return {
            "total_agents": len(self.agents),
            "cards": len(STRATEGY_CARDS),
            "active_per_card": self.ACTIVE_PER_CARD,
            "total_active": sum(1 for a in self.agents.values() if a.is_active),
            "rounds_completed": self.round_num,
            "total_rotations": total_rotations,
        }


# ── CLI Test ──
if __name__ == "__main__":
    engine = TournamentEngine()
    print(f"Initialized: {len(engine.agents)} agents across {len(STRATEGY_CARDS)} cards")
    print(f"Active: {sum(1 for a in engine.agents.values() if a.is_active)}")
    print()

    for i in range(20):
        result = engine.run_round()
        r = result["rotations"]
        if r > 0:
            print(f"  Round {result['round']:3d}: {r} rotation(s)")
            for rot in result["rotation_details"]:
                print(f"    [{rot['card']}] {rot['demoted']} → {rot['promoted']} ({rot['reason']})")

    print()
    summary = engine.get_summary()
    print(f"After {summary['rounds_completed']} rounds: {summary['total_rotations']} total rotations")
    print(f"Top 5 by ELO:")
    for a in engine.get_leaderboard(5):
        print(f"  {a['name']:12s}  ELO: {a['elo']:7.1f}  Card: {a['card']}")