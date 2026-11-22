"""Run only the staged synthetic Windows canaries, without a Codex executable."""

from __future__ import annotations

import argparse
import os
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

from tools.agent import a1_codex_offline as offline
from tools.agent._a1_windows_isolation import IsolationError, ephemeral_profile


def run(peer_port: int | None) -> None:
    if os.name != "nt":
        raise IsolationError("native_windows_required")
    if peer_port is not None and (not 49152 <= peer_port <= 65535
                                  or os.environ.get("COMPUTERNAME", "").casefold() != offline.GUEST_HOSTNAME.casefold()):
        raise IsolationError("private_peer_requires_a1_guest_diagnostic")

    system = Path(os.environ["SYSTEMROOT"])
    inputs = Path(__file__).resolve().parent
    with TemporaryDirectory(prefix="pyx-a1-native-") as root_name:
        root = Path(root_name)
        capsule, outside = root / "capsule", root / "outside"
        capsule.mkdir()
        outside.mkdir()
        with ephemeral_profile() as profile:
            fixture, work, state, environment = offline._provision_capsule(system, profile, capsule, None)
            bootstrap = fixture.with_name("a1-bootstrap.exe")
            probe = fixture.with_name("a1-native-probe.exe")
            for executable in (bootstrap, probe):
                source = inputs / executable.name
                shutil.copyfile(source, executable)
                if offline._sha256(source) != offline._sha256(executable):
                    raise IsolationError("staged_canary_sha256_mismatch")
            offline._bootstrap(profile, bootstrap, work, environment)
            offline._winsock_matrix(profile, system, probe, fixture, work, state, environment, outside,
                                    peer_port=peer_port)
    print(f"native_capsule_removed={str(not root.exists()).lower()}", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--vm-listener-port", type=int)
    mode.add_argument("--loopback-selftest", action="store_true")
    args = parser.parse_args()
    run(args.vm_listener_port)


if __name__ == "__main__":
    main()
