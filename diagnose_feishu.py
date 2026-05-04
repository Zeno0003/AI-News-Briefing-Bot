import requests
from pathlib import Path
from datetime import datetime

env_path = Path(__file__).resolve().parent / ".env"
env = {}
if env_path.exists():
    with open(env_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, _, value = line.partition("=")
                env[key.strip()] = value.strip().strip('"').strip("'")

APP_ID = env.get("FEISHU_APP_ID", "")
APP_SECRET = env.get("FEISHU_APP_SECRET", "")
APP_TOKEN = env.get("FEISHU_APP_TOKEN", "")
TABLE_ID = env.get("FEISHU_TABLE_ID", "")

print("=" * 56)
print("  飞书多维表格权限诊断")
print("=" * 56)
print(f"  APP_ID    = {APP_ID}")
print(f"  APP_TOKEN = {APP_TOKEN}")
print(f"  TABLE_ID  = {TABLE_ID}")
print()

# 1. 获取 token
print("[1] 获取 tenant_access_token...")
r = requests.post(
    "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal",
    json={"app_id": APP_ID, "app_secret": APP_SECRET},
    timeout=10
)
data = r.json()
if data.get("code") == 0:
    token = data["tenant_access_token"]
    print(f"    OK! token: {token[:30]}...")
else:
    print(f"    FAILED! code={data.get('code')} msg={data.get('msg')}")
    print("    请在开放平台确认 App ID / App Secret 正确")
    exit(1)

headers = {
    "Authorization": f"Bearer {token}",
    "Content-Type": "application/json; charset=utf-8",
}
print()

# 2. 列出数据表
print("[2] 列出多维表格...")
r = requests.get(
    f"https://open.feishu.cn/open-apis/bitable/v1/apps/{APP_TOKEN}/tables",
    headers=headers,
    timeout=10
)
data = r.json()
if data.get("code") == 0:
    tables = data["data"]["items"]
    print(f"    OK! 找到 {len(tables)} 个表:")
    for t in tables:
        name = t.get("name", "?")
        tid = t.get("table_id", "?")
        match = "(当前使用)" if tid == TABLE_ID else ""
        print(f"      - table_id={tid}  name=\"{name}\" {match}")
else:
    code = data.get("code")
    msg = data.get("msg", "")
    print(f"    FAILED! code={code} msg=\"{msg}\"")
    if code == 91403:
        print("    >>> 提示: 请将应用添加为多维表格的协作者")
    exit(1)
print()

# 3. 列出字段
print(f"[3] 列出表格字段 (table_id={TABLE_ID})...")
r = requests.get(
    f"https://open.feishu.cn/open-apis/bitable/v1/apps/{APP_TOKEN}/tables/{TABLE_ID}/fields",
    headers=headers,
    timeout=10
)
data = r.json()
if data.get("code") == 0:
    fields = [f["field_name"] for f in data["data"]["items"]]
    print(f"    OK! 字段列表: {fields}")
    has_date = "查询日期" in fields
    has_brief = "简报内容" in fields
    if has_date and has_brief:
        print("    字段匹配正确: 查询日期 [OK]  简报内容 [OK]")
    else:
        if not has_date:
            print("    WARN: 缺少字段 \"查询日期\"")
        if not has_brief:
            print("    WARN: 缺少字段 \"简报内容\"")
else:
    code = data.get("code")
    msg = data.get("msg", "")
    print(f"    FAILED! code={code} msg=\"{msg}\"")
print()

# 4. 尝试新增一条测试记录
test_dt = datetime(2026, 1, 1)
test_ts = int(test_dt.timestamp() * 1000)

print("[4] 尝试新增一条测试记录...")
payload = {
    "records": [{
        "fields": {
            "查询日期": test_ts,
            "简报内容": "这是一条诊断测试记录，可手动删除。"
        }
    }]
}
r = requests.post(
    f"https://open.feishu.cn/open-apis/bitable/v1/apps/{APP_TOKEN}/tables/{TABLE_ID}/records/batch_create",
    headers=headers,
    json=payload,
    timeout=10
)
data = r.json()
if data.get("code") == 0:
    record_id = data.get("data", {}).get("records", [{}])[0].get("record_id", "?")
    print(f"    SUCCESS! record_id={record_id}")
    print("    请到飞书表格中确认记录已添加，然后可手动删除。")
else:
    code = data.get("code")
    msg = data.get("msg", "")
    print(f"    FAILED! code={code} msg=\"{msg}\"")
    if code == 91403:
        print("    >>> 解: 前往飞书多维表格，将应用添加为「可编辑」协作者")

print()
print("=" * 56)
print("  诊断完成")
print("=" * 56)
