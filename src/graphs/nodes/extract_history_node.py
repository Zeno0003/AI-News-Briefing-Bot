"""
提取历史简报节点
"""
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context

from graphs.state import ExtractHistoryInput, ExtractHistoryOutput


def extract_history_node(
    state: ExtractHistoryInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> ExtractHistoryOutput:
    """
    title: 提取历史简报
    desc: 从飞书查询到的历史记录中提取简报内容
    integrations: 飞书多维表格
    """
    previous_brief = "（无历史简报，这是首次生成）"
    
    if state.history_record and isinstance(state.history_record, dict):
        fields = state.history_record.get("fields", {})
        if fields:
            # 尝试从多个可能的字段名获取简报内容
            brief_content = (
                fields.get("简报内容") or
                fields.get("brief") or
                fields.get("content") or
                fields.get("内容") or
                ""
            )
            if brief_content and isinstance(brief_content, str) and brief_content.strip():
                previous_brief = brief_content.strip()
    
    return ExtractHistoryOutput(previous_brief=previous_brief)
