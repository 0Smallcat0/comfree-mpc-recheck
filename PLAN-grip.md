# Copy that holds better than the hand: plan, written before the run

The wrong model tested so far has too little friction and too heavy an object, which makes the check careful. The dangerous error is the other one: a copy that holds the object when the hand would drop it.

**Variant** `veto_grip`: in the copy, friction is 30% too high and the object 30% too light. Everything else is unchanged.

**Trials.** Allegro hand, 17 objects, seeds 2000-2029, with the exact state and with the full sensor error and 80 ms delay (`--sense exact,both`). The released code (`base`) and the check with the exact model (`veto`) run again on the same machine, because single trials can differ between CPU types.

**Known before.** A partial run on another machine (seeds 2000-2012, exact state): drops 17 without the check, 5 with `veto_grip`; successes 197 and 204 of 221.

**Judged by.** Exact McNemar test on the drops of `veto_grip` against `base`, p < 0.05, for each of the two cases. Successes are reported next to it.
