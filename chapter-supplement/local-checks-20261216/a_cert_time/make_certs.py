"""Create the test certificates for the validity-time check (item a).

Usage: python make_certs.py OUTPUT_DIRECTORY

The script writes two certificate authorities (CA), the trusted "OMS test CA"
and an untrusted "OMS other CA", and five leaf certificates: expired, current,
future, before_ca and other_ca. Every key is a fresh P-256 key that exists
only for this test.
"""
import datetime
import pathlib
import sys

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

UTC = datetime.timezone.utc


def name(cn):
    return x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, cn)])


def write_key(path, key):
    path.write_bytes(
        key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
    )


def write_cert(path, cert):
    path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))


def make_ca(cn, start, end):
    key = ec.generate_private_key(ec.SECP256R1())
    cert = (
        x509.CertificateBuilder()
        .subject_name(name(cn))
        .issuer_name(name(cn))
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(start)
        .not_valid_after(end)
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
        .add_extension(
            x509.KeyUsage(
                digital_signature=False, content_commitment=False,
                key_encipherment=False, data_encipherment=False,
                key_agreement=False, key_cert_sign=True, crl_sign=True,
                encipher_only=False, decipher_only=False,
            ),
            critical=True,
        )
        .sign(key, hashes.SHA256())
    )
    return key, cert


def make_leaf(cn, ca_key, ca_cert, start, end):
    key = ec.generate_private_key(ec.SECP256R1())
    cert = (
        x509.CertificateBuilder()
        .subject_name(name(cn))
        .issuer_name(ca_cert.subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(start)
        .not_valid_after(end)
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(
            x509.KeyUsage(
                digital_signature=True, content_commitment=False,
                key_encipherment=False, data_encipherment=False,
                key_agreement=False, key_cert_sign=False, crl_sign=False,
                encipher_only=False, decipher_only=False,
            ),
            critical=True,
        )
        .add_extension(
            x509.ExtendedKeyUsage([ExtendedKeyUsageOID.CODE_SIGNING]), critical=False
        )
        .sign(ca_key, hashes.SHA256())
    )
    return key, cert


def main():
    out = pathlib.Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    now = datetime.datetime.now(UTC).replace(microsecond=0)
    day = datetime.timedelta(days=1)

    ca_key, ca_cert = make_ca(
        "OMS test CA",
        datetime.datetime(2020, 1, 1, tzinfo=UTC),
        datetime.datetime(2040, 1, 1, tzinfo=UTC),
    )
    other_key, other_cert = make_ca(
        "OMS other CA",
        datetime.datetime(2020, 1, 1, tzinfo=UTC),
        datetime.datetime(2040, 1, 1, tzinfo=UTC),
    )
    write_cert(out / "ca.pem", ca_cert)
    write_cert(out / "other_ca.pem", other_cert)

    leaves = {
        # expired almost six years before the test date
        "expired": (ca_key, ca_cert,
                    datetime.datetime(2021, 1, 1, tzinfo=UTC),
                    datetime.datetime(2021, 1, 11, tzinfo=UTC)),
        # valid on the test date
        "current": (ca_key, ca_cert, now - day, now + 10 * day),
        # starts in the future, not yet valid on the test date
        "future": (ca_key, ca_cert,
                   datetime.datetime(2035, 1, 1, tzinfo=UTC),
                   datetime.datetime(2035, 1, 11, tzinfo=UTC)),
        # starts before the CA starts, so the CA is not valid at the leaf start
        "before_ca": (ca_key, ca_cert,
                      datetime.datetime(2019, 6, 1, tzinfo=UTC),
                      datetime.datetime(2019, 6, 11, tzinfo=UTC)),
        # valid on the test date but issued by a CA the verifier does not trust
        "other_ca": (other_key, other_cert, now - day, now + 10 * day),
    }
    for label, (ikey, icert, start, end) in leaves.items():
        key, cert = make_leaf("OMS test signer " + label, ikey, icert, start, end)
        write_key(out / f"leaf_{label}.key", key)
        write_cert(out / f"leaf_{label}.pem", cert)
        print(f"leaf_{label}: notBefore={start.isoformat()} notAfter={end.isoformat()}")
    print("test time (UTC):", now.isoformat())


if __name__ == "__main__":
    main()
