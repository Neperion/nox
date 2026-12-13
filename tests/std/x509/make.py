# Makes the test certificates of tests/std/x509.nox (run from this folder):
# a root (RSA 2048), an intermediate (P-384, signed with RSA-PSS), leaves
# with P-256, RSA 3072 and Ed25519 keys, an expired one, and a CA with
# name constraints. Needs the `cryptography` package.
# Test PKI: root -> intermediate -> leaves (RSA, P-256, Ed25519 keys), as DER and PEM.
import datetime, sys
from cryptography import x509
from cryptography.x509.oid import NameOID, ExtendedKeyUsageOID
from cryptography.hazmat.primitives import hashes, serialization as s
from cryptography.hazmat.primitives.asymmetric import rsa, ec, ed25519, padding
now=datetime.datetime(2026,12,1,tzinfo=datetime.timezone.utc)
def name(cn): return x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,cn)])
def mk(subject, key, issuer, ikey, ca, sans=None, nb=now-datetime.timedelta(days=30), na=now+datetime.timedelta(days=365), pathlen=None, h=hashes.SHA256(), pss=False, nc=None):
    b=(x509.CertificateBuilder().subject_name(name(subject)).issuer_name(name(issuer)).public_key(key.public_key())
       .serial_number(x509.random_serial_number()).not_valid_before(nb).not_valid_after(na)
       .add_extension(x509.BasicConstraints(ca=ca,path_length=pathlen),critical=True))
    if ca: b=b.add_extension(x509.KeyUsage(False,False,False,False,False,True,True,False,False),critical=True)
    else: b=b.add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]),critical=False)
    if sans: b=b.add_extension(x509.SubjectAlternativeName(sans),critical=False)
    if nc: b=b.add_extension(nc,critical=True)
    if isinstance(ikey, ed25519.Ed25519PrivateKey): return b.sign(ikey,None)
    if pss: return b.sign(ikey,h,rsa_padding=padding.PSS(mgf=padding.MGF1(h),salt_length=h.digest_size))
    return b.sign(ikey,h)
rk=rsa.generate_private_key(65537,2048); ik=ec.generate_private_key(ec.SECP384R1())
root=mk('Nox Test Root',rk,'Nox Test Root',rk,True)
inter=mk('Nox Test Intermediate',ik,'Nox Test Root',rk,True,pathlen=0,pss=True)
DNS=x509.DNSName; IP=x509.IPAddress
import ipaddress
leaves={}
lk=ec.generate_private_key(ec.SECP256R1())
leaves['leaf_ec']=(lk,mk('localhost',lk,'Nox Test Intermediate',ik,False,[DNS('localhost'),DNS('*.nox.test'),IP(ipaddress.ip_address('127.0.0.1'))],h=hashes.SHA384()))
lr=rsa.generate_private_key(65537,3072)
leaves['leaf_rsa']=(lr,mk('localhost',lr,'Nox Test Intermediate',ik,False,[DNS('localhost')]))
le=ed25519.Ed25519PrivateKey.generate()
leaves['leaf_ed']=(le,mk('localhost',le,'Nox Test Intermediate',ik,False,[DNS('localhost')]))
leaves['leaf_old']=(lk,mk('localhost',lk,'Nox Test Intermediate',ik,False,[DNS('localhost')],na=now-datetime.timedelta(days=1),nb=now-datetime.timedelta(days=90)))
# constrained intermediate
ck=ec.generate_private_key(ec.SECP256R1())
cinter=mk('Nox Constrained',ck,'Nox Test Root',rk,True,nc=x509.NameConstraints(permitted_subtrees=[DNS('ok.test')],excluded_subtrees=None))
leaves['leaf_nc_ok']=(lk,mk('a.ok.test',lk,'Nox Constrained',ck,False,[DNS('a.ok.test')]))
leaves['leaf_nc_bad']=(lk,mk('a.bad.test',lk,'Nox Constrained',ck,False,[DNS('a.bad.test')]))
def w(n,c): open(n+'.der','wb').write(c.public_bytes(s.Encoding.DER)); open(n+'.pem','wb').write(c.public_bytes(s.Encoding.PEM))
w('root',root); w('inter',inter); w('cinter',cinter)
for n,(k,c) in leaves.items():
    w(n,c)
    open(n+'.key','wb').write(k.private_bytes(s.Encoding.PEM,s.PrivateFormat.PKCS8,s.NoEncryption()))
open('chain_ec.pem','wb').write(leaves['leaf_ec'][1].public_bytes(s.Encoding.PEM)+inter.public_bytes(s.Encoding.PEM))
open('chain_rsa.pem','wb').write(leaves['leaf_rsa'][1].public_bytes(s.Encoding.PEM)+inter.public_bytes(s.Encoding.PEM))
open('chain_ed.pem','wb').write(leaves['leaf_ed'][1].public_bytes(s.Encoding.PEM)+inter.public_bytes(s.Encoding.PEM))
print(int(now.timestamp()))
