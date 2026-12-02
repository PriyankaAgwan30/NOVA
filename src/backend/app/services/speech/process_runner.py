import asyncio


async def run_local_process(
    *args: str,
    input_data: bytes | None = None,
    timeout: int = 120,
) -> bytes:

    process = await asyncio.create_subprocess_exec(
        *args,
        stdin=(
            asyncio.subprocess.PIPE
            if input_data is not None
            else asyncio.subprocess.DEVNULL
        ),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )

    try:
        stdout, stderr = await asyncio.wait_for(
            process.communicate(input_data),
            timeout=timeout,
        )

    except (asyncio.TimeoutError, asyncio.CancelledError):
        if process.returncode is None:
            try:
                process.kill()
            except ProcessLookupError:
                pass

        await process.wait()
        raise

    if process.returncode != 0:
        raise RuntimeError(
            "Local speech engine failed."
        )

    return stdout
