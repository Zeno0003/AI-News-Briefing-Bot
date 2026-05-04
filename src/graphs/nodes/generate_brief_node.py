"""
生成简报节点
"""
import os
import json
from jinja2 import Template
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context

from graphs.state import GenerateBriefInput, GenerateBriefOutput


def _is_local_mode():
    return os.getenv("LOCAL_MODE", "").lower() in ("true", "1", "yes")


def generate_brief_node(
    state: GenerateBriefInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> GenerateBriefOutput:
    """
    title: 生成AI简报
    desc: 基于原始情报和历史简报生成增量简报
    integrations: 大语言模型
    """
    ctx = runtime.context
    
    # 读取LLM配置
    cfg_file = os.path.join(os.getenv("COZE_WORKSPACE_PATH", "."), "config/brief_generation_llm_cfg.json")
    with open(cfg_file, 'r', encoding='utf-8') as fd:
        _cfg = json.load(fd)
    
    llm_config = _cfg.get("config", {})
    sp = _cfg.get("sp", "")
    up = _cfg.get("up", "")
    
    # 渲染用户提示词
    up_tpl = Template(up)
    user_prompt = up_tpl.render({
        "query_date": state.query_date,
        "raw_intel": state.raw_intel,
        "previous_brief": state.previous_brief
    })
    
    messages = [
        SystemMessage(content=sp),
        HumanMessage(content=user_prompt)
    ]
    
    if _is_local_mode():
        from local.llm import LLMClient as LocalLLMClient
        
        client = LocalLLMClient(ctx=ctx)
        model = os.getenv("LLM_MODEL", llm_config.get("model", "doubao-seed-1-8-251228"))
        response = client.invoke(
            messages=messages,
            model=model,
            temperature=llm_config.get("temperature", 0.7),
            max_completion_tokens=llm_config.get("max_completion_tokens", 8192),
            thinking=llm_config.get("thinking", "enabled")
        )
    else:
        from coze_coding_dev_sdk import LLMClient
        
        client = LLMClient(ctx=ctx)
        response = client.invoke(
            messages=messages,
            model=llm_config.get("model", "doubao-seed-1-8-251228"),
            temperature=llm_config.get("temperature", 0.7),
            max_completion_tokens=llm_config.get("max_completion_tokens", 8192),
            thinking=llm_config.get("thinking", "enabled")
        )
    
    # 提取响应内容
    brief_content = ""
    if isinstance(response.content, str):
        brief_content = response.content
    elif isinstance(response.content, list):
        text_parts = []
        for item in response.content:
            if isinstance(item, str):
                text_parts.append(item)
            elif isinstance(item, dict) and item.get("type") == "text":
                text_parts.append(item.get("text", ""))
        brief_content = "".join(text_parts)
    
    return GenerateBriefOutput(brief_content=brief_content)
