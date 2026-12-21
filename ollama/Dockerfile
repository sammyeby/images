# syntax=docker/dockerfile:1
ARG BUILDPLATFORM
# Retain the exact upstream native CPU payload; rebuild the vulnerable Go binary.
FROM --platform=linux/amd64 docker.io/ollama/ollama@sha256:d77166071334b4e4f1047054cbf9492e444b2d34dcd4b4dea571ef3aeeed896d AS native
RUN set -eu; mkdir /cpu; \
    find /usr/lib/ollama -mindepth 1 -maxdepth 1 ! -type d ! -name include -exec cp -a '{}' /cpu/ ';'; \
    test -x /cpu/llama-server; test -f /cpu/libggml-base.so

# Rebuild with the Go standard-library fixes in 1.27.5.
FROM --platform=${BUILDPLATFORM} docker.io/library/golang:1.27.5-bookworm@sha256:d545147393d9f53226bb60624f0f53a6173493c9d3eb456ec800e15b9152036e AS build
ENV GOTOOLCHAIN=local GOFLAGS=-mod=readonly
RUN apt-get update && apt-get install -y --no-install-recommends cmake binutils \
    && if [ "$(go env GOARCH)" != amd64 ]; then apt-get install -y --no-install-recommends gcc-x86-64-linux-gnu g++-x86-64-linux-gnu; fi \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /source
# Tag replacement fails the content hash; source commit is recorded below.
RUN curl --fail --silent --show-error --location --proto '=https' --tlsv1.2 --max-time 120 \
      https://codeload.github.com/ollama/ollama/tar.gz/refs/tags/v0.40.25 -o /tmp/source.tar.gz \
    && echo '33e9393f443f0fc3c0ce10441a4fe9b5988d61647266755dad2ff5abe6553e6d  /tmp/source.tar.gz' | sha256sum -c - \
    && tar -xzf /tmp/source.tar.gz --strip-components=1 -C /source && rm /tmp/source.tar.gz
COPY go.mod go.sum ./
RUN go mod download && go mod verify \
    && go test -timeout 180s ./api ./envconfig ./parser ./template ./format ./types/model ./server ./llm
RUN set -eu; export CC=gcc CXX=g++; \
    if [ "$(go env GOARCH)" != amd64 ]; then export CC=x86_64-linux-gnu-gcc CXX=x86_64-linux-gnu-g++; fi; \
    CGO_ENABLED=1 GOOS=linux GOARCH=amd64 go build -trimpath -buildmode=pie \
      -ldflags='-w -s -X github.com/ollama/ollama/version.Version=0.40.25 -X github.com/ollama/ollama/server.mode=release' \
      -o /out/ollama .; \
    readelf -h /out/ollama | grep 'Advanced Micro Devices X86-64'
# Build the license tool natively, then scan the cross-compiled target graph.
RUN GOFLAGS= go install github.com/google/go-licenses/v2@v2.0.1 \
    && install -D /go/bin/go-licenses /tmp/license-build/go-licenses-v2.0.1/go-licenses
RUN set -eu; if [ "$(go env GOARCH)" != amd64 ]; then export CC=x86_64-linux-gnu-gcc CXX=x86_64-linux-gnu-g++; fi; \
    cmake -DGO_EXECUTABLE=/usr/local/go/bin/go -DSOURCE_DIR=/source \
      -DBINARY_DIR=/tmp/license-build -DOUTPUT_DIR=/out -DTARGETS=linux/amd64 \
      -P cmake/generate_go_license.cmake

FROM --platform=linux/amd64 docker.io/library/ubuntu:24.04@sha256:541f4bc68ba6724c7bbf055e3f8e9fd1be134f690a5521a22e7904249ed82f09 AS runtime
RUN apt-get update && apt-get upgrade -y \
    && apt-get install -y --no-install-recommends ca-certificates curl libstdc++6 libgomp1 libopenblas0 \
    && rm -rf /var/lib/apt/lists/* \
    && if getent passwd 1000 >/dev/null; then \
         test "$(getent passwd 1000 | cut -d: -f1)" = ubuntu; \
         test "$(getent group 1000 | cut -d: -f1)" = ubuntu; \
         usermod --login ollama --home /home/ollama --shell /usr/sbin/nologin ubuntu; groupmod --new-name ollama ubuntu; \
       else groupadd --gid 1000 ollama; \
         useradd --uid 1000 --gid 1000 --no-create-home --home-dir /home/ollama --shell /usr/sbin/nologin ollama; fi \
    && install -d -m 700 -o 1000 -g 1000 /home/ollama /home/ollama/.ollama
COPY --from=native /cpu/ /usr/lib/ollama/
COPY --from=build /out/ollama /usr/bin/ollama
COPY --from=build /out/GO_LICENSE /usr/lib/ollama/GO_LICENSE
LABEL org.opencontainers.image.source="https://github.com/sammyeby/images" \
      org.opencontainers.image.title="SamSoft Technologies Ollama CPU" \
      org.opencontainers.image.vendor="SamSoft Technologies" \
      org.opencontainers.image.version="0.40.25-cpu-r1" \
      io.bysamio.ollama.upstream-commit="8a71c43b48a2f3adc89651b62d0ee95060f08cea" \
      io.bysamio.ollama.native-payload="sha256:d77166071334b4e4f1047054cbf9492e444b2d34dcd4b4dea571ef3aeeed896d"
ENV HOME=/home/ollama OLLAMA_HOST=0.0.0.0:11434 OLLAMA_NO_CLOUD=1 \
    OLLAMA_MODELS=/home/ollama/.ollama/models OLLAMA_MAX_LOADED_MODELS=1 OLLAMA_NUM_PARALLEL=1 \
    OLLAMA_CONTEXT_LENGTH=4096 OLLAMA_MAX_QUEUE=4
USER 1000:1000
EXPOSE 11434
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
    CMD curl --fail --silent --max-time 3 http://127.0.0.1:11434/api/version >/dev/null || exit 1
ENTRYPOINT ["/usr/bin/ollama"]
CMD ["serve"]
