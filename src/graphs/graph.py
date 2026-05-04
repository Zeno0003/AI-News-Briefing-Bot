"""
AI情报增量简报机器人 - 主图编排
"""
import os
import logging
from typing import List, Optional
from langgraph.graph import StateGraph, END
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from pydantic import BaseModel, Field

from graphs.state import (
    GlobalState,
    GraphInput,
    GraphOutput,
    SearchPluginInput,
    SearchPluginOutput,
    BrowsePluginInput,
    BrowsePluginOutput,
    FeishuQueryInput,
    FeishuQueryOutput,
    FeishuSendMessageInput,
    FeishuSendMessageOutput,
    FeishuAddRecordInput,
    FeishuAddRecordOutput,
)
from graphs.nodes.generate_queries_node import generate_queries_node
from graphs.nodes.process_search_results_node import process_search_results_node
from graphs.nodes.concat_content_node import concat_content_node
from graphs.nodes.extract_history_node import extract_history_node
from graphs.nodes.generate_brief_node import generate_brief_node
from graphs.nodes.feishu_send_message_node import feishu_send_message_node
from graphs.nodes.feishu_add_record_node import feishu_add_record_node

logger = logging.getLogger(__name__)


def _is_local_mode():
    return os.getenv("LOCAL_MODE", "").lower() in ("true", "1", "yes")


def _get_table_config():
    table_id = os.getenv("FEISHU_TABLE_ID", "tblawksRVjcOwPBX")
    app_token = os.getenv("FEISHU_APP_TOKEN", "")
    if not app_token:
        app_token = table_id
    return app_token, table_id


# 搜索节点包装
def search_plugin_node(
    state: SearchPluginInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> SearchPluginOutput:
    """
    title: 搜索AI情报
    desc: 使用搜索插件批处理模式搜索8个AI情报主题
    integrations: web-search
    """
    all_results = []
    
    for query in state.queries:
        try:
            if _is_local_mode():
                from local.search import SearchClient as LocalSearchClient
                client = LocalSearchClient()
                response = client.web_search(query=query, count=3)
            else:
                from coze_coding_dev_sdk import SearchClient
                ctx = runtime.context
                client = SearchClient(ctx=ctx)
                response = client.web_search(query=query, count=3, need_summary=True)
            
            if response.web_items:
                for item in response.web_items:
                    result = {
                        "title": item.title or "",
                        "url": item.url or "",
                        "snippet": item.snippet or "",
                        "site_name": item.site_name or "",
                        "summary": item.summary or "",
                    }
                    all_results.append(result)
        except Exception:
            continue
    
    return SearchPluginOutput(search_results=all_results)


# 浏览节点包装
def browse_plugin_node(
    state: BrowsePluginInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> BrowsePluginOutput:
    """
    title: 浏览网页内容
    desc: 使用浏览插件批处理模式提取网页核心技术动态
    integrations: fetch-url
    """
    browse_results = []
    
    for url in state.top_urls[:15]:
        try:
            if _is_local_mode():
                from local.fetch import FetchClient as LocalFetchClient
                client = LocalFetchClient()
                response = client.fetch(url=url)
            else:
                from coze_coding_dev_sdk.fetch import FetchClient
                ctx = runtime.context
                client = FetchClient(ctx=ctx)
                response = client.fetch(url=url)
            
            if response.status_code == 0:
                text_parts = []
                for item in response.content:
                    if hasattr(item, 'type') and item.type == "text":
                        text_parts.append(item.text)
                
                content = "\n".join(text_parts)
                
                browse_results.append({
                    "url": url,
                    "title": response.title or "",
                    "content": content[:2000],
                })
        except Exception:
            continue
    
    return BrowsePluginOutput(browse_results=browse_results)


# 飞书查询节点包装
def feishu_query_node(
    state: FeishuQueryInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> FeishuQueryOutput:
    """
    title: 查询历史简报
    desc: 从飞书多维表格查询最近一条简报记录
    integrations: feishu-base
    """
    import requests
    import json
    
    history_record = None
    query_error = None
    resp_data = None
    app_token, table_id = _get_table_config()
    
    try:
        if _is_local_mode():
            from local.feishu import query_records as local_query
            resp_data = local_query(app_token, table_id)
        else:
            from coze_workload_identity import Client
            client = Client()
            raw_credential = client.get_integration_credential("integration-feishu-base")
            logger.info(f"[feishu_query] raw_credential type={type(raw_credential).__name__}, len={len(str(raw_credential))}")
            
            if not raw_credential:
                query_error = "获取飞书access_token为空，请在Coze集成页面确认\"飞书多维表格\"已授权"
                logger.error(f"[feishu_query] {query_error}")
            else:
                access_token = raw_credential
                if isinstance(raw_credential, str) and raw_credential.strip().startswith("{"):
                    try:
                        cred_json = json.loads(raw_credential)
                        access_token = cred_json.get("access_token", cred_json.get("token", raw_credential))
                    except json.JSONDecodeError:
                        pass
                
                headers = {
                    "Authorization": f"Bearer {access_token}",
                    "Content-Type": "application/json; charset=utf-8",
                }
                
                base_url = "https://open.larkoffice.com/open-apis"
                payload = {"page_size": 1}
                
                resp = requests.post(
                    f"{base_url}/bitable/v1/apps/{app_token}/tables/{table_id}/records/search",
                    headers=headers,
                    json=payload,
                    timeout=30
                )
                resp_data = resp.json()
                logger.info(f"[feishu_query] HTTP {resp.status_code}, code={resp_data.get('code')}, msg={resp_data.get('msg')}")
        
        if isinstance(resp_data, dict) and resp_data.get("code") == 0:
            items = resp_data.get("data", {}).get("items", [])
            if items:
                history_record = items[0]
        elif isinstance(resp_data, dict):
            query_error = f"查询历史记录失败: [{resp_data.get('code')}] {resp_data.get('msg', '未知错误')}"
        
    except Exception as e:
        query_error = f"查询异常: {str(e)}"
        logger.error(f"[feishu_query] {query_error}", exc_info=True)
    
    if query_error:
        logger.warning(f"[feishu_query] {query_error}")
    
    return FeishuQueryOutput(history_record=history_record)


# 主图编排
builder = StateGraph(GlobalState, input_schema=GraphInput, output_schema=GraphOutput)

# 添加节点
builder.add_node("generate_queries", generate_queries_node)
builder.add_node("search_plugin", search_plugin_node)
builder.add_node("process_search", process_search_results_node)
builder.add_node("browse_plugin", browse_plugin_node)
builder.add_node("concat_content", concat_content_node)
builder.add_node("feishu_query", feishu_query_node)
builder.add_node("extract_history", extract_history_node)
builder.add_node("generate_brief", generate_brief_node)
builder.add_node("feishu_send_message", feishu_send_message_node)
builder.add_node("feishu_add_record", feishu_add_record_node)

# 设置入口点
builder.set_entry_point("generate_queries")

# 添加边 - 串行执行
builder.add_edge("generate_queries", "search_plugin")
builder.add_edge("search_plugin", "process_search")
builder.add_edge("process_search", "browse_plugin")
builder.add_edge("browse_plugin", "concat_content")
builder.add_edge("concat_content", "feishu_query")
builder.add_edge("feishu_query", "extract_history")
builder.add_edge("extract_history", "generate_brief")
builder.add_edge("generate_brief", "feishu_send_message")
builder.add_edge("feishu_send_message", "feishu_add_record")
builder.add_edge("feishu_add_record", END)

# 编译图
main_graph = builder.compile()
