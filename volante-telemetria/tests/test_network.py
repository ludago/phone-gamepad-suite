import socket

from volante_telemetria.network import (
    _is_usable_ip,
    best_ip,
    local_ipv4_addresses,
    network_info,
)


def test_is_usable_ip():
    assert _is_usable_ip("192.168.1.50") is True
    assert _is_usable_ip("10.0.0.2") is True
    assert _is_usable_ip("127.0.0.1") is False
    assert _is_usable_ip("169.254.1.1") is False
    assert _is_usable_ip("0.0.0.0") is False
    assert _is_usable_ip("224.0.0.1") is False
    assert _is_usable_ip("::1") is False
    assert _is_usable_ip("no es ip") is False


def test_local_addresses_are_valid():
    addresses = local_ipv4_addresses()
    assert isinstance(addresses, list)
    assert len(addresses) == len(set(addresses))
    assert all(_is_usable_ip(ip) for ip in addresses)


def test_best_ip():
    ip = best_ip()
    assert _is_usable_ip(ip) or ip == "127.0.0.1"


def test_network_info_urls():
    info = network_info(8766, 8767, True)
    assert info["hostname"] == socket.gethostname()
    assert info["http_url"].startswith("http://")
    assert info["http_url"].endswith(":8766")
    assert info["https_url"].startswith("https://")
    assert info["https_url"].endswith(":8767")
    assert info["http_url"] in info["http_urls"]
    assert info["https_url"] in info["https_urls"]


def test_network_info_without_https():
    info = network_info(8766, 8767, False)
    assert info["https_url"] is None
    assert info["https_urls"] == []
    assert info["https_enabled"] is False
