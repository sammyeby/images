ARG POSTGRES_BASE=postgres:17.12-alpine@sha256:84962f84a57fd2e6333de040999ad81cb6497e10bbf428579955fec06c5db325
FROM ${POSTGRES_BASE} AS extensions
USER root
# Compile against this server's pg_config, musl and LLVM 22 toolchain.
RUN apk upgrade --no-cache && apk add --no-cache \
    build-base clang22 clang22-dev llvm22-dev rust cargo rustfmt linux-headers openssl-dev
WORKDIR /build
ADD https://codeload.github.com/pgvector/pgvector/tar.gz/refs/tags/v1.0.0 /build/pgvector.tar.gz
ADD https://codeload.github.com/supervc-stack/VectorChord/tar.gz/refs/tags/1.1.1 /build/vchord.tar.gz
RUN echo '4c51677b5620bce4544f06b34e354805ce05662be58927ae6119ce54c4d15952  pgvector.tar.gz' | sha256sum -c - && \
    echo 'd70b5595bfc852f1f24c05c0a40272e7deecbb0ddf8ffdddec5afa42c2392b1e  vchord.tar.gz' | sha256sum -c - && \
    tar -xzf pgvector.tar.gz && tar -xzf vchord.tar.gz
# PostgreSQL headers can include float.h before pgvector enables C's FLT16_MAX.
# Alpine's ARM64 compiler exposes the same limit as __FLT16_MAX__.
RUN make -C pgvector-1.0.0 OPTFLAGS='' PG_CPPFLAGS=-DFLT16_MAX=__FLT16_MAX__ -j2 && \
    make -C pgvector-1.0.0 install DESTDIR=/extensions
WORKDIR /build/VectorChord-1.1.1
ENV PG_CONFIG=/usr/local/bin/pg_config \
    CC=clang-22 \
    CARGO_BUILD_JOBS=2
# xtask invokes cargo internally. Verify that its offline build preserves the lock.
RUN cargo fetch --locked && sha256sum Cargo.lock > /tmp/cargo-lock.sha256 && \
    CARGO_NET_OFFLINE=true make build && sha256sum -c /tmp/cargo-lock.sha256 && \
    make install DESTDIR=/extensions

FROM ${POSTGRES_BASE} AS runtime
USER root
LABEL org.opencontainers.image.title="SamSoft Technologies PostgreSQL for Immich" \
    org.opencontainers.image.vendor="SamSoft Technologies" \
    org.opencontainers.image.source="https://github.com/sammyeby/images" \
    org.opencontainers.image.version="17.12-vchord1.1.1-vector1.0.0-r1" \
    org.opencontainers.image.licenses="PostgreSQL AND Apache-2.0 AND AGPL-3.0-only"
RUN apk upgrade --no-cache && apk add --no-cache libgcc libstdc++ && \
    rm -f /usr/local/bin/gosu && \
    deluser postgres && addgroup -g 1001 -S postgres && \
    adduser -u 1001 -S -D -G postgres -H -h /var/lib/postgresql -s /bin/sh postgres && \
    mkdir -p /var/lib/postgresql/pgdata /var/run/postgresql /docker-entrypoint-initdb.d && \
    chown -R 1001:1001 /var/lib/postgresql /var/run/postgresql /docker-entrypoint-initdb.d && \
    chmod 700 /var/lib/postgresql/pgdata && chmod 775 /var/run/postgresql
COPY --from=extensions /extensions/ /
COPY --chmod=755 entrypoint.sh /usr/local/bin/bysamio-entrypoint.sh
ENV PGDATA=/var/lib/postgresql/pgdata \
    POSTGRES_INITDB_ARGS="--auth-host=scram-sha-256 --auth-local=scram-sha-256"
WORKDIR /var/lib/postgresql
USER 1001:1001
ENTRYPOINT ["/usr/local/bin/bysamio-entrypoint.sh"]
CMD ["postgres", "-c", "shared_preload_libraries=vchord.so"]
HEALTHCHECK --interval=10s --timeout=5s --start-period=30s --retries=5 \
    CMD pg_isready -U "${POSTGRES_USER:-postgres}" -d "${POSTGRES_DB:-postgres}"
