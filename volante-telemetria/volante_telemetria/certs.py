"""Certificado autofirmado para habilitar sensores y wake lock en el celular."""

from __future__ import annotations

import ipaddress
import logging
import socket
from datetime import datetime, timedelta, timezone
from pathlib import Path

log = logging.getLogger(__name__)


def _san_values(cert, extension_type):
    try:
        extension = cert.extensions.get_extension_for_class(extension_type)
        return extension.value
    except Exception:
        return None


def cert_covers(cert_path: Path, ips: list[str], hostname: str | None = None) -> bool:
    try:
        from cryptography import x509

        cert = x509.load_pem_x509_certificate(cert_path.read_bytes())
        san = _san_values(cert, x509.SubjectAlternativeName)
        if san is None:
            return False
        dns_names = {str(value).lower() for value in san.get_values_for_type(x509.DNSName)}
        cert_ips = {str(value) for value in san.get_values_for_type(x509.IPAddress)}
        required_dns = {"localhost"}
        if hostname:
            required_dns.add(hostname.lower())
            required_dns.add(f"{hostname.lower()}.local")
        if not required_dns.issubset(dns_names):
            return False
        return all(ip in cert_ips for ip in ips)
    except Exception:
        return False


def generate_cert(cert_path: Path, key_path: Path, ips: list[str], hostname: str | None = None) -> None:
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

    cert_path.parent.mkdir(parents=True, exist_ok=True)
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    subject = issuer = x509.Name(
        [
            x509.NameAttribute(NameOID.COUNTRY_NAME, "AR"),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Volante Telemetria"),
            x509.NameAttribute(NameOID.COMMON_NAME, "Volante Telemetria"),
        ]
    )

    dns_names = {"localhost"}
    if hostname:
        dns_names.add(hostname)
        dns_names.add(f"{hostname}.local")
    san_entries: list[x509.GeneralName] = [
        x509.DNSName(name) for name in sorted(dns_names)
    ]
    for ip in sorted(set(ips)):
        try:
            san_entries.append(x509.IPAddress(ipaddress.ip_address(ip)))
        except ValueError:
            continue
    san_entries.append(x509.IPAddress(ipaddress.ip_address("127.0.0.1")))

    now = datetime.now(timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(days=1))
        .not_valid_after(now + timedelta(days=3650))
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(
            x509.KeyUsage(
                digital_signature=True,
                content_commitment=False,
                key_encipherment=True,
                data_encipherment=False,
                key_agreement=False,
                key_cert_sign=False,
                crl_sign=False,
                encipher_only=False,
                decipher_only=False,
            ),
            critical=True,
        )
        .add_extension(
            x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False
        )
        .add_extension(x509.SubjectAlternativeName(san_entries), critical=False)
        .sign(key, hashes.SHA256())
    )

    key_path.write_bytes(
        key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.TraditionalOpenSSL,
            encryption_algorithm=serialization.NoEncryption(),
        )
    )
    cert_path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    log.info("Certificado HTTPS generado en %s", cert_path)


def ensure_cert(cert_path: Path, key_path: Path, ips: list[str]) -> bool:
    hostname = socket.gethostname()
    if cert_path.exists() and key_path.exists() and cert_covers(cert_path, ips, hostname):
        return True
    try:
        generate_cert(cert_path, key_path, ips, hostname)
        return True
    except Exception as exc:  # pragma: no cover - depende de cryptography
        log.warning("No se pudo generar el certificado HTTPS: %s", exc)
        return False
