# Records of the paper review

The [seven-page PDF](0d7fab5.pdf) matches the first [digest inventory](original.json)
at 0d7fab5. The [response to the reviewer](../../REFEREE.md) separates
the first read of that file from the later proof audit.

The [trial log](trials.jsonl) records the order count, six-letter check,
two verifier runs, a capped byte search and the final byte check. The
stdout path is relative to the repository root. The first checker chose
the first literal of a shortest clause even when there were no forced
choices. It [timed out](timeout.out) at 75 seconds. The revised [checker](../../referee.py)
uses the product of the two occurrence counts to break those cases and
[finished](success.out). The local [byte pilot](pilot.out) stopped above
15,000 visited states at 36 bytes. Its columns are capacity, visited,
pending, path if found, and cost cache statistics. The definitive test
uses a constructive upper bound and searches only at 35 bytes.

## Clean export

The [fourteen-page version](933d863/eighth.pdf) is the PDF Gemini read in the third round. The [ten commands](933d863/events.jsonl) ran in a new export of 933d863
on the same Apple M4 Pro. [131 tests passed](933d863/tests.err).
The [full audit](933d863/audit.out) ran in 99.9 seconds. The earlier
seven-entry audit passed too. Both the demo and the revised PDF regenerated
byte for byte. The last four commands ran in another directory that began
with only the rebuilt PDF. [All three attachments](933d863/list.out)
matched the source [hashes](933d863/digests.out). The [standalone
verifier](933d863/alone.out) finished in 33.8 seconds. Empty logs are
omitted. No rerouting or physical measurement was part of this review.

The [15-page release](../../../output/pdf/eighth.pdf) at 30a4832
adds the hand proof, the second printed circuit block, the detour and
full references. A [new export](30a4832/events.jsonl) repeated all ten
commands, passed [134 tests](30a4832/tests.err) and reproduced the PDF and
demo byte for byte. The [full audit](30a4832/audit.out) took 112.5 seconds.
The [standalone verifier](30a4832/alone.out) took 31.1 seconds. The
[PDF and attachment digests](30a4832/digests.out) identify the final file.
Run `python3 -B -m eighth.receipts.manuscript.readback` at the repository
root with Poppler installed to compare the printed circuit words, route
prices, certificate counts and hashes with these records.

## Check the PDF in isolation

In an empty directory with the PDF, use Poppler to list and save three
static attachments. The verifier is plain text. Inspect it and compare
the hashes with page 15 before running. No project imports or network
are needed.

```sh
pdfdetach -list eighth.pdf
pdfdetach -saveall eighth.pdf
shasum -a 256 eighth.pdf referee.txt layer.jsonl.xz proof.jsonl.xz
python3 -B referee.txt
```

The five output columns give distance, classes, labeled patterns,
complete paths and arithmetic lists. The verifier recomputes the table
from the two certificates. It checks the finite part of the upper proof.
The reader must also assess the reduction on pages 9 to 11. All corpus
and lower-bound checks use the repository.
