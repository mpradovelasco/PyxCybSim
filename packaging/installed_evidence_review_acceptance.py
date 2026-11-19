"""Verify renewed evidence using an actual optional SDK and calendar, offline."""
from datetime import date
import importlib.metadata
import json
from pathlib import Path
import sys

import core
import httpx
import openai
from core.llm import contracts as c, messages
from core.llm.providers import base


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    product = Path(sys.executable).resolve().parents[1]
    assert sys.flags.isolated and sys.dont_write_bytecode and __debug__
    assert all(Path(module.__file__).resolve().is_relative_to(product / 'app')
               for module in (core, httpx, openai))
    assert not args.report.resolve().is_relative_to(product) and not args.report.exists()

    attempts, blocked_local_metadata = [], []
    def deny_network(event, _args):
        if event.startswith('socket.'):
            # SDK platform headers may ask for the local computer name. Keep
            # denying that read, but do not report it as a network connection.
            (blocked_local_metadata if event == 'socket.gethostname' else attempts).append(event)
            raise AssertionError('Installed evidence review forbids network I/O')
    sys.addaudithook(deny_network)
    assert base.EVIDENCE_REVIEW_UNTIL == messages.REVIEW_UNTIL == '2026-12-19'
    assert importlib.metadata.version('openai') == '2.44.0' and httpx.__version__ == '0.28.1'

    runtime = c.RuntimeIdentity('openai', None, 'https://api.openai.com/v1', c.Locality.REMOTE,
                                'offline installed qualification', remote_tls_verified=True)
    provider = c.ProviderIdentity('openai', 'l1-1', 'responses')
    def route(model):
        return c.RouteIdentity(c.Operation.GENERATION, provider, runtime,
                               c.ModelIdentity(model), base.capabilities('openai'))
    effort, = base.effective_capabilities(route('gpt-6-luna'))
    assert effort.route_effort is c.Support.SUPPORTED and effort.evidence is not None
    assert effort.evidence.effort_values == base.LUNA_EFFORTS
    assert effort.qualification is c.Support.UNKNOWN
    native_route = route(messages.MODEL)
    transport, = messages.resolve_transports((c.EffectiveCapabilities(native_route,
        runtime.endpoint + '/responses', 'responses'),),
        sdk_versions=dict(base.installed_transport_versions()), review_date=date.today().isoformat())
    assert transport.support is c.Support.SUPPORTED and transport.output_limit == 32768
    future, = messages.resolve_transports((c.EffectiveCapabilities(native_route,
        runtime.endpoint + '/responses', 'responses'),),
        sdk_versions=dict(base.installed_transport_versions()), review_date='2031-01-01')
    assert future == transport
    assert not attempts
    receipt = {'status': 'PASS', 'class': 'installed-offline-evidence-actual-calendar',
        'interpreter': str(Path(sys.executable).resolve()), 'core': core.__file__,
        'openai': openai.__file__, 'sdk_version': openai.__version__, 'httpx_version': httpx.__version__,
        'actual_date': date.today().isoformat(), 'recommended_review_by': base.EVIDENCE_REVIEW_UNTIL,
        'calendar_policy': 'informational_only', 'future_transport_identity_unchanged': True,
        'effort_evidence_identity': effort.identity, 'native_evidence_id': transport.evidence_id,
        'network_attempts': attempts, 'blocked_local_metadata_events': blocked_local_metadata,
        'real_provider_execution': False}
    with args.report.open('x', encoding='utf-8') as stream:
        json.dump(receipt, stream, indent=2)
        stream.write('\n')


if __name__ == '__main__':
    main()
