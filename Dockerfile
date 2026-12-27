FROM python:3.13-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

COPY pyproject.toml LICENSE MCP.md mcp_server.py ./
COPY govapi_mcp/ govapi_mcp/
RUN python -m pip install --no-cache-dir .

COPY *.py ./
COPY adapters/ adapters/
COPY web/ web/
COPY docs/countries/ docs/countries/
COPY docs/project/HUMAN_TEST_QUEUE.md docs/project/
# The directory validates local evidence links, including test files.
COPY tests/test_*.py tests/
COPY scripts/check_catalog.py scripts/

USER 65534:65534
CMD ["python", "serve.py", "--port", "8765"]
