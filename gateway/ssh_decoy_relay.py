"""Relay the Gateway's TCP stream and PROXY header to the isolated SSH decoy."""

import asyncio
from contextlib import suppress


async def forward(reader, writer):
    while data := await reader.read(65536):
        writer.write(data)
        await writer.drain()
    writer.write_eof()


async def handle_connection(client_reader, client_writer):
    writers = [client_writer]
    try:
        backend_reader, backend_writer = await asyncio.wait_for(
            asyncio.open_connection("ssh-decoy", 2225), timeout=5
        )
        writers.append(backend_writer)
        async with asyncio.TaskGroup() as tasks:
            tasks.create_task(forward(client_reader, backend_writer))
            tasks.create_task(forward(backend_reader, client_writer))
    except (OSError, ExceptionGroup) as error:
        print(f"SSH Decoy relay: {error}", flush=True)
    finally:
        for writer in writers:
            writer.close()
        for writer in writers:
            with suppress(OSError):
                await writer.wait_closed()


async def main():
    server = await asyncio.start_server(handle_connection, "0.0.0.0", 2225)
    async with server:
        await server.serve_forever()


if __name__ == "__main__":
    asyncio.run(main())
