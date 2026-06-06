"""
Resource Swap local search operator.

Swaps individual customer nodes between truck-only (type=2)
and drone-only (type=1) assignments, then re-evaluates
the penalized objective to decide whether to keep the change.
"""

import random
from copy import deepcopy

from models import Solution
from evaluator import evaluate_solution


def resource_swap(solution, instance, max_attempts=None):
    """
    Try swapping resource types for interior nodes to improve
    the penalized objective.

    For each interior node (not a sync point), try flipping:
        truck-only (2) → drone-only (1)
        drone-only (1) → truck-only (2)

    Accept the swap if it improves penalized_objective.

    Parameters
    ----------
    solution : Solution
        Current solution with node_sequence and resource_types.
    instance : ProblemInstance
        Problem instance data.
    max_attempts : int, optional
        Maximum number of swap attempts. Defaults to len(route).

    Returns
    -------
    Solution
        Improved (or unchanged) solution.
    """
    seq = solution.node_sequence
    types = list(solution.resource_types)

    if max_attempts is None:
        max_attempts = len(seq)

    current_result = evaluate_solution(instance, solution)
    current_obj = current_result["penalized_objective"]

    best_types = types[:]
    best_obj = current_obj

    # Collect swappable positions (interior, non-sync nodes)
    swappable = [
        i for i in range(1, len(types) - 1)
        if types[i] in (1, 2)
    ]

    if not swappable:
        return solution

    # Shuffle for randomness
    random.shuffle(swappable)

    attempts = 0

    for pos in swappable:
        if attempts >= max_attempts:
            break

        attempts += 1

        # Flip resource type
        trial_types = best_types[:]

        if trial_types[pos] == 1:
            trial_types[pos] = 2  # drone → truck
        elif trial_types[pos] == 2:
            trial_types[pos] = 1  # truck → drone

        trial_solution = Solution(
            node_sequence=seq,
            resource_types=trial_types
        )

        try:
            trial_result = evaluate_solution(instance, trial_solution)
        except ValueError:
            # Invalid solution structure, skip
            continue

        trial_obj = trial_result["penalized_objective"]

        if trial_obj < best_obj:
            best_types = trial_types[:]
            best_obj = trial_obj

    if best_obj < current_obj:
        return Solution(
            node_sequence=seq,
            resource_types=best_types
        )

    return solution
