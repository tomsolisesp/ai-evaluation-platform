"""Observable comparisons; missing usage/pricing remain unknown, never zero."""

import json, time, re
from urllib.request import Request, urlopen
from datetime import datetime, timezone


def normalize(text):
    return " ".join(re.findall(r"\w+", text.casefold()))


def score(actual, expected):
    a, b = normalize(actual), normalize(expected)
    return {"exact_match": a == b, "contains_expected": bool(b) and b in a}


def completion(endpoint, model, prompt, key=None):
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = "Bearer " + key
    request = Request(
        endpoint.rstrip("/") + "/v1/chat/completions",
        data=json.dumps(
            {
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0,
                "max_tokens": 250,
            }
        ).encode(),
        headers=headers,
    )
    with urlopen(request, timeout=90) as response:
        data = json.load(response)
    return {
        "answer": data["choices"][0]["message"]["content"],
        "usage": data.get("usage"),
    }


def evaluate(cases, models, endpoint, provider=completion, prices=None, key=None):
    rows = []
    prices = prices or {}
    for model in models:
        for case in cases:
            start = time.perf_counter()
            row = {
                "model": model,
                "case_id": case["id"],
                "prompt": case["prompt"],
                "expected": case["expected"],
                "started_at": datetime.now(timezone.utc).isoformat(),
            }
            try:
                result = provider(endpoint, model, case["prompt"], key)
                usage = result.get("usage") or {}
                inp = usage.get("prompt_tokens")
                out = usage.get("completion_tokens")
                cost = None
                price = prices.get(model)
                if price is not None and isinstance(inp, int) and isinstance(out, int):
                    cost = (
                        inp * price["input_per_million"]
                        + out * price["output_per_million"]
                    ) / 1e6
                row.update(
                    status="ok",
                    answer=result["answer"],
                    input_tokens=inp,
                    output_tokens=out,
                    estimated_cost_usd=cost,
                    pricing=price,
                    **score(result["answer"], case["expected"]),
                )
            except Exception as error:
                row.update(
                    status="error",
                    error_type=type(error).__name__,
                    answer=None,
                    input_tokens=None,
                    output_tokens=None,
                    estimated_cost_usd=None,
                    exact_match=None,
                    contains_expected=None,
                )
            row["latency_ms"] = (time.perf_counter() - start) * 1000
            rows.append(row)
    return rows
