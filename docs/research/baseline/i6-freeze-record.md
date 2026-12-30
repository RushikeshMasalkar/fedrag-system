# I6 clean v1 freeze

The [specification](../../../configs/baselines/i6_clean_v1.yaml) binds
the [I6 configuration](baseline-configuration.md) to execution commit
`bd38c3d550afa36a618a3cfae1a53ea34969eed3`. Its SHA-256 over compact,
key-sorted JSON excluding the fingerprint itself is
`37b2e81361fae392a45977ee53f9d409ce3906b8c1dfbf3ebf77fcc9022e8909`.

Planning verifies this constant, file digests, prompt and schema hashes,
and standard plans. Model downloads use the existing pinned checksums.
The J2 plan invokes the I6 path with I5 generation and H4 replay.
Only fixture construction, orchestration and post-decision reporting differ.
A mismatch blocks execution. Investigate it against the reference revision
before any new version. Do not refresh hashes to bypass a failure.
Random citation handles and GPU execution can still vary across builds.

Phase 3J execution revision `3991aa4c2e7e3ba68160cdb600f847d22260468e` is pinned in the subsequent notebook checkpoint.
