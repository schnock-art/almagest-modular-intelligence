# R5.1 · Comprehensive review

1 January 2027 · [Registration 4682b3c](r51-protocol.md) · [Development](r51-review.md) · [Operator guide](r51.md)

**Remove obsolete entries from consideration when a global revision makes them unusable. Keep LRU as the reference under change.** Purging helped cost ranking substantially, yet ranking still mattered after purge. Keep file archiving optional. It paid back only on the longest expensive seasonal lifetime tested. No production change follows.

The operator completed 1,312 cells. The operator's independent audit checked 14,752 rows. The local manifest matched the worker, sources, environment and schedule. Summary and offline analysis agreed except for elapsed accounting and storage. A separate read-only reduction of primary checkpoint rows reproduced all twelve forecast operands and the four win counts. No new measurements or protected populations entered this review.

## Registered decisions

Each comparison required at least 23 wins in 32 paired blocks, one-sided exact sign tests at 0.0125 each. Intervals are descriptive 95% paired block bootstrap intervals on pooled savings. Shared templates and one host limit generalisation. Sign-test inference assumes independent block wins.

| Test | Wins | Wall saving [interval] | One-sided p | Decision |
|---|---:|---:|---:|---|
| H1 purge obsolete versus cost | 32 | +62.21% [60.82, 63.46] | 2.33 × 10⁻¹⁰ | Supported |
| H2 fixed archive versus LRU reacquisition | 0 | −101.29% [−124.62, −80.83] | 1 | Unsupported |
| H3 selective versus full sparse revalidation | 32 | +72.52% [69.36, 75.78] | 2.33 × 10⁻¹⁰ | Supported |
| H4 adaptive versus development-selected M6 selective | 2 | −78.22% [−99.44, −58.04] | 0.99999999 | Unsupported |

## Round 028

Signed percentages except F12 in percentage points. Pooled times in ms over 32 blocks. Lifetime comparisons use 1,000 requests, four expanded slots and a 16-record archive limit. Use the local forecast object for unrounded values.

| ID | Measure | Operands | Result |
|---|---|---|---:|
| F01 | Shift valid cost versus cost | 46.7403 / 123.6680 | +62.2050% |
| F02 | Integrated obsolete bytes reduction | 0 / 81,412,441,600 byte-ns | 100% |
| F03 | Shift valid cost versus LRU | 46.7403 / 22.6715 | −106.1632% |
| F04 | Fixed versus LRU expensive season | 287.9640 / 143.0590 | −101.2904% |
| F05 | Fixed versus LRU cheap season | 227.2233 / 11.8338 | −1,820.1212% |
| F06 | Average live resident byte reduction versus unrestricted | 1,230.56 / 2,888.16 B | 57.3929% |
| F07 | Correct unchanged selective releases | 256 / 256 | 100% |
| F08 | Inappropriate selective original releases | 0 / 416 | 0% |
| F09 | Sparse dependency revalidation | 3.8612 / 14.0516 | +72.5213% |
| F10 | Adaptive versus M6 selective, heterogeneous | 278.7740 / 156.4181 | −78.2236% |
| F11 | Procedure-only execution | 2,048 / 2,048 | 100% |
| F12 | Correct reinterpretation gain | 32 / 32 versus 0 / 32 | +100 pp |

## What explains the reversal?

The following diagnostics use the same 32,000 shift requests. Stale occupancy sums obsolete entries across pre-lookup observations. Displacement counts evicted keys needed again within the lifetime.

| Policy | Wall ms | Stale slot observations | Hot hits | Displacements |
|---|---:|---:|---:|---:|
| Cost | 123.6680 | 89,216 | 2,272 | 27,168 |
| Extra scan only | 121.3916 | 89,216 | 2,272 | 27,168 |
| Price without frequency | 109.4983 | 70,616 | 5,734 | 23,706 |
| Suspend stale score | 45.8494 | 4,160 | 23,008 | 6,432 |
| Demote stale score | 45.4905 | 4,160 | 23,008 | 6,432 |
| Purge before cost ranking | 46.7403 | 0 | 23,008 | 6,432 |
| LRU | 22.6715 | 4,160 | 29,440 | 0 |
| Purge before LRU | 21.7929 | 0 | 29,440 | 0 |

The extra scan preserved the failure. Removing frequency alone recovered few hits. Making stale entries first eviction candidates recovered as many hits as removing them outright. Both scores rank below every active price here. The intervention implicates competition for slots under stale priority. Immediate physical removal was unnecessary for this hit recovery.

With zero obsolete occupancy under both purged policies, LRU still had 6,432 more hits. Popularity rotates every 100 requests while revision changes every 75. A currently valid but out-of-demand key can still displace another. This is a plausible explanation for the residual gap, not a separately isolated cause. These are instrumented R5.1 policy comparisons using expanded tables. They cannot assign an exact fraction of historical M6 wall time to each cause.

## Archiving and restoration

At 1,000 expensive requests fixed tiers served 2,816 disk restorations and no compact hits. They reduced live resident bytes against unrestricted retention, which took just 25.5713 ms. The byte comparison includes common metadata and excludes unused capacity, allocator overhead and filesystem cache. It is distinct from the timing comparison against bounded LRU.

At 10,000 expensive requests fixed tiers took 556.0704 ms versus 909.4457 ms for LRU, saving 38.86%. This was the first positive tested point. The exact crossover is unknown. Cheap seasonal archiving still took 4.16 times LRU at 10,000. Do not substitute longer lifetimes for H2.

At 1,000 expensive requests 249.956 ms of the 287.964 ms fixed wall total lay outside the individual stage clocks. This includes file creation, final synchronisation and close, instrumentation and other overhead. We cannot attribute the loss solely to any one of them. On heterogeneous demand adaptive wrote 360 bytes and read 21,408 bytes with zero successful disk restorations and 831 compact hits. Adaptive lost at every tested length. Valid cost took 135.4629 ms at 1,000, a descriptive comparison only. Keep the selected comparator fixed.

Selective restoration rebuilt one affected component per sparse event. The seven unrelated components remained available. H3 includes a change of verification algorithm as well as scope. A targeted repair alternative took 3.9052 ms. Blind restoration produced 608 answer disagreements across all events, including unnecessary refusals on truncated input. Its 384 inappropriate original releases are a different count. All validated arms passed. A correct reconstruction after rejecting a damaged record is not an original release.

## What survived loss of experience?

Procedure-only, transplanted and archived instances all answered every angular exam request. The archived source enabled all 32 reinterpretations. Without it the procedure-only instances abstained on every revision. The construction deliberately maps two origins to one procedure and the revision rule requires the missing component. These are paired synthetic examples, with 16 distinct sums and repeated requests. The result establishes information loss for this representation. It does not establish that every revision requires original observations.

## Accounting and release

Controller 286.859 s, 103,795,945 logical bytes before summary, setup 6.995 s and snapshot writers 0.479 s within the campaign. Gross CPU package segment 7,223.68 J including controller and evaluation work. No per-arm energy, whole-machine energy or physically cold storage claim. Offline analysis took 133.58 s separately.

Codex review of the first operator Comprehensive campaign. [Census rights](r51-census.md) unchanged. Original AMI synthetic graphs, observations, revisions, archive fault copies and procedural tables only. Local read-only aggregation. No new external sources, media, training or teaching. Aggregate results CC0, writing CC BY 4.0. Keep archives, raw cells, manifests and machine records private. Preserve original failures and registration. Preregister a new population before isolating file lifecycle overhead or validity versus demand change.
