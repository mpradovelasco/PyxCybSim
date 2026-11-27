"""Disposable trust and a loopback-only dial for synthetic D1 Responses tests."""

from http.client import HTTPSConnection
from ipaddress import ip_address
from pathlib import Path
import socket
import ssl
import subprocess


PEER_NAME = "api.openai.com"


def create_tls_fixture(directory, openssl):
    """Create a test-only CA and leaf. Trust is configured per client, never installed."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    config = directory / "req.cnf"
    config.write_text("[req]\ndistinguished_name=dn\n[dn]\n", encoding="ascii")
    extensions = directory / "server.ext"
    extensions.write_text(
        "basicConstraints=critical,CA:FALSE\n"
        "extendedKeyUsage=serverAuth\n"
        f"subjectAltName=DNS:{PEER_NAME}\n",
        encoding="ascii",
    )

    def run(*arguments):
        result = subprocess.run([str(openssl), *arguments], cwd=directory, capture_output=True, timeout=20)
        if result.returncode:
            raise RuntimeError(result.stderr.decode("utf-8", errors="replace"))

    run("req", "-config", config.name, "-x509", "-newkey", "rsa:2048", "-nodes",
        "-subj", "/CN=PyxCybSim synthetic test CA",
        "-addext", "basicConstraints=critical,CA:TRUE", "-addext", "keyUsage=critical,keyCertSign",
        "-keyout", "ca-key.pem", "-out", "ca.pem", "-days", "3")
    run("req", "-config", config.name, "-newkey", "rsa:2048", "-nodes", "-subj", f"/CN={PEER_NAME}",
        "-keyout", "server-key.pem", "-out", "server.csr")
    run("x509", "-req", "-in", "server.csr", "-CA", "ca.pem", "-CAkey", "ca-key.pem", "-CAcreateserial",
        "-out", "server.pem", "-days", "3", "-extfile", extensions.name)
    (directory / "ca-key.pem").unlink()


def server_context(directory):
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(Path(directory) / "server.pem", Path(directory) / "server-key.pem")
    return context


def local_https(host, port, directory, *, peer=PEER_NAME, trust=True, verify=True):
    if not ip_address(host).is_loopback:
        raise ValueError("synthetic_responses_requires_loopback")
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    if trust:
        context.load_verify_locations(cafile=Path(directory) / "ca.pem")
    if not verify:
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
    connection = HTTPSConnection(peer, port, context=context, timeout=5)

    def loopback_only(_destination, timeout, source_address):
        return socket.create_connection((host, port), timeout, source_address)

    connection._create_connection = loopback_only
    return connection
