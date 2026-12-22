# A second question after the first census

22 December 2026 UTC. The first census found that every improving case had
a win within three replacements. That could be an artifact of stopping at the
first saving. This follow-up is exploratory, fixed after that result and
before computing the new endpoints. Reuse every 32- and 64-cell block at
both capacities. The input, starting boxes, moves and accounting stay the same.

Minimize presses globally. Among all ties, minimize distance from the start.
Count optimal endpoints by this minimum distance, including optimal starts at
distance zero. On every case at distance seven or eight, test whether an
optimal endpoint can be reached with at most one spare and peak no higher
than the starting bill. A constructive path is sufficient for a yes. A no
needs full nonreachability, including alternatives and detours. Distances
one through six inherit the earlier theorem. Keep cases still unresolved
after 20 seconds per block and capacity, with partial results. Report the
highest distance, all failures and one high-distance example. No new
population claim or hardware inference. Do not replace the first endpoint.
