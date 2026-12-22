# What survived challenge

For the subsequent PDF-only critique, [read the manuscript review and
responses](REFEREE.md). The earlier design exchanges are recorded below.

22 December 2026 UTC. Automated review and local calculations. No human
referee, claim of priority, submission or hardware measurement.

## How the collaboration worked

The project owner requested repeated review by Gemini Neon Extra High in
Antigravity. We used the existing research conversation. It had seen
earlier work. This was an adversarial collaboration, with shared information
and related hypotheses. It cannot substitute for blind replication.
The following is a research record in our words, not a transcript.

| Challenge | Consequence and check |
|---|---|
| Find an obstruction without repeated distinct pairs. | Gemini supplied the five-vertex graph with two missing disjoint edges and weights 15, 10, 6 and 7. We checked 364 to 363 with a best one-spare peak of 366. |
| Can a leaf always split the installation into two balanced parts? | No. Gemini suggested a four-vertex clique plus a leaf, with two unused vertices. The minimum loss of any proper, nonempty, balanced partial change is 5. The [test](../tests/test_eighth.py) minimizes over all column subsets and the cheapest possible rows. |
| Audit sorting and improve both margins. | We independently reached 21, 14 and 9. Gemini supplied the two uniform routes and flagged prefix, integer and grouping conditions. We checked the conditions in code. |
| Audit the proof checker and the proposed uniform optimum. | The suggested peak formula was sometimes negative. We pointed out the missing zero from the start. The corrected proof splits there. A restricted search for nonuniform weights produced a false lead. The unrestricted graph has 35 cheaper targets. |
| Attack the circuit methods and uniqueness claim. | Gemini identified that a unique best completion does not rule out a second improvement. A counterexample with gain 18 and a private word of weight 14 still saves 4 after shortening. The strengthened checker tests both the prize gap and the private loss. All three original jobs pass. |
| Require global optimality, then challenge distance under ties. | The first endpoint never reached four changes. Requiring an optimum gave 30 cases at seven or eight. All came from two designs. The minimum over tied starts then fell to at most three even for the most distant optimum in each of those cases. |
| Attack every-target quantifiers and counts. | Gemini emphasized normalization when all words fit and checking both multiplicities. The pairing check in verify_optimum.py compares both the number of starts and the number of targets with ties.py on each block. |
| Challenge the generalization of the margin argument. | Gemini found that one stamp twice in the same outside word breaks extension of the single-use 1/172 bound. It proposed the 852 job. We proved a corrected 1/142 bound and repeated the full boundary and path checks. |
| Try to break the corrected bound. | No further counterexample within the stated template. A larger class with arbitrary extra words could introduce competing stamps. We retain the explicit family and distinguish actual loss from a lower bound obtained by watching a particular step. |

## Search failures matter

The [earlier screen](../seven/receipts/screen.log) left three solver calls
unresolved. Retrying those inputs with longer limits suggested they were
safe. Reusing the old generator hit a 30-second pilot limit. The first
new conflict generator stalled on a 61-state case and exceeded 100 seconds.
Indexing conflicts by state and covering paths with bit sets reduced the
ten-case pilot to 23.6 seconds, including that case. The original pilot
files in the local runs directory are development evidence. The public
proof requires neither the failed programs nor trust in solver verdicts.

A promising inequality can be a bad shortcut. At seven the supplied
schedules can be kept to one missing endpoint. Forcing that rule at eight
yielded a supposed improvement on the uniform obstruction. Unrestricted
repricing refuted it. A wider attempt ended with the solver's timeout
message at 45 seconds, despite a zero exit from the wrapper. We use no
bound from it. The saved [regression vectors](../tests/test_eighth.py)
make the false lead testable.

## The most serious objection

The circuit input is real and externally sourced. Its conversion to a
spelling problem is our own. Most starts are already globally optimal.
For the rest, our proof is allowed to pick a different tied start for each
target. It proves existence even if the path is expensive to discover or
communicate. Removing free use of newly installed stamps, charging per
move, or requiring the price never to increase between consecutive steps
would change the question. The earlier processor comparison still lost to
the fixed rival after the modeled build cost. No result here changes that.

[Related work](../research/prior_art.md) places this problem near known
reconfiguration questions. A reduction from an earlier theorem could
still narrow the mathematical contribution. The two-shared-vertex margin
bound is a limit on one proof technique. Optimality of the actual barrier
for arbitrary row weights is unresolved.

The clean combined rebuild of 931f7b3 stopped at the first optimum
checkpoint. The two censuses used the same per-design checkpoint names
in a shared directory. The version guard rejected the mismatch. The
standalone runs had separate directories. We gave the optimum checkpoints
a distinct prefix, kept the failure receipt and repeated from a new export.
