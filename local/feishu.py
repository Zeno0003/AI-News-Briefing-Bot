"""
本地飞书 API 模块
使用飞书开放平台 App ID + App Secret 获取 tenant_access_token
"""
import os
import time
import logging
import json

logger = logging.getLogger(__name__)

_token_cache = {}
BASE_URL = "https://open.feishu.cn/open-apis"


def _get_app_access_token():
    """获取飞书 tenant_access_token（带缓存）"""
    app_id = os.getenv("FEISHU_APP_ID", "")
    app_secret = os.getenv("FEISHU_APP_SECRET", "")
    
    if not app_id or not app_secret:
        logger.error("FEISHU_APP_ID 或 FEISHU_APP_SECRET 未配置")
        return None
    
    cache_key = f"{app_id}"
    cached = _token_cache.get(cache_key)
    if cached and cached["expires_at"] > time.time():
        return cached["token"]
    
    try:
        import requests
        resp = requests.post(
            f"{BASE_URL}/auth/v3/tenant_access_token/internal",
            json={"app_id": app_id, "app_secret": app_secret},
            timeout=10
        )
        data = resp.json()
        
        if data.get("code") == 0:
            token = data["tenant_access_token"]
            expires_in = data.get("expire", 7200)
            _token_cache[cache_key] = {
                "token": token,
                "expires_at": time.time() + expires_in - 300
            }
            logger.info("飞书 tenant_access_token 获取成功")
            return token
        else:
            logger.error(f"获取飞书 token 失败: [{data.get('code')}] {data.get('msg')}")
            return None
    except Exception as e:
        logger.error(f"获取飞书 token 异常: {e}")
        return None


def get_feishu_token():
    """获取飞书 API 访问令牌（兼容 coze_workload_identity 接口）"""
    return _get_app_access_token()


def feishu_request(method, path, payload=None, timeout=30):
    """通用飞书 API 请求"""
    import requests
    
    token = _get_app_access_token()
    if not token:
        return {"code": -1, "msg": "未获取到飞书 access_token，请检查 FEISHU_APP_ID/FEISHU_APP_SECRET 配置"}
    
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json; charset=utf-8",
    }
    
    url = f"{BASE_URL}{path}"
    
    try:
        if method.upper() == "GET":
            resp = requests.get(url, headers=headers, timeout=timeout)
        else:
            resp = requests.post(url, headers=headers, json=payload, timeout=timeout)
        return resp.json()
    except Exception as e:
        return {"code": -1, "msg": str(e)}


def query_records(app_token, table_id, sort_field=None, page_size=1):
    """查询多维表格记录（不排序则返回最近记录）"""
    payload = {"page_size": page_size}
    if sort_field:
        payload["sort"] = [{"field_name": sort_field, "desc": True}]
    logger.info(f"[feishu] query_records app_token={app_token} table_id={table_id}")
    resp = feishu_request(
        "POST",
        f"/bitable/v1/apps/{app_token}/tables/{table_id}/records/search",
        payload=payload
    )
    return resp


def add_record(app_token, table_id, fields):
    """新增多维表格记录"""
    payload = {"records": [{"fields": fields}]}
    logger.info(f"[feishu] add_record app_token={app_token} table_id={table_id} fields={list(fields.keys())}")
    resp = feishu_request(
        "POST",
        f"/bitable/v1/apps/{app_token}/tables/{table_id}/records/batch_create",
        payload=payload
    )
    logger.info(f"[feishu] add_record response code={resp.get('code')} msg={resp.get('msg')}")
    return resp


def send_webhook_message(webhook_url, content):
    """通过 webhook 发送飞书消息"""
    import requests
    
    payload = {
        "msg_type": "post",
        "content": {
            "post": {
                "zh_cn": {
                    "title": "🤖 AI情报简报",
                    "content": [[{"tag": "lark_md", "text": content}]]
                }
            }
        }
    }
    
    try:
        resp = requests.post(webhook_url, json=payload, timeout=30)
        return resp.json()
    except Exception as e:
        return {"code": -1, "msg": str(e)}


def get_user_open_id(email):
    """通过邮箱获取用户 open_id"""
    token = _get_app_access_token()
    if not token:
        return None, "未获取到飞书 access_token"
    
    import requests
    resp = requests.post(
        f"{BASE_URL}/contact/v3/users/batch_get_id?user_id_type=open_id",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json; charset=utf-8",
        },
        json={"emails": [email]},
        timeout=10
    )
    data = resp.json()
    logger.info(f"[feishu] get_user_open_id email={email} code={data.get('code')} msg={data.get('msg')}")
    
    if data.get("code") == 0:
        user_list = data.get("data", {}).get("user_list", [])
        if user_list:
            return user_list[0].get("user_id"), None
        return None, f"未找到邮箱 {email} 对应的用户"
    return None, f"[{data.get('code')}] {data.get('msg')}"


def send_direct_message(open_id, content):
    """发送私信给指定用户"""
    token = _get_app_access_token()
    if not token:
        return {"code": -1, "msg": "未获取到飞书 access_token"}
    
    import requests
    
    content_json = json.dumps({
        "zh_cn": {
            "title": "🤖 AI情报简报",
            "content": [[{"tag": "lark_md", "text": content}]]
        }
    })
    
    payload = {
        "receive_id": open_id,
        "msg_type": "post",
        "content": content_json,
    }
    
    resp = requests.post(
        f"{BASE_URL}/im/v1/messages?receive_id_type=open_id",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json; charset=utf-8",
        },
        json=payload,
        timeout=30
    )
    data = resp.json()
    logger.info(f"[feishu] send_direct_message open_id={open_id} code={data.get('code')} msg={data.get('msg')}")
    return data
