"""Plain-text notebook presentation for the native Assistant."""

from textwrap import indent
from unicodedata import category

from . import contracts as c
from .assistance import AssistanceOutcome


def _text(value: str, *, multiline: bool = False) -> str:
    # Keep scientific Unicode and literal notation. Escape terminal controls
    # and bidirectional overrides before printing user or provider text.
    return "".join(
        ascii(char)[1:-1]
        if category(char) in {"Cc", "Cf", "Cs", "Zl", "Zp"}
        and not (multiline and char in "\n\t")
        else char
        for char in value
    )


def _question(value: str, *, chars: int, rows: int, more: str) -> list[str]:
    value = value.removesuffix("\n")
    shown = value[:chars].split("\n", rows)
    lines = ["Question:", *(f"  {_text(line)}" for line in shown[:rows])]
    if len(value) > chars or len(shown) > rows:
        lines.append(f"  [Question shortened for display. See {more}.]")
    return lines


def _destination(route: c.RouteIdentity) -> str:
    locality = {
        c.Locality.LOCAL: "Local",
        c.Locality.REMOTE: "Remote",
        c.Locality.UNKNOWN: "Locality unknown",
    }[route.runtime.locality]
    return f"{locality} ({_text(route.runtime.runtime)})"


def has_remote_destination(preview: c.PreparedAssistance) -> bool:
    return any(route.runtime.locality is c.Locality.REMOTE for route in preview.routes)


def _selection(preview: c.PreparedAssistance) -> list[str]:
    lines = [f"Profile: {_text(preview.request.profile.profile_id)}"]
    if preview.routes:
        primary = preview.routes[0]
        lines.extend((f"Model: {_text(primary.model.requested)}",
                      f"Destination: {_destination(primary)}"))
    return lines


def _context_warnings(context: c.ContextManifest) -> list[str]:
    lines = []
    if context.omissions:
        lines.append(f"Context omissions recorded: {len(context.omissions)}. See exact audit for details.")
    shortened = sum(item.truncated for item in context.items)
    if shortened:
        lines.append(f"Included context items shortened: {shortened}.")
    return lines


def preparation_summary(preview: c.PreparedAssistance) -> str:
    context = preview.context
    lines = ["PyxCybSim Assistant — question prepared", *_selection(preview),
             *_question(preview.request.question, chars=200, rows=3, more="%pyxllm preview"),
             f"Selected context items: {len(context.items)}.",
             *_context_warnings(context)]
    if len(preview.routes) > 1:
        lines.append("Review the fallback destinations before sending.")
    if has_remote_destination(preview):
        lines.append("Sending requires separate remote confirmation.")
    if preview.diagnostics:
        lines.append("Review the preparation messages before sending.")
    lines.extend(("No request has been sent.", "Run %pyxllm preview to review and find the Send command."))
    return "\n".join(lines)


def review_summary(preview: c.PreparedAssistance) -> str:
    context = preview.context
    lines = ["PyxCybSim Assistant — review prepared request", *_selection(preview)]
    for index, route in enumerate(preview.routes):
        label = "Primary endpoint" if index == 0 else "Fallback destination"
        detail = "" if index == 0 else f"{_destination(route)}, model {_text(route.model.requested)}, "
        lines.append(f"{label}: {detail}{_text(route.runtime.endpoint)}")
    lines.extend(_question(preview.request.question, chars=1200, rows=16, more="%pyxllm preview --exact"))
    lines.append(f"Assistant instructions: PyxCybSim guidance and the {_text(preview.request.persona.persona_id)} persona.")
    if preview.request.custom_system:
        lines.append("This request includes custom instructions supplied during preparation.")
    lines.append("Selected context:" if context.items else "Selected context: None.")
    for item in context.items:
        inline = item.handle == "explicit_context" and item.locator == "supplied text"
        label = ("Text provided with --context" if inline
                 else f"{_text(item.handle)} ({_text(item.locator)})")
        lines.append(f"  - {label}" + (" [shortened]" if item.truncated else ""))
    lines.extend(_context_warnings(context))
    action = {
        c.Action.SEND: "Send the prepared request to the selected model.",
        c.Action.BUILD_INDEX: "Build an index from the selected context.",
        c.Action.QUERY_EMBEDDING: "Request an embedding for the question.",
    }.get(preview.action, preview.action.value.replace("_", " ").capitalize() + ".")
    lines.extend((f"Planned action: {action}", "Reviewing this request does not send it."))
    # Ask the existing policy about blockers other than the approval the user
    # has yet to give. This is guidance only; Send still authorizes the preview.
    blockers = tuple(code for code in c.authorization_policy(preview, None).diagnostics
                     if code != "explicit_authorization_required")
    if blockers:
        lines.append("Send is unavailable for this preparation. Check the profile or prepare a new question.")
        for code in dict.fromkeys((*preview.diagnostics, *blockers)):
            lines.append(f"  - {_text(code.replace('_', ' '))}")
        lines.append(f"Preview hash: {preview.preview_hash}")
    else:
        remote = has_remote_destination(preview)
        lines.append("Sending requires your explicit action for this preview.")
        if remote:
            lines.append("Use --confirm-remote only if you approve transmission to the listed remote destinations.")
        flag = " --confirm-remote" if remote else ""
        lines.append(f"  %pyxllm send {preview.preview_hash}{flag}")
    lines.append("For the complete payload and audit details, run %pyxllm preview --exact.")
    return "\n".join(lines)


