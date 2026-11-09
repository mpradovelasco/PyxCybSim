# L6-UX3-2S native structured outputs

## S1 design

The workflow report is the structured generation consumer. RAG selection and
embedding, continuity compaction, ordinary Question, and Workbench Test
connection keep their existing contracts. WorkflowService supplies the report
instructions and selects the format before AssistanceService composes the
messages. Its v1 schemas use the existing report field names and finding types.
Create and Refine require a candidate string. Explain and both reviews require
null. All fields are required and extra fields are rejected. The workflow parser
retains nonblank source, finding lengths, response size, duplicate-key and
nonfinite-number checks, citation checks against supplied context, and the
existing static source and notebook rules. A schema or static pass carries no
scientific validation.

Workflow preparation defaults to provider JSON Schema. JSON object is a
separate provider mode and prompt-only JSON requires explicit selection. The
latter still uses the same report parser and offers lower assurance. An
unqualified route or configured fallback fails preparation for a native mode.
Ordinary text omits provider formatting. There is no automatic format downgrade.

The immutable Preview and serialized L1 input bind the mode and complete schema
with a versioned name. Each MessageRule includes the format before message
projection and resource accounting. The wire hash covers the format and exact
content, and schema bytes count against the input budget. Re-preparation and
L1 preflight recompute the binding before cache or dispatch. The existing
authorization, selected context, source freshness, cancellation and deadline
checks remain in the execution path.

The product projects Responses `text.format` with a flat strict schema and
Ollama Chat Completions `response_format` with a nested schema. Only the exact
previously qualified OpenAI Responses and local Ollama Chat Completions route
families are eligible. SDK and adapter versions, API flavor, endpoint, runtime
identity, and requested model/revision are checked offline. Local declarations
identify the qualified compatibility route. They provide no live attestation
of the model behind a mutable tag. Groq and Gemini adapters currently expose
no reviewed native format path. The native role qualification stays separate
from the format qualification.

OpenAI checks final HTTP framing and bytes with its existing SDK request guard.
LocalHTTP checks the one selected Chat Completions request before send. Tests
will exercise both against offline transports and preserve refusal, invalid
response and incomplete-generation outcomes. Any real local run has separate
synthetic-input, daemon-version and installed-digest evidence.

References: [accepted UX3-2 evidence](l6_ux3_2_provider_qualification.md),
[OpenAI Responses Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs?api-mode=responses),
[Ollama compatibility](https://docs.ollama.com/api/openai-compatibility),
[Ollama 0.40.7 compatibility source](https://github.com/ollama/ollama/blob/v0.40.7/openai/openai.go).
