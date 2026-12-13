#!/bin/sh
# Makes the test certificates of tests/std/x509.nox (run from this folder,
# with OpenSSL 3): a root (RSA 2048), an intermediate (P-384, signed with
# RSA-PSS), leaves with P-256, RSA 3072 and Ed25519 keys, an expired one,
# and a CA with name constraints, as DER. The test checks them at
# 2026-12-01: they are valid from 2026-11-01 to 2027-12-01 (the expired
# one from 2026-09-02 to 2026-11-30).
set -eu
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT INT TERM

# `openssl ca` with a throwaway database and the extensions of ext.cnf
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
CNF
cat > "$work/ext.cnf" <<'CNF'
[ root ]
basicConstraints = critical, CA:TRUE
keyUsage = critical, keyCertSign, cRLSign
[ inter ]
basicConstraints = critical, CA:TRUE, pathlen:0
keyUsage = critical, keyCertSign, cRLSign
[ constrained ]
basicConstraints = critical, CA:TRUE
keyUsage = critical, keyCertSign, cRLSign
nameConstraints = critical, permitted;DNS:ok.test
[ leaf_ec ]
basicConstraints = critical, CA:FALSE
extendedKeyUsage = serverAuth
subjectAltName = DNS:localhost, DNS:*.nox.test, IP:127.0.0.1
[ localhost ]
basicConstraints = critical, CA:FALSE
extendedKeyUsage = serverAuth
subjectAltName = DNS:localhost
[ nc_ok ]
basicConstraints = critical, CA:FALSE
extendedKeyUsage = serverAuth
subjectAltName = DNS:a.ok.test
[ nc_bad ]
basicConstraints = critical, CA:FALSE
extendedKeyUsage = serverAuth
subjectAltName = DNS:a.bad.test
CNF
export WORK="$work"
: > "$work/index.txt"
openssl rand -hex 16 > "$work/serial"

# sign SECTION SUBJECT KEY ISSUER_CERT ISSUER_KEY OUT START END [openssl ca options...]:
# OUT.der (and $work/OUT.pem); ISSUER_CERT `self` for a self-signed one
sign() {
    section=$1 subject=$2 key=$3 issuer=$4 issuer_key=$5 out=$6 start=$7 end=$8
    shift 8
    openssl req -new -key "$key" -subj "/CN=$subject" -out "$work/req.csr" 2> /dev/null
    if [ "$issuer" = self ]; then
        set -- -selfsign "$@"
    else
        set -- -cert "$issuer" "$@"
    fi
    openssl ca -batch -notext -config "$work/ca.cnf" -extfile "$work/ext.cnf" -extensions "$section" \
        -startdate "$start" -enddate "$end" -keyfile "$issuer_key" \
        -in "$work/req.csr" -out "$work/out.pem" "$@" 2> /dev/null
    openssl x509 -in "$work/out.pem" -outform DER -out "$out.der"
    cp "$work/out.pem" "$work/$out.pem"
}

from=20261101000000Z
to=20271201000000Z
openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048 -out "$work/root.key" 2> /dev/null
openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:P-384 -out "$work/inter.key"
openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:P-256 -out "$work/leaf.key"
openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:3072 -out "$work/rsa.key" 2> /dev/null
openssl genpkey -algorithm ed25519 -out "$work/ed.key"
openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:P-256 -out "$work/constrained.key"

sign root 'Nox Test Root' "$work/root.key" self "$work/root.key" root $from $to
sign inter 'Nox Test Intermediate' "$work/inter.key" "$work/root.pem" "$work/root.key" inter $from $to \
    -sigopt rsa_padding_mode:pss -sigopt rsa_pss_saltlen:digest -sigopt rsa_mgf1_md:sha256
sign constrained 'Nox Constrained' "$work/constrained.key" "$work/root.pem" "$work/root.key" cinter $from $to
sign leaf_ec localhost "$work/leaf.key" "$work/inter.pem" "$work/inter.key" leaf_ec $from $to -md sha384
sign localhost localhost "$work/rsa.key" "$work/inter.pem" "$work/inter.key" leaf_rsa $from $to
sign localhost localhost "$work/ed.key" "$work/inter.pem" "$work/inter.key" leaf_ed $from $to
sign localhost localhost "$work/leaf.key" "$work/inter.pem" "$work/inter.key" leaf_old 20260902000000Z 20261130000000Z
sign nc_ok a.ok.test "$work/leaf.key" "$work/cinter.pem" "$work/constrained.key" leaf_nc_ok $from $to
sign nc_bad a.bad.test "$work/leaf.key" "$work/cinter.pem" "$work/constrained.key" leaf_nc_bad $from $to
echo "wrote root, inter, cinter and leaf_{ec,rsa,ed,old,nc_ok,nc_bad}.der"
