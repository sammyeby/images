# Immich machine learning CPU pilot

The official Immich v4.0.0 CPU worker is pinned by its multi-platform index.
The derivative updates filelock with a hash-verified wheel and replaces
orjson with Python and NumPy serialization for model responses. It removes
runtime pip and defaults to UID/GID 1000 and one CPU thread.

```sh
make build-local
make test
make scan
```

The runtime test owns and cleans only its nonce-labelled container/model volume.
It downloads six public default CLIP inputs by immutable revision and hash, then
proves actual visual/text HTTP vectors with `--network none`, effective 2816-MiB
memory/no-extra-swap/one-CPU limits, zero capabilities, malformed input refusal,
worker exit after inactivity and subsequent offline reload. No host media,
credentials or published ports are used. Model preparation needs a writable cache.

The home-server rollout supplies a separate internal API/worker network, encrypted
cache, read-only root, bounded tmpfs/logs and `HF_HUB_OFFLINE=1`. It enables Smart
Search only for the accepted sample; it does not enable faces, OCR or duplicates.
No hardware acceleration, new model or Paperless change is included.

The worker defaults `MACHINE_LEARNING_MODEL_REVISION` to `main` to keep existing
offline caches usable. Immich v4 stores the newer `v2` exports in a separate
revision directory.

The pinned index also supports local ARM64 testing. CI verifies and publishes
the native amd64 artifact with a unique `4.0.0-r1-<run>-<attempt>` tag;
consumers must pin its published digest. See [security assessment](security/REVIEW.md).
