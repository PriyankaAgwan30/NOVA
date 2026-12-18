import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

TARGET = (
    ROOT / "deployment/build/macos-arm64"
    / "resources/runtime/speech"
)

BIN = TARGET / "bin"
LIB = TARGET / "lib"

BIN.mkdir(parents=True, exist_ok=True)
LIB.mkdir(parents=True, exist_ok=True)

processed = {}
origins = {}


def run(*args):
    return subprocess.check_output(
        [str(arg) for arg in args],
        text=True,
        stderr=subprocess.STDOUT
    )


def dependencies(file):
    lines = run(
        "/usr/bin/otool", "-L", file
    ).splitlines()[1:]

    return [
        line.strip().split(
            " (compatibility version", 1
        )[0]
        for line in lines
        if line.strip()
    ]


def library_id(file):
    lines = run(
        "/usr/bin/otool", "-D", file
    ).splitlines()

    return lines[1].strip() if len(lines) > 1 else None


def rpaths(file):
    lines = run(
        "/usr/bin/otool", "-l", file
    ).splitlines()

    result = []

    for index, line in enumerate(lines):
        if line.strip() == "cmd LC_RPATH":
            value = lines[index + 2].strip()

            if value.startswith("path "):
                result.append(
                    value[5:].split(" (offset", 1)[0]
                )

    return result


def resolve_dependency(reference, source):
    if reference.startswith("/"):
        return Path(reference).resolve(strict=True)

    if reference.startswith("@loader_path/"):
        return (
            source.parent
            / reference.removeprefix("@loader_path/")
        ).resolve(strict=True)

    if reference.startswith("@rpath/"):
        name = reference.removeprefix("@rpath/")

        candidates = []

        for entry in rpaths(source):
            expanded = entry.replace(
                "@loader_path", str(source.parent)
            )

            if expanded.startswith("/"):
                candidates.append(Path(expanded) / name)

        candidates.extend([
            source.parent / name,
            source.parent.parent / "lib" / name,
        ])

        for candidate in candidates:
            if candidate.is_file():
                return candidate.resolve(strict=True)

    raise RuntimeError(
        f"Unresolved dependency: {reference} in {source}"
    )


def bundle(source, destination):
    source = source.resolve(strict=True)

    if destination in origins:
        if origins[destination] != source:
            raise RuntimeError(
                f"Library filename collision: {destination}"
            )
        return

    origins[destination] = source

    if destination.exists():
        destination.chmod(0o755)

    shutil.copy2(source, destination)
    destination.chmod(0o755)

    architectures = run(
        "/usr/bin/lipo", "-archs", destination
    ).split()

    if "arm64" not in architectures:
        raise RuntimeError(
            f"Missing arm64 architecture: {source}"
        )

    original_id = library_id(source)

    if original_id:
        run(
            "/usr/bin/install_name_tool",
            "-id",
            f"@rpath/{destination.name}",
            destination
        )

    for reference in dependencies(source):

        if reference == original_id:
            continue

        if reference.startswith((
            "/usr/lib/",
            "/System/Library/"
        )):
            continue

        dependency = resolve_dependency(
            reference, source
        )

        if not str(dependency).startswith(
            "/opt/homebrew/"
        ):
            raise RuntimeError(
                f"Unexpected library origin: {dependency}"
            )

        bundled_library = LIB / Path(reference).name

        bundle(dependency, bundled_library)

        relative = os.path.relpath(
            bundled_library, destination.parent
        )

        replacement = f"@loader_path/{relative}"

        run(
            "/usr/bin/install_name_tool",
            "-change",
            reference,
            replacement,
            destination
        )

    for entry in rpaths(source):
        if entry.startswith("/opt/homebrew/"):
            run(
                "/usr/bin/install_name_tool",
                "-delete_rpath",
                entry,
                destination
            )

    run(
        "/usr/bin/codesign",
        "--force",
        "--sign", "-",
        destination
    )

    processed[destination] = source

    print("Bundled:", destination.relative_to(TARGET))


for executable in ["whisper-cli", "ffmpeg"]:
    location = shutil.which(executable)

    if not location:
        raise RuntimeError(
            f"Missing executable: {executable}"
        )

    bundle(Path(location), BIN / executable)


print("\n===== FINAL NATIVE VALIDATION =====")

entries = []

for file in sorted(processed):

    run(
        "/usr/bin/codesign",
        "--verify", "--strict", file
    )

    own_id = library_id(file)

    for reference in dependencies(file):

        if reference == own_id:
            continue

        if reference.startswith((
            "/usr/lib/",
            "/System/Library/"
        )):
            continue

        if reference.startswith("@loader_path/"):
            resolved = (
                file.parent
                / reference.removeprefix("@loader_path/")
            ).resolve()

            if (
                resolved.is_relative_to(TARGET.resolve())
                and resolved.is_file()
            ):
                continue

        raise RuntimeError(
            f"Nonportable dependency: {file}: {reference}"
        )

    with file.open("rb") as stream:
        digest = hashlib.file_digest(
            stream, "sha256"
        ).hexdigest()

    entries.append({
        "path": str(file.relative_to(TARGET)),
        "size": file.stat().st_size,
        "sha256": digest
    })

manifest = (
    ROOT / "deployment/config"
    / "native-speech-macos-arm64.json"
)

manifest.write_text(
    json.dumps(entries, indent=2) + "\n"
)

print("Verified native files:", len(entries))
print("Total bytes:", sum(
    item["size"] for item in entries
))
print("Manifest:", manifest)
print("PASS: Native speech dependency relocation.")