def result_summary(outcome: AssistanceOutcome | None) -> str:
    if outcome is None:
        return ("PyxCybSim Assistant — no result is available. Prepare a question, "
                "then use Preview to find its explicit Send command.")
    result = outcome.result
    title = {
        c.CompletionStatus.COMPLETED: "answer",
        c.CompletionStatus.CANCELLED: "request cancelled",
        c.CompletionStatus.FAILED: "request failed",
        c.CompletionStatus.PARTIAL: "partial answer",
        c.CompletionStatus.INCOMPLETE: "incomplete answer",
    }[result.status]
    lines = [f"PyxCybSim Assistant — {title}"]
    if outcome.cached:
        lines.append("Returned from the response cache.")
    if result.answer:
        lines.append(indent(_text(result.answer, multiline=True), "  "))
    elif result.status is c.CompletionStatus.COMPLETED:
        lines.append("The result contains no answer text.")
    if outcome.diagnostics:
        lines.append("Details: " + ", ".join(_text(code) for code in outcome.diagnostics))
    return "\n".join(lines)


_USER_ERRORS = {
    "empty_magic_cell_body": (
        "This cell is empty. Enter a question below %%pyxllm and run the cell again. "
        "Any previous preparation was discarded."),
    "invalid_magic_arguments": (
        "The arguments are invalid. For example, use %%pyxllm --profile PROFILE above the question, "
        "or %pyxllm prepare --profile PROFILE Your question. Quote option values that contain spaces."),
    "cell_magic_only_prepares": (
        "%%pyxllm only prepares a question. Put options such as --profile PROFILE after %%pyxllm. "
        "Use %pyxllm preview in a separate cell to review and find the Send command."),
    "cell_question_must_be_cell_body": "Put the question below %%pyxllm. The header accepts prepare and options.",
    "request_state_or_selection_invalid": (
        "The selected profile or saved settings could not be used. Run %pyxllm selections "
        "and prepare again with a configured profile."),
    "selected_persona_missing": (
        "The selected persona is unavailable. Run %pyxllm selections and prepare again with an available persona."),
    "send_requires_hash_and_optional_remote_confirmation": (
        "Send needs the current preview hash. Run %pyxllm preview and copy its Send command."),
    "use_prepare_preview_send_result_selections_cancel_or_reset": (
        "This command or its options are invalid. Use %pyxllm prepare Your question or %pyxllm preview. "
        "Use %pyxllm? for help."),
    "native_cancelled_or_replaced": (
        "The request was cancelled or replaced. Review the current preparation or prepare a new question."),
}


def user_error(code: str, command: str, *, remote_unconfirmed: bool) -> str | None:
    if code == "native_stale_preparation":
        if command == "send":
            return ("This Send command refers to a request that changed or was discarded. "
                    "Review the current request with %pyxllm preview or prepare a new question.")
        if command == "prepare":
            return ("This preparation is no longer current. Run %pyxllm preview to check "
                    "the current request or prepare a new question.")
        return ("No prepared request is available. Send, cancellation or a rejected replacement can clear it. "
                "Prepare a new question with %%pyxllm.")
    if code == "authorization_rejected" and command == "send":
        if remote_unconfirmed:
            return ("This request includes a remote destination and requires explicit confirmation. "
                    "Run %pyxllm preview to review it. Use --confirm-remote only if you approve transmission.")
        return ("The current request could not be authorized. Review it with %pyxllm preview "
                "and check its profile and preparation messages.")
    return _USER_ERRORS.get(code)
