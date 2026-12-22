import argparse
import json
import platform
import subprocess
import hashlib
import time
import urllib.request

from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent

API = "http://127.0.0.1:11434"

OPENER = urllib.request.build_opener(
    urllib.request.ProxyHandler({})
)

MODELS = [
    "qwen3:1.7b",
    "phi3:mini",
    "qwen3:4b",
    "phi4-mini:latest",
    "gemma3:4b",
    "qwen3:8b",
    "gemma4:latest",
]


def request(endpoint, payload=None):
    body = (
        json.dumps(payload).encode()
        if payload is not None else None
    )

    req = urllib.request.Request(
        API + endpoint,
        data=body,
        headers={"Content-Type": "application/json"},
    )

    with OPENER.open(req, timeout=300) as response:
        return json.load(response)


def hardware_info():
    result = {
        "platform": platform.platform(),
        "architecture": platform.machine(),
    }

    if platform.system() == "Darwin":
        for key in (
            "hw.memsize",
            "hw.ncpu",
            "machdep.cpu.brand_string",
        ):
            try:
                result[key] = subprocess.check_output(
                    ["sysctl", "-n", key],
                    text=True,
                ).strip()
            except Exception:
                result[key] = None

    return result


def loaded_model_info(model):
    try:
        models = request("/api/ps").get("models", [])

        for item in models:
            if item.get("name") == model:
                return {
                    "loaded_size_bytes": item.get("size"),
                    "vram_size_bytes": item.get("size_vram"),
                    "context_length": item.get("context_length"),
                }
    except Exception:
        pass

    return {}


def seconds(value):
    return (value or 0) / 1_000_000_000


def generate(model, prompt, keep_alive="5m"):
    started = time.perf_counter()

    result = request("/api/generate", {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "think": False,
        "keep_alive": keep_alive,
        "options": {
            "temperature": 0,
            "seed": 42,
            "num_ctx": 8192,
            "num_predict": 1024,
        },
    })

    duration = seconds(result.get("eval_duration"))
    tokens = result.get("eval_count", 0)

    return {
        "response": result.get("response", ""),
        "wall_seconds": round(
            time.perf_counter() - started, 3
        ),
        "load_seconds": seconds(
            result.get("load_duration")
        ),
        "prompt_tokens": result.get("prompt_eval_count"),
        "prompt_seconds": seconds(
            result.get("prompt_eval_duration")
        ),
        "generated_tokens": tokens,
        "generation_seconds": duration,
        "tokens_per_second": (
            round(tokens / duration, 2)
            if duration else None
        ),
        "done": result.get("done"),
        "done_reason": result.get("done_reason"),
    }


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("--models", nargs="+")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--dry-run", action="store_true")

    args = parser.parse_args()

    tests = json.loads(
        (ROOT / "datasets/model_evaluation.json").read_text()
    )

    if args.limit is not None:
        if args.limit < 1:
            parser.error("--limit must be positive")
        tests = tests[:args.limit]

    selected = args.models or MODELS

    inventory = {
        item["name"]: item
        for item in request("/api/tags")["models"]
    }

    missing = [
        model for model in selected
        if model not in inventory
    ]

    print("Selected models:", len(selected))
    print("Tests per model:", len(tests))
    print("Planned evaluations:", len(selected) * len(tests))
    print("Missing models:", missing or "None")

    if args.dry_run:
        print("PASS: Dry run completed. No inference executed.")
        return

    if missing:
        raise SystemExit("Required models are missing.")

    stamp = datetime.now(timezone.utc).strftime(
        "%Y%m%d-%H%M%S-%f"
    )

    output = ROOT / "results" / f"benchmark-{stamp}.jsonl"

    with output.open("x", encoding="utf-8") as report:

        def record(item):
            report.write(
                json.dumps(item, ensure_ascii=False) + "\n"
            )
            report.flush()

        record({
            "type": "metadata",
            "platform": platform.platform(),
            "architecture": platform.machine(),
            "runtime": request("/api/version"),
            "hardware": hardware_info(),
            "dataset_sha256": hashlib.sha256(
                (ROOT / "datasets/model_evaluation.json")
                .read_bytes()
            ).hexdigest(),
            "context": 8192,
            "num_predict": 1024,
            "temperature": 0,
            "seed": 42,
            "think": False,
            "models": selected,
            "test_count": len(tests),
        })

        for model in selected:
            print(f"\n===== {model} =====", flush=True)

            record({
                "type": "model",
                "model": model,
                "inventory": inventory[model],
            })

            try:
                warmup = generate(
                    model,
                    "Reply with the word READY."
                )

                record({
                    "type": "warmup",
                    "model": model,
                    **warmup,
                    "loaded_resources": loaded_model_info(model),
                })

                for test in tests:
                    try:
                        result = generate(
                            model, test["prompt"]
                        )

                        record({
                            "type": "evaluation",
                            "model": model,
                            "test": test,
                            **result,
                            "loaded_resources": loaded_model_info(model),
                        })

                        print(
                            test["id"],
                            result["wall_seconds"],
                            "seconds |",
                            result["tokens_per_second"],
                            "tok/s",
                            flush=True,
                        )

                    except Exception as error:
                        record({
                            "type": "error",
                            "model": model,
                            "test_id": test["id"],
                            "error": str(error),
                        })

                        print("ERROR:", test["id"], error)

            except Exception as error:
                record({
                    "type": "model_error",
                    "model": model,
                    "error": str(error),
                })

            finally:
                try:
                    request("/api/generate", {
                        "model": model,
                        "keep_alive": 0,
                    })
                except Exception as error:
                    print("Unload failed:", error)

    print("\nResults:", output)


if __name__ == "__main__":
    main()
