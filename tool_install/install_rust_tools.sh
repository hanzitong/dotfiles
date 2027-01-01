#!/usr/bin/env bash

set -euo pipefail

# Install build dependencies on Debian / Ubuntu
if command -v apt-get >/dev/null 2>&1; then
    sudo apt-get update
    sudo apt-get install -y \
        curl \
        build-essential \
        pkg-config \
        libssl-dev \
        cmake
fi

# Configure Cargo path
export CARGO_HOME="${CARGO_HOME:-$HOME/.cargo}"
export PATH="$CARGO_HOME/bin:$PATH"

# Install Rust and Cargo
if ! command -v cargo >/dev/null 2>&1; then
    curl --proto '=https' --tlsv1.2 \
        -sSf https://sh.rustup.rs |
        sh -s -- -y --profile minimal --no-modify-path
fi

# Crate name : executable name
tools=(
    "fd-find:fd"
    "ripgrep:rg"
    "eza:eza"
    "bat:bat"
    "du-dust:dust"
    "procs:procs"
    "bottom:btm"
    "sd:sd"
    "git-delta:delta"
    "zoxide:zoxide"
    "hyperfine:hyperfine"
    "atuin:atuin"
    "tealdeer:tldr"
    "tokei:tokei"
)

# Install CLI tools
for tool in "${tools[@]}"; do
    crate="${tool%%:*}"
    executable="${tool#*:}"

    if [[ -x "$CARGO_HOME/bin/$executable" ]]; then
        printf '[SKIP] %s is already installed\n' "$executable"
    else
        printf '[INSTALL] %s\n' "$crate"
        cargo install --locked --root "$CARGO_HOME" "$crate"
    fi
done

printf '\nAll Rust CLI tools installed successfully.\n'


