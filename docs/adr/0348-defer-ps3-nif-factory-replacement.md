# ADR 0348: Defer PS3 NIF factory replacement

## Status

Accepted as a diagnostic conclusion; the timing overlay was removed from the rolling baseline.

## Context

WP1225 measured 75,812 microseconds of NIF parse-body work across 42 cold distant templates. Each NIF record resolves its type string through a static ordered constructor factory, making a PS3-only hash table or other lookup structure a plausible optimization. Changing that structure without measuring its share could add code and memory for negligible benefit.

## Decision

WP1227 timed the existing `factories.find` call for each record in the same bounded, path-identified cold-template sample. It changed no record construction, parsing, caching, rendering, or quality policy.

RPCS3 measured 980 constructor lookups at 6,163 microseconds within 94,412 microseconds of parse-body time, a 6.53% share that includes the overhead of two clocks per lookup. The dominant longboat performed 236 lookups in 1,128 microseconds within its 16,537-microsecond parse body, a 6.82% share.

## Consequences

Replacing the ordered factory is not justified as the next candidate because even eliminating all measured lookup cost would leave more than 93% of parse-body work untouched, and the attainable saving is lower than that bound. The probe passed ordinary save loading, exterior `(16,4)`, water, stereo/fixed UI, 108 distant instances, memory-floor, and fatal-line gates.

The diagnostic binaries and evidence remain reproducible, but the WP1227 source overlay is not part of the rolling baseline and no hardware package was created. The next parse investigation should split record decoding from `Record::post`; the alternative renderer target is the 42 unique image misses measured by WP1225.
