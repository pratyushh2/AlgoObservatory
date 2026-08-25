# Dijkstra Shortest Paths

## Extract minimum
Dijkstra's algorithm repeatedly extracts the unvisited frontier node with the smallest tentative distance. Extracted nodes are finalized and added to the visited set.

## Edge relaxation
For an edge from the current node u to v, the algorithm compares the current tentative distance for v with distance(u) plus the edge weight. If the candidate is smaller, it replaces the old distance and records u as the predecessor.

## Initialization
The source starts at distance zero. Every other node starts with an infinite tentative distance and no predecessor.
