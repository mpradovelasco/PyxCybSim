# L6-UX3-2E reasoning effort

## E1 saved-profile characterization

The existing USER profile `smoke-openai` declares adapter `openai` at
`l1-1`, runtime `openai-api` without a service version, official Responses
at `https://api.openai.com/v1/responses`, and `gpt-6-luna` without an asserted
revision. It has no configured generation fallback. The S2 checkout accepted
Default and rejected explicit `none` and `low` before provider construction.
The capability diagnostic was `runtime_identity_must_be_openai`.

The compatibility rule recognizes that exact declaration as the reviewed
official transport. The original runtime string and profile identity remain
in the request and authorization. Profiles are read via the existing USER
selection interface, with PROJECT privacy still applied. Unverified models,
revisions, API flavors, adapter/runtime versions and proxy endpoints gain no
new qualification.

## Evidence and control semantics

| Level | Scope |
| --- | --- |
| Documented | Luna Responses offers `none`, `low`, `medium`, `high`, `xhigh` and `max`. The documented omission default is `medium`. |
| Offline serialization verified | OpenAI Python 2.44.0 and httpx 0.28.1 on the reviewed Responses transport. Default omits the field. Explicit `none` sends `{"reasoning":{"effort":"none"}}`. |
| Real provider accepted | The previously authorized UX3-2 requests established acceptance of `none` and `low` on the recorded route/account. Current account readiness and real acceptance of the other values remain unverified. |
| Behavior verified | No behavioral evidence for the effect of the tested efforts. The historical zero reasoning-token count for `low` leaves its behavioral effect undetermined. |

Temperature and top-p are incompatible with active Luna effort, including
omission at the documented default. Explicit `none` preserves configured
sampling fields. Profile validation allows these defaults to be saved before
choosing a per-request effort. Preparation still rejects incompatible
combinations for every configured route. Legacy direct-client config defaults
remain separate from the Assistant's Default selection.

Workbench derives choices from route evidence and sampling compatibility. It
keeps a selected effort while compatible and clears it when the route no
longer offers it. The profile and favorite remain unchanged by selection.
The control and its help button share the same tooltip, and the help dialog
wraps and scrolls within narrow windows. Changing the effort or its effective
route invalidates prior Preview and consent.

[GPT-6 Luna model](https://developers.openai.com/api/docs/models/gpt-6-luna) ·
[GPT-6 sampling and effort](https://developers.openai.com/api/docs/guides/latest-model) ·
[Historical acceptance](l6_ux3_2_provider_qualification.md).
