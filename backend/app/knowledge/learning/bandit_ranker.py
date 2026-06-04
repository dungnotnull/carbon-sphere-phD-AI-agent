# backend/app/knowledge/learning/bandit_ranker.py
"""Multi-Armed Bandit knowledge ranking for continuous learning."""
import math
import random
from typing import List, Dict
from datetime import datetime, timedelta
from app.core.logging import logger

class BanditRanker:
    """Rank knowledge entries using Multi-Armed Bandit algorithms.

    Implements UCB1 and Thompson Sampling for reinforcement-style learning.
    """

    def __init__(self, algorithm: str = "ucb1"):
        self.algorithm = algorithm
        self.total_retrievals = 0

    def score_entry(self, entry: Dict) -> float:
        """Calculate exploration/exploitation score for a knowledge entry.

        Args:
            entry: Knowledge entry dict with times_retrieved, times_useful

        Returns:
            Bandit score (higher = more exploration/ exploitation value)
        """
        if self.algorithm == "ucb1":
            return self._ucb1_score(entry, self.total_retrievals)
        elif self.algorithm == "thompson":
            return self._thompson_score(entry)
        else:
            raise ValueError(f"Unknown algorithm: {self.algorithm}")

    def _ucb1_score(self, entry: Dict, total_retrievals: int) -> float:
        """UCB1 (Upper Confidence Bound) scoring.

        Args:
            entry: Knowledge entry
            total_retrievals: Total retrievals across all entries

        Returns:
            UCB1 score
        """
        times_retrieved = entry.get('times_retrieved', 0)

        # Always explore unseen entries
        if times_retrieved == 0:
            return float('inf')

        # Exploitation: success rate
        times_useful = entry.get('times_useful', 0)
        exploitation = times_useful / times_retrieved

        # Exploration: confidence bound
        exploration = math.sqrt(2 * math.log(total_retrievals) / times_retrieved)

        # Freshness bonus (newer content gets slight boost)
        freshness_bonus = self._freshness_decay(entry.get('created_at'))

        return exploitation + exploration + (0.1 * freshness_bonus)

    def _thompson_score(self, entry: Dict) -> float:
        """Thompson Sampling scoring.

        Samples from Beta distribution parameterized by successes/failures.

        Args:
            entry: Knowledge entry

        Returns:
            Sampled score
        """
        times_retrieved = entry.get('times_retrieved', 0)
        times_useful = entry.get('times_useful', 0)

        # Alpha = successes + 1, Beta = failures + 1
        alpha = times_useful + 1
        beta = (times_retrieved - times_useful) + 1

        # Sample from Beta distribution
        return random.betavariate(alpha, beta)

    def _freshness_decay(self, created_at_str: str, half_life_days: int = 180) -> float:
        """Calculate freshness bonus based on age.

        Args:
            created_at_str: ISO datetime string
            half_life_days: Half-life in days

        Returns:
            Freshness bonus (0-1)
        """
        try:
            created_at = datetime.fromisoformat(created_at_str)
            age_days = (datetime.now() - created_at).days

            # Exponential decay
            decay = math.exp(-age_days / half_life_days)
            return decay
        except:
            return 0.5

    def update_totals(self, entry_count: int):
        """Update total retrieval count.

        Args:
            entry_count: Number of entries in system
        """
        self.total_retrievals = entry_count

