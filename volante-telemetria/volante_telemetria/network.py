"""Utilidades de red para mostrar la IP correcta al usuario."""

from __future__ import annotations

import ipaddress
import socket


def _is_usable_ip(value: str) -> bool:
    try:
        ip = ipaddress.ip_address(value)
    except ValueError:
        return False
    if ip.version != 4:
        return False
    return not (ip.is_loopback or ip.is_link_local or ip.is_unspecified or ip.is_multicast)


def _primary_ipv4() -> str | None:
    """La IP de la interfaz que Windows usaría para salir a Internet.

    No se envía ningún paquete: el connect() de UDP solo elige la ruta.
    Es la forma más confiable de ignorar adaptadores virtuales.
    """
    for target in ("8.8.8.8", "1.1.1.1", "192.168.1.1"):
        sock = None
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.settimeout(0.25)
            sock.connect((target, 80))
            address = sock.getsockname()[0]
            if _is_usable_ip(address):
                return address
        except OSError:
            pass
        finally:
            if sock is not None:
                sock.close()
    return None


def local_ipv4_addresses() -> list[str]:
    primary = _primary_ipv4()
    addresses: set[str] = set()

    try:
        hostname = socket.gethostname()
        for info in socket.getaddrinfo(hostname, None, socket.AF_INET, socket.SOCK_STREAM):
            addresses.add(info[4][0])
    except OSError:
        pass

    usable = [ip for ip in addresses if _is_usable_ip(ip)]

    def rank(ip: str) -> tuple[int, str]:
        if ip.startswith("192.168."):
            return (0, ip)
        if ip.startswith("10."):
            return (1, ip)
        if ip.startswith("172."):
            return (2, ip)
        return (3, ip)

    ordered = sorted(usable, key=rank)
    if primary:
        ordered = [primary] + [ip for ip in ordered if ip != primary]
    return ordered


def best_ip() -> str:
    addresses = local_ipv4_addresses()
    return addresses[0] if addresses else "127.0.0.1"


def network_info(http_port: int, https_port: int, https_enabled: bool) -> dict:
    addresses = local_ipv4_addresses()
    if not addresses:
        addresses = ["127.0.0.1"]
    http_urls = [f"http://{ip}:{http_port}" for ip in addresses]
    https_urls = (
        [f"https://{ip}:{https_port}" for ip in addresses] if https_enabled else []
    )
    return {
        "hostname": socket.gethostname(),
        "ips": addresses,
        "http_urls": http_urls,
        "https_urls": https_urls,
        "http_url": http_urls[0],
        "https_url": https_urls[0] if https_urls else None,
        "https_enabled": https_enabled,
    }
