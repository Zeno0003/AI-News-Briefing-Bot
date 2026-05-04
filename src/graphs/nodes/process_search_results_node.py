"""
处理搜索结果节点
"""
from typing import List, Set
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context

from graphs.state import ProcessSearchInput, ProcessSearchOutput


def process_search_results_node(
    state: ProcessSearchInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> ProcessSearchOutput:
    """
    title: 处理搜索结果
    desc: 提取去重后的URL列表(最多15个)并生成搜索摘要
    integrations: 
    """
    seen_urls: Set[str] = set()
    top_urls: List[str] = []
    summary_parts: List[str] = []
    
    for result in state.search_results:
        # 提取URL
        url = result.get("url", "")
        if url and url not in seen_urls and len(top_urls) < 15:
            seen_urls.add(url)
            top_urls.append(url)
        
        # 收集摘要信息
        title = result.get("title", "")
        snippet = result.get("snippet", "")
        site_name = result.get("site_name", "")
        
        if title or snippet:
            part = f"【{site_name}】{title}" if title else ""
            if snippet:
                part += f" - {snippet[:200]}"
            if part.strip():
                summary_parts.append(part.strip())
    
    # 生成搜索摘要
    search_summary = "\n".join(summary_parts[:30])  # 限制摘要长度
    
    return ProcessSearchOutput(
        top_urls=top_urls,
        search_summary=search_summary
    )
