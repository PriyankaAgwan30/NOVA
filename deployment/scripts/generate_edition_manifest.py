"""Generate a local deployment edition manifest."""

import argparse
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "deployment" / "config"


def generate_manifest(edition_name):
    configuration = json.loads(
        (CONFIG / "editions.json").read_text()
    )

    edition = configuration["editions"][edition_name]

    if not edition.get("models"):
        raise ValueError(
            f"NOVA {edition_name} has no configured models."
        )

    if not edition.get("model_manifest"):
        raise ValueError(
            "A pinned model manifest is required."
        )

    inventory = json.loads(
        (CONFIG / edition["model_manifest"]).read_text()
    )

    models = edition["models"]

    inventory_names = [
        item["model"] for item in inventory["models"]
    ]

    if sorted(models) != sorted(inventory_names):
        raise ValueError(
            "Edition models do not match pinned inventory."
        )

    for field in (
        "default_model",
        "rag_model",
        "action_model",
    ):
        if edition.get(field) not in models:
            raise ValueError(
                f"Invalid edition configuration: {field}"
            )

    manifest = {
        "schema_version": 1,
        "product": configuration["product"],
        "version": configuration["version"],
        "edition": edition_name,
        "display_name": edition["display_name"],
        "platform": "darwin",
        "architecture": "arm64",
        "minimum_ram_gib": edition["minimum_ram_gib"],
        "models": models,
        "default_model": edition["default_model"],
        "rag_model": edition["rag_model"],
        "action_model": edition["action_model"],
        "context_window": edition["context_window_target"],
        "maximum_parallel_requests": 1,
        "maximum_loaded_models": 1,
        "offline_required": True,
        "automatic_model_download": False,
        "hardware_validated": edition["hardware_validated"],
        "release_ready": edition["release_ready"],
        "model_inventory": inventory,
    }

    canonical = json.dumps(
        manifest,
        sort_keys=True,
        separators=(",", ":"),
    ).encode()

    manifest["configuration_sha256"] = (
        hashlib.sha256(canonical).hexdigest()
    )

    return manifest


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--edition",
        required=True,
        choices=["lite", "standard", "pro", "ultra"],
    )

    parser.add_argument(
        "--output",
        required=True,
        type=Path,
    )

    args = parser.parse_args()

    try:
        manifest = generate_manifest(args.edition)
    except (ValueError, KeyError, OSError) as exc:
        parser.error(str(exc))

    args.output.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    args.output.write_text(
        json.dumps(manifest, indent=2) + "\n"
    )

    print(f"Generated: {args.output}")
    print(f"Edition: {manifest['display_name']}")
    print(f"Models: {', '.join(manifest['models'])}")
    print(f"Release ready: {manifest['release_ready']}")


if __name__ == "__main__":
    main()
