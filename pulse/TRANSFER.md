# Will the same choice travel?

Local follow-up protocol, 22 December 2026 UTC. Written after the first
matched-service histories and before downloading or scoring Semeion. This
tests the transfer of a scheduling rule to one new dataset. It cannot
supply independent processor lineages.

* Use the [UCI Semeion data](https://archive.ics.uci.edu/dataset/178/semeion+handwritten+digit)
  in the official archive. Pool each 2 by 2 square of its 16 by 16 binary
  grid. At least two ones set the corresponding bit in an 8 by 8 word,
  row-major, top left at bit zero. Take the index of the one-hot label.
  Report a possible label-order correction only if the source requires it.
* Keep the first instance of each resulting word. Report duplicates
  including conflicting labels. Sort unique words by the SHA-256 of
  ASCII `pulse-transfer-v1` followed by their eight little-endian bytes.
  First 640 fit ten majority templates, ties set. The next 512 and 128
  supply the design and service windows as in Pulse. The rest are all
  held out for descriptive accuracy. Require at least 100 held-out words.
  A writer can occur on both sides. Count cross-dataset binary overlap.
  Do not adjust the system based on any Semeion results.
* Run both archived matched-service binaries from [the isolation test](ISOLATE.md)
  on the existing programmable processor without recompiling. Preserve
  all five arms, exposed work, deadlines and independent checks. Freeze
  the schedule and binary by taking the smallest total cycle count on
  Optical Digits among modes 0, 1, 2 and 3 across both builds. Freeze
  the fastest single-method rival on the same calibration data, excluding
  the switch. Break ties by variant name then arm. Charge the selector
  inside the trace, startup and image load to both. Report calibration
  separately. Test against the strongest single-method result on Semeion
  as an additional hindsight control. Predict a small positive saving
  over both, below 5%. Report both builds, including reversals.
* Score all candidates and service predictions independently. Report the
  full classifier, the four changes, the 70-choice pooled one-shot winner
  and the separately compiled exact support. Repeat the 2 percentage point
  quality check against the stronger full and one-shot endpoint on the
  held-out words. Do not call the schedule a successful product improvement
  unless both quality and the 5% timing threshold hold. No claim of statistical
  significance. No threshold search, early stopping, or choice by test labels.
* As a separate engineering check, verify the exact support by witnesses,
  replay the two standalone classifiers on all images and the witnesses,
  and measure them at the same three ECP5 seeds as Pulse. Predict a smaller
  gain than on the first dataset. These implementations are outside the
  processor. Neither result is measured silicon or proof of compounding.
