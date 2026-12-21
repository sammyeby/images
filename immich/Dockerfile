# Retain upstream web/CLI interface, media tools and plugins; rebuild Node code
# from the exact release source with the committed pnpm security patch.
# Preserve the current FUTO fork, including its disabled self-update contract.
# Source: https://github.com/futo-org/restic/blob/520db2dd422dfb223e974d75866d7e200f2ac0be/docker/Dockerfile.futo
FROM golang:1.27.5-bookworm@sha256:d545147393d9f53226bb60624f0f53a6173493c9d3eb456ec800e15b9152036e AS restic-builder
ENV GOTOOLCHAIN=local GOFLAGS=-mod=readonly
WORKDIR /source
ADD https://codeload.github.com/futo-org/restic/tar.gz/520db2dd422dfb223e974d75866d7e200f2ac0be /tmp/restic-source.tar.gz
RUN echo 'cd9717015a57987fda8531b1fba0335952b7ff66fd1ed0061ece7c1bdfae945c  /tmp/restic-source.tar.gz' | sha256sum -c - && \
    tar -xzf /tmp/restic-source.tar.gz --strip-components=1 -C /source
COPY patches/restic-dependencies.patch /tmp/restic-dependencies.patch
# CVE-2026-63209, CVE-2026-56854, CVE-2026-78661, CVE-2026-78669,
# CVE-2026-56851 / CVE-2026-56852, CVE-2026-84304 / CVE-2026-84445,
# and CVE-2026-97044 / CVE-2026-97048 / CVE-2026-97049.
RUN apt-get update && apt-get install -y --no-install-recommends patch python-is-python3 && \
    rm -rf /var/lib/apt/lists/* && \
    patch -p1 < /tmp/restic-dependencies.patch && go mod download && go mod verify
# Upstream permission/error-path tests require an unprivileged process and
# invoke Python. Match that test environment rather than running them as root.
RUN useradd --uid 1000 --create-home restic-build && mkdir /out && \
    chown -R 1000:1000 /source /go /out
ENV HOME=/home/restic-build
USER 1000:1000
RUN RESTIC_TEST_FUSE=0 go test -timeout 180s ./internal/archiver/... ./cmd/restic/... && \
    CGO_ENABLED=0 go build -trimpath -ldflags '-s -w' -tags disable_grpc_modules -o /out/restic ./cmd/restic

FROM ghcr.io/immich-app/immich-server:v4.0.0@sha256:88829492f94adbfd74200408039fb0be870ebeff1c374976a55a8bfdc7f90ed0 AS upstream

FROM ghcr.io/immich-app/base-server-dev:202612172100@sha256:b875868fe826e9259ebd17e71865b53e4853a4e956f1fe2c41c67245d23536b0 AS builder
ENV CI=1 PNPM_HOME=/opt/pnpm PATH="/opt/pnpm/bin:$PATH"
# pnpm 12 ships native executables. Pin both supported builder architectures;
# do not let its JavaScript launcher download an unchecked binary at build time.
ADD https://registry.npmjs.org/@pnpm/exe.linux-x64/-/exe.linux-x64-12.26.0.tgz /tmp/pnpm-amd64.tgz
ADD https://registry.npmjs.org/@pnpm/exe.linux-arm64/-/exe.linux-arm64-12.26.0.tgz /tmp/pnpm-arm64.tgz
RUN echo '31988c493902f1bb87dc419f903a28b5cd96bc4ff9b54cd786b33a855702803592ed66d4ec079f8cb029ee1123070ef813cf095e0969eddf80d0149b46df75c8  /tmp/pnpm-amd64.tgz' | sha512sum -c - && \
    echo '52b2865e97139af9bb4bc9c43027099349d1abf1adb8953e6e161a5ed8d0ffd9ca4fd1c420d98c2c46497a58bdc1f81f82bf9c58fd61bf848f860640384457ff  /tmp/pnpm-arm64.tgz' | sha512sum -c - && \
    mkdir -p /opt/pnpm/bin && \
    tar -xzf "/tmp/pnpm-$(dpkg --print-architecture).tgz" --strip-components=1 -C /opt/pnpm/bin && \
    chmod 755 /opt/pnpm/bin/pnpm
ADD https://codeload.github.com/immich-app/immich/tar.gz/refs/tags/v4.0.0 /tmp/source.tar.gz
RUN echo '9e29ebacfdbe1dcbc553d97128c4775ae90a62f5bc30c1803a996829443575b1  /tmp/source.tar.gz' | sha256sum -c - && \
    mkdir -p /usr/src/app && tar -xzf /tmp/source.tar.gz --strip-components=1 -C /usr/src/app
WORKDIR /usr/src/app
# Reuse the native addon from the same upstream release and platform. pnpm
# injects this workspace package during install, so populate dist first.
COPY --from=upstream /usr/src/app/server/node_modules/@immich/native-core/dist ./native/crates/native_core_node/dist
COPY patches/dependencies.patch /tmp/dependencies.patch
COPY patches/nestjs-zod-5.5.0.patch /usr/src/app/patches/nestjs-zod@5.5.0.patch
RUN patch -p1 < /tmp/dependencies.patch && \
    pnpm --filter immich... --filter @immich/cli... install --frozen-lockfile --ignore-scripts
# Follow the upstream native build allowlist after the script-disabled install.
RUN pnpm --filter immich rebuild bcrypt better-sqlite3 && \
    pnpm --filter @immich/sdk build && pnpm --filter @immich/plugin-sdk build && \
    pnpm --filter immich build && pnpm --filter @immich/cli build && \
    pnpm --filter immich --prod --no-optional deploy /output/server-pruned && \
    pnpm --filter @immich/cli --prod --no-optional deploy /output/cli-pruned
# Audit the deployed lockfiles: unrelated docs/web development dependencies are
# not part of either deployed workspace. HIGH/CRITICAL still fail this build.
RUN mkdir -p /output/audits && \
    (cd /output/server-pruned && pnpm audit --prod --audit-level high --json > /output/audits/server.json) && \
    (cd /output/cli-pruned && pnpm audit --prod --audit-level high --json > /output/audits/cli.json)

FROM upstream AS runtime
USER root
LABEL org.opencontainers.image.title="SamSoft Technologies Immich" \
    org.opencontainers.image.vendor="SamSoft Technologies" \
    org.opencontainers.image.source="https://github.com/sammyeby/images" \
    org.opencontainers.image.version="4.0.0-r1" \
    org.opencontainers.image.licenses="AGPL-3.0-only"
# CVE-2026-111497: native image decoders use Debian Brotli.
# Use the Debian CA bundle explicitly so APT can verify the PGDG HTTPS mirror.
RUN apt-get -o Acquire::https::CAInfo=/etc/ssl/certs/ca-certificates.crt \
      -o APT::Update::Error-Mode=any update && \
    apt-get -o Acquire::https::CAInfo=/etc/ssl/certs/ca-certificates.crt upgrade -y && \
    dpkg --compare-versions "$(dpkg-query -W -f='${Version}' libbrotli1)" ge '1.1.0-2+deb13u1' && \
    rm -rf /var/lib/apt/lists/* /usr/src/app/server /usr/src/app/cli && \
    rm -rf /usr/local/lib/node_modules/npm /usr/local/lib/node_modules/corepack && \
    rm -f /usr/local/bin/npm /usr/local/bin/npx /usr/local/bin/corepack /usr/local/bin/pnpm /usr/local/bin/pnpx
COPY --from=builder /output/server-pruned /usr/src/app/server
COPY --from=builder /output/cli-pruned /usr/src/app/cli
COPY --from=builder /output/audits /usr/share/bysamio/audits
# Replace the vulnerable bundled executable; retain all FUTO backup features.
COPY --from=restic-builder /out/restic /usr/local/bin/restic
RUN ln -s ../../cli/bin/immich /usr/src/app/server/bin/immich
RUN install -d -o 1000 -g 1000 /cache
ENV HOME=/tmp
USER 1000:1000
