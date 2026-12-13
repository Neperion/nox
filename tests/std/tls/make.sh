#!/bin/sh
# Makes the certificates and keys of tests/std/tls.nox (run from this
# folder, with OpenSSL 3): a P-256 root, and "localhost" leaves with a
# P-256 key (PKCS #8), a P-384 key (SEC 1, "EC PRIVATE KEY") and an Ed25519
# key, valid from 2026-11-01 to 2027-12-01 (the test checks them at
# 2026-12-01). Each NAME.pem is the leaf then the root; NAME.key its key.
set -eu
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT INT TERM
cat > "$work/ca.cnf" <<'CNF'
[ ca ]
default_ca = test
[ test ]
database = $ENV::WORK/index.txt
new_certs_dir = $ENV::WORK
serial = $ENV::WORK/serial
policy = anything
unique_subject = no
email_in_dn = no
default_md = sha256
[ anything ]
commonName = supplied
[ root ]
basicConstraints = critical, CA:TRUE
keyUsage = critical, keyCertSign, cRLSign
[ leaf ]
basicConstraints = critical, CA:FALSE
extendedKeyUsage = serverAuth
subjectAltName = DNS:localhost
CNF
export WORK="$work"
: > "$work/index.txt"
openssl rand -hex 16 > "$work/serial"

# sign SECTION SUBJECT KEY OUT [openssl ca options...]: signed by the root
sign() {
    section=$1 subject=$2 key=$3 out=$4
    shift 4
    openssl req -new -key "$key" -subj "/CN=$subject" -out "$work/req.csr" 2> /dev/null
    openssl ca -batch -notext -config "$work/ca.cnf" -extensions "$section" \
        -startdate 20261101000000Z -enddate 20271201000000Z -keyfile "$work/root.key" \
        -in "$work/req.csr" -out "$out" "$@" 2> /dev/null
}

openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:P-256 -out "$work/root.key"
sign root 'Nox TLS Test Root' "$work/root.key" root.pem -selfsign
openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:P-256 -out p256.key
openssl ecparam -name secp384r1 -genkey -noout -out p384.key
openssl genpkey -algorithm ed25519 -out ed25519.key
for kind in p256 p384 ed25519; do
    sign leaf localhost $kind.key "$work/$kind.pem" -cert root.pem
    cat "$work/$kind.pem" root.pem > $kind.pem
done
echo "wrote root.pem and p256, p384, ed25519 (.pem and .key)"
