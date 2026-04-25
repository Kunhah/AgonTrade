# syntax=docker/dockerfile:1.7
ARG RUST_VERSION=1.88
FROM rust:${RUST_VERSION}-slim AS builder

WORKDIR /app
ARG CARGO_INCREMENTAL=0
ENV CARGO_INCREMENTAL=${CARGO_INCREMENTAL} \
    CARGO_PROFILE_RELEASE_DEBUG=0 \
    CARGO_PROFILE_RELEASE_STRIP=symbols
RUN apt-get update \
 && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    ca-certificates \
    pkg-config \
    libssl-dev \
    binutils \
 && rm -rf /var/lib/apt/lists/*

COPY Cargo.toml Cargo.lock ./
RUN --mount=type=cache,id=agent-cargo-registry,target=/usr/local/cargo/registry,sharing=locked \
    --mount=type=cache,id=agent-cargo-git,target=/usr/local/cargo/git,sharing=locked \
    --mount=type=cache,id=agent-target,target=/app/target,sharing=locked \
    mkdir src \
 && printf 'fn main() {}\n' > src/main.rs \
 && cargo build --release \
 && rm -rf src

COPY src src
RUN --mount=type=cache,id=agent-cargo-registry,target=/usr/local/cargo/registry,sharing=locked \
    --mount=type=cache,id=agent-cargo-git,target=/usr/local/cargo/git,sharing=locked \
    --mount=type=cache,id=agent-target,target=/app/target,sharing=locked \
    rm -f /app/target/release/EpochalQuant /app/target/release/deps/EpochalQuant-* \
 && cargo build --release \
 && cp /app/target/release/EpochalQuant /app/epochalquant-agent \
 && (strip /app/epochalquant-agent || true)

FROM debian:bookworm-slim
WORKDIR /app

RUN apt-get update \
 && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends ca-certificates curl \
 && rm -rf /var/lib/apt/lists/*

# Run as an unprivileged user so a compromise of the agent does not yield root inside the container.
RUN groupadd --system --gid 10001 epochalquant \
 && useradd  --system --uid 10001 --gid epochalquant --home-dir /app --shell /usr/sbin/nologin epochalquant

COPY --from=builder /app/epochalquant-agent /usr/local/bin/epochalquant-agent

USER epochalquant

ENV PORT=3000
EXPOSE 3000
CMD ["/usr/local/bin/epochalquant-agent"]
