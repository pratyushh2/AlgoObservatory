# Distance Vector Routing

## Routing update
Each node exchanges its distance vector with neighbors. A node evaluates a destination through neighbor v using the cost to v plus v's advertised cost to that destination. A smaller candidate replaces the existing route and records v as next hop.

## Synchronous round
In a synchronous exchange, every node computes its next table from the previous round's tables. The resulting updates are applied together at the end of the round.

## Convergence
The network has converged when a complete exchange produces no routing-table changes. An implementation may stop after a configured maximum number of rounds without claiming convergence.
