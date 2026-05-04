"""
生成日期和搜索词节点
"""
import os
import json
from datetime import datetime, timedelta
from typing import List
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context

from graphs.state import GenerateQueriesInput, GenerateQueriesOutput


def generate_queries_node(
    state: GenerateQueriesInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> GenerateQueriesOutput:
    """
    title: 生成搜索词
    desc: 根据当前日期生成AI情报搜索词数组，包含8个预设搜索主题
    integrations: 
    """
    # 生成日期字符串
    today = datetime.now()
    date_str = today.strftime("%Y-%m-%d")
    yesterday = (today - timedelta(days=1)).strftime("%Y-%m-%d")
    
    # 生成8个搜索词
    queries: List[str] = [
        f"Hugging Face daily papers {date_str}",
        f"GitHub trending AI {date_str}",
        f"OpenAI blog {yesterday} OR {date_str}",
        f"Anthropic news {yesterday} OR {date_str}",
        f"Google DeepMind research {yesterday} OR {date_str}",
        f"SemiAnalysis {date_str}",
        f"vLLM PagedAttention update {date_str}",
        f"LLM reasoning tokens improvement {yesterday} OR {date_str}",
    ]
    
    return GenerateQueriesOutput(
        query_date=date_str,
        yesterday=yesterday,
        queries=queries
    )
