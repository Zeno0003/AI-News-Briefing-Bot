"""
拼接内容节点
"""
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context

from graphs.state import ConcatContentInput, ConcatContentOutput


def concat_content_node(
    state: ConcatContentInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> ConcatContentOutput:
    """
    title: 拼接情报内容
    desc: 将浏览到的内容与搜索摘要拼接为原始情报
    integrations: 
    """
    content_parts = []
    
    # 添加搜索摘要
    if state.search_summary:
        content_parts.append("=== 搜索摘要 ===")
        content_parts.append(state.search_summary)
        content_parts.append("")
    
    # 添加浏览结果
    for i, result in enumerate(state.browse_results, 1):
        title = result.get("title", f"来源{i}")
        content = result.get("content", "")
        url = result.get("url", "")
        
        section = f"=== 来源{i}: {title} ==="
        if url:
            section += f"\n链接: {url}"
        section += f"\n内容:\n{content}"
        content_parts.append(section)
        content_parts.append("")
    
    raw_intel = "\n".join(content_parts)
    
    return ConcatContentOutput(raw_intel=raw_intel)
