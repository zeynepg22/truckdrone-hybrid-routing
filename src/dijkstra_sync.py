"""
Dijkstra-based synchronization builder (Algorithm 2).

Given a fixed route (permutation), determines optimal sync points
using shortest-path DP. Between sync points, assigns resource types
using a dynamic keep_every strategy.

Edge cost definition:
    edge_cost(i, j) = max(
        truck_time(route[i], route[j]),
        cumulative_drone_time(route[i] -> ... -> route[j])
    )
    If cumulative_drone_time > Q, edge is not created (infeasible).
"""

import math

from models import Solution
from distance_matrix import (
    compute_truck_time_matrix,
    compute_drone_time_matrix,
    compute_distance_matrix,
)


def _compute_keep_every(route_length):
    """
    Dynamically choose keep_every based on node count.
    Smaller instances get more truck-only nodes for tighter sync;
    larger instances spread drone coverage wider.
    """
    if route_length <= 10:
        return 2
    elif route_length <= 20:
        return 3
    else:
        return 4


def _assign_resource_types(route, sync_indices, keep_every):
    """
    Assign resource types to each node in the route.
        0 = sync (both truck and drone meet)
        1 = drone-only
        2 = truck-only

    Between consecutive sync points, every keep_every-th interior
    node is assigned truck-only; the rest are drone-only.
    """
    n = len(route)
    resource_types = [0] * n

    # First and last are always sync
    resource_types[0] = 0
    resource_types[-1] = 0

    # Mark all sync positions
    sync_set = set(sync_indices)
    for idx in sync_set:
        resource_types[idx] = 0

    # For each segment between consecutive sync points,
    # assign interior nodes
    sorted_syncs = sorted(sync_set)

    for seg_idx in range(len(sorted_syncs) - 1):
        start_pos = sorted_syncs[seg_idx]
        end_pos = sorted_syncs[seg_idx + 1]

        interior_count = 0
        for pos in range(start_pos + 1, end_pos):
            interior_count += 1
            if interior_count % keep_every == 0:
                resource_types[pos] = 2  # truck-only
            else:
                resource_types[pos] = 1  # drone-only

    return resource_types


def build_solution_with_sync(instance, route):
    """
    Build a Solution by finding optimal sync points on a fixed route
    using Dijkstra-style DP (Algorithm 2).

    Parameters
    ----------
    instance : ProblemInstance
        Problem data including nodes, speeds, battery capacity.
    route : list[int]
        Fixed node permutation starting at origin, ending at destination.

    Returns
    -------
    Solution
        With node_sequence = route and resource_types assigned.
    """
    truck_time_matrix = compute_truck_time_matrix(instance)
    drone_time_matrix = compute_drone_time_matrix(instance)

    n = len(route)
    Q = instance.battery_capacity

    keep_every = _compute_keep_every(n)

    # DP arrays
    # dist[i] = minimum makespan to reach route position i with a sync
    INF = float('inf')
    dist = [INF] * n
    parent = [-1] * n

    dist[0] = 0.0  # Origin is always a sync point

    for i in range(n):
        if dist[i] == INF:
            continue

        # Try extending sync from position i to position j
        cumulative_drone_time = 0.0

        for j in range(i + 1, n):
            # Accumulate drone travel time along the route i -> ... -> j
            cumulative_drone_time += drone_time_matrix[
                route[j - 1]
            ][
                route[j]
            ]

            # If drone time exceeds battery, no further extensions possible
            if cumulative_drone_time > Q:
                break

            # Truck travels directly from route[i] to route[j]
            truck_time = truck_time_matrix[route[i]][route[j]]

            # Edge cost = max of truck and drone times
            edge_cost = max(truck_time, cumulative_drone_time)

            candidate_dist = dist[i] + edge_cost

            if candidate_dist < dist[j]:
                dist[j] = candidate_dist
                parent[j] = i

    # Reconstruct sync indices by backtracking from the last position
    sync_indices = []
    pos = n - 1

    if dist[pos] == INF:
        # Fallback: if no feasible path found, use greedy sync placement
        sync_indices = _greedy_fallback_sync(
            route, drone_time_matrix, Q
        )
    else:
        while pos >= 0:
            sync_indices.append(pos)
            pos = parent[pos]

        sync_indices.reverse()

    # Ensure first and last are included
    if 0 not in sync_indices:
        sync_indices.insert(0, 0)
    if (n - 1) not in sync_indices:
        sync_indices.append(n - 1)

    resource_types = _assign_resource_types(
        route, sync_indices, keep_every
    )

    return Solution(
        node_sequence=route,
        resource_types=resource_types
    )


def _greedy_fallback_sync(route, drone_time_matrix, Q):
    """
    Fallback when Dijkstra DP finds no feasible path.
    Places sync points greedily whenever accumulated drone time
    approaches Q.
    """
    n = len(route)
    sync_indices = [0]
    cumulative = 0.0

    for i in range(1, n):
        step_time = drone_time_matrix[route[i - 1]][route[i]]
        cumulative += step_time

        if cumulative > Q or i == n - 1:
            sync_indices.append(i)
            cumulative = 0.0

    if sync_indices[-1] != n - 1:
        sync_indices.append(n - 1)

    return sync_indices
