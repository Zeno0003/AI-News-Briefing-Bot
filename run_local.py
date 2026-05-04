"""
Local entry point - runs the AI Intel Brief Bot without any Coze SDK.
Usage: python run_local.py
"""
import sys
import os
import asyncio
import json
from pathlib import Path

# Add src to path
PROJECT_DIR = Path(__file__).resolve().parent
SRC_DIR = PROJECT_DIR / "src"
sys.path.insert(0, str(SRC_DIR))

# Load .env
env_path = PROJECT_DIR / ".env"
if env_path.exists():
    with open(env_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, _, value = line.partition("=")
                key = key.strip()
                value = value.strip().strip('"').strip("'")
                if key and key not in os.environ:
                    os.environ[key] = value

# Force local mode
os.environ["LOCAL_MODE"] = "true"

# Set COZE_WORKSPACE_PATH fallback
if not os.environ.get("COZE_WORKSPACE_PATH"):
    os.environ["COZE_WORKSPACE_PATH"] = str(PROJECT_DIR)

# Minimal stubs to satisfy coze module imports (only used for type hints)
class _FakeContext:
    pass

class _FakeRuntime:
    pass

class _FakeRunnableConfig:
    pass

_fake_coze_runtime_ctx_context = type(sys)("coze_coding_utils.runtime_ctx.context")
_fake_coze_runtime_ctx_context.Context = _FakeContext
sys.modules["coze_coding_utils"] = type(sys)("coze_coding_utils")
sys.modules["coze_coding_utils.runtime_ctx"] = type(sys)("coze_coding_utils.runtime_ctx")
sys.modules["coze_coding_utils.runtime_ctx.context"] = _fake_coze_runtime_ctx_context

# Now safe to import graph
from graphs.graph import main_graph
from graphs.state import GraphInput


async def run(payload: dict):
    config = {"configurable": {"thread_id": "local-run"}}
    result = await main_graph.ainvoke(payload, config=config)
    return result


if __name__ == "__main__":
    print("=" * 56)
    print("  AI Intel Brief Bot - Local Run")
    print("=" * 56)

    payload = {"idea": "trigger"}
    
    print("[CONFIG] table_id=%s  app_token=%s" % (
        os.environ.get("FEISHU_TABLE_ID", "N/A"),
        os.environ.get("FEISHU_APP_TOKEN") or os.environ.get("FEISHU_TABLE_ID", "N/A"),
    ))
    print("[RUN] Starting workflow...")
    result = asyncio.run(run(payload))

    print("\n" + "=" * 56)
    brief = result.get("brief_content", "")
    if brief:
        print(brief[:500])
        if len(brief) > 500:
            print(f"\n... ({len(brief)} chars total, truncated)")
    print("=" * 56)

    print("\n--- Feishu Results ---")
    for key in ("feishu_send_result", "feishu_add_result"):
        val = result.get(key)
        if val:
            print(f"  [{key}] {val}")
        else:
            print(f"  [{key}] (no result - check .env config)")

    print("\n[DONE]")
