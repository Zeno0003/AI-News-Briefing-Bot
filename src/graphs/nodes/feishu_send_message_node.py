"""
飞书消息发送节点
"""
import os
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context

from graphs.state import FeishuSendMessageInput, FeishuSendMessageOutput


def _is_local_mode():
    return os.getenv("LOCAL_MODE", "").lower() in ("true", "1", "yes")


def feishu_send_message_node(
    state: FeishuSendMessageInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> FeishuSendMessageOutput:
    """
    title: 发送飞书消息
    desc: 将简报内容作为Markdown消息发送到当前用户
    integrations: feishu-message
    """
    import requests
    import json
    import logging
    
    logger = logging.getLogger(__name__)
    result = "消息发送失败"
    
    try:
        brief_content = state.brief_content
        
        if _is_local_mode():
            webhook_url = os.getenv("FEISHU_WEBHOOK_URL", "")
            if webhook_url:
                from local.feishu import send_webhook_message as local_send
                resp_data = local_send(webhook_url, brief_content)
            else:
                receive_email = os.getenv("FEISHU_RECEIVE_EMAIL", "")
                if not receive_email:
                    return FeishuSendMessageOutput(
                        feishu_send_result="获取webhook失败: 请配置 FEISHU_WEBHOOK_URL 或 FEISHU_RECEIVE_EMAIL"
                    )
                
                from local.feishu import get_user_open_id, send_direct_message
                open_id, err = get_user_open_id(receive_email)
                if err:
                    return FeishuSendMessageOutput(feishu_send_result=f"获取用户open_id失败: {err}")
                
                resp_data = send_direct_message(open_id, brief_content)
        else:
            from coze_workload_identity import Client
            
            client = Client()
            credential = client.get_integration_credential("integration-feishu-message")
            webhook_info = json.loads(credential)
            webhook_url = webhook_info.get("webhook_url", "")
            
            if not webhook_url:
                return FeishuSendMessageOutput(feishu_send_result="获取webhook失败")
            
            # 发送富文本消息（支持Markdown）
            payload = {
                "msg_type": "post",
                "content": {
                    "post": {
                        "zh_cn": {
                            "title": "🤖 AI情报简报",
                            "content": [
                                [
                                    {"tag": "lark_md", "text": brief_content}
                                ]
                            ]
                        }
                    }
                }
            }
            
            response = requests.post(webhook_url, json=payload, timeout=30)
            resp_data = response.json()
        
        if resp_data.get("code") == 0 or resp_data.get("StatusCode") == 0:
            result = "消息发送成功"
        else:
            result = f"发送失败: {resp_data.get('msg', resp_data.get('status', '未知错误'))}"
            
    except Exception as e:
        result = f"发送异常: {str(e)}"
        logger.error(f"[feishu_send_message] {result}", exc_info=True)
    
    return FeishuSendMessageOutput(feishu_send_result=result)
