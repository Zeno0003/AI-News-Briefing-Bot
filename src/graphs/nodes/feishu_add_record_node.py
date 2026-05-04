"""
飞书新增记录节点
"""
import os
import time
from datetime import datetime
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context

from graphs.state import FeishuAddRecordInput, FeishuAddRecordOutput


def _is_local_mode():
    return os.getenv("LOCAL_MODE", "").lower() in ("true", "1", "yes")


def _get_table_config():
    table_id = os.getenv("FEISHU_TABLE_ID", "tblawksRVjcOwPBX")
    app_token = os.getenv("FEISHU_APP_TOKEN", "")
    if not app_token:
        app_token = table_id
    return app_token, table_id


def _to_feishu_datetime(date_str):
    dt = datetime.strptime(date_str, "%Y-%m-%d")
    return int(dt.timestamp() * 1000)


def feishu_add_record_node(
    state: FeishuAddRecordInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> FeishuAddRecordOutput:
    """
    title: 新增飞书记录
    desc: 将简报写入飞书多维表格
    integrations: feishu-base
    """
    import requests
    import json
    import logging
    
    logger = logging.getLogger(__name__)
    result = "记录新增失败"
    app_token, table_id = _get_table_config()
    query_date_ts = _to_feishu_datetime(state.query_date)
    
    try:
        if _is_local_mode():
            from local.feishu import add_record as local_add
            resp_data = local_add(app_token, table_id, {
                "查询日期": query_date_ts,
                "简报内容": state.brief_content
            })
        else:
            from coze_workload_identity import Client
            
            client = Client()
            raw_credential = client.get_integration_credential("integration-feishu-base")
            logger.info(f"[feishu_add_record] raw_credential type={type(raw_credential).__name__}, len={len(str(raw_credential)) if raw_credential else 0}")
            
            if not raw_credential:
                result = "获取飞书access_token为空，请在Coze集成页面确认\"飞书多维表格\"已授权"
                logger.error(f"[feishu_add_record] {result}")
                return FeishuAddRecordOutput(feishu_add_result=result)
            
            access_token = raw_credential
            if isinstance(raw_credential, str) and raw_credential.strip().startswith("{"):
                try:
                    cred_json = json.loads(raw_credential)
                    access_token = cred_json.get("access_token", cred_json.get("token", raw_credential))
                    logger.info(f"[feishu_add_record] parsed JSON credential, access_token extracted")
                except json.JSONDecodeError:
                    pass
            
            headers = {
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json; charset=utf-8",
            }
            
            base_url = "https://open.larkoffice.com/open-apis"
            payload = {
                "records": [
                    {
                        "fields": {
                            "查询日期": query_date_ts,
                            "简报内容": state.brief_content
                        }
                    }
                ]
            }
            
            resp = requests.post(
                f"{base_url}/bitable/v1/apps/{app_token}/tables/{table_id}/records/batch_create",
                headers=headers,
                json=payload,
                timeout=30
            )
            resp_data = resp.json()
            logger.info(f"[feishu_add_record] HTTP {resp.status_code}, code={resp_data.get('code')}, msg={resp_data.get('msg')}")
        
        if resp_data.get("code") == 0:
            records = resp_data.get("data", {}).get("records", [])
            if records:
                record_id = records[0].get("record_id", "")
                result = f"记录新增成功: {record_id}"
            else:
                result = "记录新增成功"
        else:
            result = f"新增失败: [{resp_data.get('code')}] {resp_data.get('msg', '未知错误')}"
            
    except Exception as e:
        result = f"新增异常: {str(e)}"
        logger.error(f"[feishu_add_record] {result}", exc_info=True)
    
    return FeishuAddRecordOutput(feishu_add_result=result)
