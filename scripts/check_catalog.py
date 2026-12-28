"""Read the public directory over MCP without configuring any providers."""
import asyncio
import json
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def read(session, uri):
    result = await session.read_resource(uri)
    return json.loads(result.contents[0].text)


async def main():
    command, *args = sys.argv[1:] or ["govapi-mcp", "--core-port", "8765"]
    async with stdio_client(StdioServerParameters(command=command, args=args)) as streams:
        async with ClientSession(*streams) as session:
            await session.initialize()
            catalog = await read(session, "govapi://catalog/countries")
            countries = catalog["countries"]
            if not any(country["code"] == "NIC" for country in countries):
                raise ValueError("Nicaragua missing from catalog")
            nic = await read(session, "govapi://catalog/countries/NIC")
            service = next(item for item in nic["services"] if "CNRCST" in item["name"])
            if not any(item["kind"] == "source_only" for item in service["operations"]["submission"]):
                raise ValueError("Expected source_only evidence for CNRCST submission")
            local = await read(session, "govapi://local/capabilities")
            if local["countries"] != []:
                raise ValueError("Expected no configured country profiles")
            print(f"Catalog OK: {len(countries)} countries, NIC CNRCST source_only, no local profiles")


if __name__ == "__main__":
    asyncio.run(main())
