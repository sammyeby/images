# Use the official v4.0.0 CPU worker and ONNX runtime.
ARG UPSTREAM=ghcr.io/immich-app/immich-machine-learning:v4.0.0@sha256:bf48002b2d1a0e0a63fd4c9d9f43e554fc92c3f488bcf11952f3efe33fb5ca87
FROM ${UPSTREAM} AS patches
COPY --from=ghcr.io/astral-sh/uv:0.8.15@sha256:a5727064a0de127bdb7c9d3c1383f3a9ac307d9f2d8a391edc7896c54289ced0 /uv /usr/local/bin/uv
COPY security/patches.lock /tmp/patches.lock
COPY verify_environment.py replace-orjson.py /tmp/
COPY json_output.py /usr/src/immich_ml/json_output.py
# PYSEC-2026-4403 through PYSEC-2026-4406 have no released orjson fix.
RUN uv pip install --python /opt/venv/bin/python --no-deps --no-build --require-hashes --no-cache -r /tmp/patches.lock && \
    /opt/venv/bin/python /tmp/replace-orjson.py /usr/src/immich_ml && \
    uv pip uninstall --python /opt/venv/bin/python orjson && \
    /opt/venv/bin/python /tmp/verify_environment.py

FROM ${UPSTREAM} AS runtime
LABEL org.opencontainers.image.title="SamSoft Technologies Immich Machine Learning" \
    org.opencontainers.image.vendor="SamSoft Technologies" \
    org.opencontainers.image.source="https://github.com/sammyeby/images"
# Refresh the pinned Debian filesystem: CVE-2026-109518 (apt) and
# CVE-2026-76844 / CVE-2026-85091 (zlib) have Trixie security backports.
RUN apt-get update && apt-get upgrade -y && rm -rf /var/lib/apt/lists/*
# Replace the environment completely; merging leaves old vulnerable dist-info.
RUN rm -rf /opt/venv
COPY --from=patches /opt/venv /opt/venv
COPY --from=patches /usr/src/immich_ml /usr/src/immich_ml
# The runtime has no installer use. Remove pip and its vulnerable vendored copies,
# including setuptools70, msgpack, certifi and urllib3; do not hide their metadata.
RUN /usr/local/bin/python3 -m pip uninstall -y pip && \
    groupadd --gid 1000 immich && useradd --uid 1000 --gid 1000 --no-create-home --shell /usr/sbin/nologin immich
USER 1000:1000
# Preserve the existing offline model-cache layout across the v4 upgrade.
ENV IMMICH_HOST=0.0.0.0 \
    MACHINE_LEARNING_MODEL_REVISION=main \
    MACHINE_LEARNING_WORKERS=1 \
    MACHINE_LEARNING_REQUEST_THREADS=1 \
    MACHINE_LEARNING_MODEL_INTER_OP_THREADS=1 \
    MACHINE_LEARNING_MODEL_INTRA_OP_THREADS=1 \
    MACHINE_LEARNING_MODEL_TTL=60
