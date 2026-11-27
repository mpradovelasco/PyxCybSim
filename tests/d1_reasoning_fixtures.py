"""Independent captures and expectations shared by the native and installed D1 tests."""

from copy import deepcopy


def add_reasoning(samples, corpus):
    samples = deepcopy(samples)
    samples[1]["output"][0:0] = deepcopy(corpus["reasoning"][:2])
    samples[2]["output"][0:0] = deepcopy(corpus["reasoning"][2:])
    return samples


def eight_post_samples(samples, messages):
    """Shape the authentic seven-operation order using the independent fixtures."""
    _, readings, checks, run, note, terminal = deepcopy(samples)
    reasoning, model, experiment, generated = readings["output"]
    partial, bind, check = checks["output"]
    final_reasoning = terminal["output"][0]
    ordered = [
        [deepcopy(messages["progress"]), model], [reasoning, experiment], [generated],
        [partial, bind], [check], run["output"], note["output"], [final_reasoning, deepcopy(messages["final"])],
    ]
    return [{"output": items, "end_turn": ordinal == 8} for ordinal, items in enumerate(ordered, 1)]


def pressure_fragments():
    """Straddle Unicode and line boundaries across hundreds of valid SSE deltas."""
    return [part for row in range(320) for part in (
        f"Assay {row:03d}: cafe", "\u0301, sample ", "\U0001f9ea.\n",
    )]


def text_events(message, index, *, fragments=None):
    reference = {"output_index": index, "item_id": message["id"]}
    added = {**message, "content": [], "status": "in_progress"}
    yield {"type": "response.output_item.added", "item": added, **reference}
    for part, block in enumerate(message["content"]):
        text = block["text"]
        middle = len(text) // 2
        yield from (
            {"type": "response.output_text.delta", "content_index": part, "delta": delta, **reference}
            for delta in ((text[:middle], text[middle:]) if fragments is None else fragments)
        )
        yield {"type": "response.output_text.done", "content_index": part, "text": text, **reference}


def assert_reasoning_replay(inputs, corpus, request_ordinal):
    expected_ids = corpus["expected"][request_ordinal - 1]
    source = {item["id"]: item for item in corpus["reasoning"]}
    expected = [{key: source[ident][key] for key in ("type", "id", "summary", "encrypted_content")}
                for ident in expected_ids]
    assert [item for item in inputs if item.get("encrypted_content") is not None] == expected


def partial_reasoning(item, ciphertext):
    return {"type": "response.output_item.added", "output_index": 0, "item": {
        "type": "reasoning", "id": item["id"], "summary": [], "status": "in_progress",
        "encrypted_content": ciphertext,
    }}
