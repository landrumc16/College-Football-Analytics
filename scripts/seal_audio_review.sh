#!/usr/bin/env bash
# Print a folder to the job log, encrypted to the session's public key. Logs and artifacts of a public repository can be
# read by anyone, and Journal audio is not approved for public distribution.
set -euo pipefail
dir="$1"; key="$2"; name="$3"; tmp=$(mktemp -d)
openssl rand -hex 32 > "$tmp/pass"
tar -C "$dir" -cf - . | openssl enc -aes-256-cbc -pbkdf2 -pass "file:$tmp/pass" -out "$tmp/body"
echo "BEGIN-SEALED $name $(openssl pkeyutl -encrypt -pubin -inkey "$key" -pkeyopt rsa_padding_mode:oaep -in "$tmp/pass" | base64 -w0) $(sha256sum < "$tmp/body" | cut -d' ' -f1)"
base64 -w 1000 "$tmp/body"
echo "END-SEALED $name"
rm -rf "$tmp"
