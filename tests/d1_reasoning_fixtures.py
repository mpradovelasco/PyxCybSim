"""Independent captures and expectations shared by the native and installed D1 tests."""

from copy import deepcopy


def add_reasoning(samples, corpus):
    samples = deepcopy(samples)
    samples[1]["output"][0:0] = deepcopy(corpus["reasoning"][:2])
    samples[2]["output"][0:0] = deepcopy(corpus["reasoning"][2:])
    return samples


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