class FeedbackEngine:
    """Collect and process feedback signals for knowledge ranking."""

    def __init__(self):
        # Reward signal weights (must sum to 1.0)
        self.reward_weights = {
            'user_feedback': 0.35,
            'prediction_accuracy': 0.25,
            'retrieval_hit_rate': 0.20,
            'citation_freshness': 0.10,
            'cross_reference': 0.10
        }

    async def process_feedback(
        self,
        entry_id: str,
        feedback_type: str,
        feedback_value: float,
        context: Dict = None
    ) -> Dict:
        """Process feedback signal and update quality scores.

        Args:
            entry_id: Knowledge entry ID
            feedback_type: Type of feedback
            feedback_value: Feedback value (-1 to 1)
            context: Additional context

        Returns:
            Updated quality metrics
        """
        # Calculate weighted reward
        weight = self.reward_weights.get(feedback_type, 0.1)

        # Get current quality score
        current_quality = await self._get_current_quality(entry_id)

        # Update quality score using weighted reward
        new_quality = self._update_quality(current_quality, feedback_value, weight)

        logger.info(
            f"Feedback processed for {entry_id}: "
            f"{feedback_type}={feedback_value}, quality updated to {new_quality:.3f}"
        )

        return {
            'entry_id': entry_id,
            'previous_quality': current_quality,
            'new_quality': new_quality,
            'feedback_type': feedback_type,
            'weight': weight
        }

    async def _get_current_quality(self, entry_id: str) -> float:
        """Get current quality score for entry."""
        # Would query from database
        return 0.5

    def _update_quality(self, current: float, reward: float, weight: float) -> float:
        """Update quality score with reward.

        Args:
            current: Current quality score
            reward: Reward value (-1 to 1)
            weight: Weight of this reward type

        Returns:
            Updated quality score
        """
        # Weighted moving average update
        learning_rate = 0.1
        adjusted_reward = reward * weight

        new_quality = current + (learning_rate * adjusted_reward)

        # Clamp to [0, 1]
        return max(0.0, min(1.0, new_quality))

class KnowledgePruner:
    """Prune stale or low-quality knowledge entries."""

    def __init__(self, min_quality: float = 0.3, max_age_days: int = 365):
        self.min_quality = min_quality
        self.max_age_days = max_age_days

    async def prune_entries(self) -> Dict[str, int]:
        """Identify entries for pruning.

        Args:
            Returns: Statistics on pruning
        """
        # Would query database for candidates
        candidates = await self._get_prune_candidates()

        pruned = 0
        for entry in candidates:
            should_prune = self._should_prune(entry)

            if should_prune:
                await self._prune_entry(entry['id'])
                pruned += 1

        return {
            'total_candidates': len(candidates),
            'pruned': pruned,
            'retained': len(candidates) - pruned
        }

    async def _get_prune_candidates(self) -> List[Dict]:
        """Get entries that may need pruning."""
        # Would query database
        return []

    def _should_prune(self, entry: Dict) -> bool:
        """Determine if entry should be pruned.

        Args:
            entry: Knowledge entry

        Returns:
            True if should prune
        """
        quality = entry.get('quality_score', 0.5)
        created_at = entry.get('created_at', '')

        # Prune if quality too low
        if quality < self.min_quality:
            return True

        # Prune if too old
        try:
            created = datetime.fromisoformat(created_at)
            age_days = (datetime.now() - created).days
            if age_days > self.max_age_days:
                return True
        except:
            pass

        return False

    async def _prune_entry(self, entry_id: str):
        """Mark entry as pruned (deactivate).

        Args:
            entry_id: Entry ID to prune
        """
        # Would update database: is_active = FALSE
        logger.info(f"Pruned entry: {entry_id}")

# Global instances
_bandit_ranker = None
_feedback_engine = None
_pruner = None

def get_bandit_ranker() -> BanditRanker:
    """Get or create global bandit ranker."""
    global _bandit_ranker
    if _bandit_ranker is None:
        _bandit_ranker = BanditRanker()
    return _bandit_ranker

def get_feedback_engine() -> FeedbackEngine:
    """Get or create global feedback engine."""
    global _feedback_engine
    if _feedback_engine is None:
        _feedback_engine = FeedbackEngine()
    return _feedback_engine

def get_pruner() -> KnowledgePruner:
    """Get or create global pruner."""
    global _pruner
    if _pruner is None:
        _pruner = KnowledgePruner()
    return _pruner
