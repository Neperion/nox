# Makes the certificates and keys of tests/std/tls.nox (run from this
# folder): a P-256 root, and "localhost" leaves with a P-256 key (PKCS #8),
# a P-384 key (SEC 1, "EC PRIVATE KEY") and an Ed25519 key, valid from
# 2026-11-01 to 2027-12-01 (the test checks them at 2026-12-01).
# Needs the `cryptography` package.
import datetime
from cryptography import x509
from cryptography.x509.oid import NameOID, ExtendedKeyUsageOID
from cryptography.hazmat.primitives import hashes, serialization as s
from cryptography.hazmat.primitives.asymmetric import ec, ed25519

nb = datetime.datetime(2026, 11, 1, tzinfo=datetime.timezone.utc)
na = datetime.datetime(2027, 12, 1, tzinfo=datetime.timezone.utc)

def name(cn):
    return x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, cn)])

def cert(subject, key, issuer, ikey, ca):
    b = (x509.CertificateBuilder().subject_name(name(subject)).issuer_name(name(issuer))
         .public_key(key.public_key()).serial_number(x509.random_serial_number())
         .not_valid_before(nb).not_valid_after(na)
         .add_extension(x509.BasicConstraints(ca=ca, path_length=None), critical=True))
    if ca:
        b = b.add_extension(x509.KeyUsage(False, False, False, False, False, True, True, False, False), critical=True)
    else:
        b = b.add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
        b = b.add_extension(x509.SubjectAlternativeName([x509.DNSName('localhost')]), critical=False)
    return b.sign(ikey, hashes.SHA256())

def pem(c):
    return c.public_bytes(s.Encoding.PEM)

rk = ec.generate_private_key(ec.SECP256R1())
root = cert('Nox TLS Test Root', rk, 'Nox TLS Test Root', rk, True)
open('root.pem', 'wb').write(pem(root))
keys = {
    'p256': (ec.generate_private_key(ec.SECP256R1()), s.PrivateFormat.PKCS8),
    'p384': (ec.generate_private_key(ec.SECP384R1()), s.PrivateFormat.TraditionalOpenSSL),
    'ed25519': (ed25519.Ed25519PrivateKey.generate(), s.PrivateFormat.PKCS8),
}
for kind, (key, form) in keys.items():
    leaf = cert('localhost', key, 'Nox TLS Test Root', rk, False)
    open(f'{kind}.pem', 'wb').write(pem(leaf) + pem(root))
    open(f'{kind}.key', 'wb').write(key.private_bytes(s.Encoding.PEM, form, s.NoEncryption()))
