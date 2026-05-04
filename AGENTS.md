## 项目概述
- **名称**: AI情报增量简报机器人
- **功能**: 自动收集AI领域最新情报，生成增量简报并同步飞书

### 节点清单
| 节点名 | 文件位置 | 类型 | 功能描述 | 分支逻辑 | 配置文件 |
|-------|---------|------|---------|---------|---------|
| generate_queries | `graphs/nodes/generate_queries_node.py` | task | 生成日期和8个AI情报搜索词 | - | - |
| search_plugin | `graphs/graph.py` | task | 批处理搜索8个主题，返回搜索结果 | - | - |
| process_search | `graphs/nodes/process_search_results_node.py` | task | 提取去重URL(最多15个)和搜索摘要 | - | - |
| browse_plugin | `graphs/graph.py` | task | 批处理浏览URL，提取核心技术动态 | - | - |
| concat_content | `graphs/nodes/concat_content_node.py` | task | 拼接浏览内容与搜索摘要为原始情报 | - | - |
| feishu_query | `graphs/graph.py` | task | 查询飞书多维表格获取历史简报 | - | - |
| extract_history | `graphs/nodes/extract_history_node.py` | task | 从历史记录提取简报内容 | - | - |
| generate_brief | `graphs/nodes/generate_brief_node.py` | agent | 基于情报生成增量简报 | - | `config/brief_generation_llm_cfg.json` |
| feishu_send_message | `graphs/nodes/feishu_send_message_node.py` | task | 发送Markdown简报到飞书 | - | - |
| feishu_add_record | `graphs/nodes/feishu_add_record_node.py` | task | 新增简报记录到飞书多维表格 | - | - |

**类型说明**: task(task节点) / agent(大模型) / condition(条件分支) / looparray(列表循环) / loopcond(条件循环)

## 工作流入口
- **输入**: idea (String) - 用户输入的触发内容
- **输出**: brief_content (String) - 生成的AI简报内容

## 数据流程
```
idea -> generate_queries -> search_plugin -> process_search 
       -> browse_plugin -> concat_content -> feishu_query 
       -> extract_history -> generate_brief 
       -> feishu_send_message -> feishu_add_record -> 结束
```

## 技能使用
- 节点`search_plugin`使用技能`web-search`
- 节点`browse_plugin`使用技能`fetch-url`
- 节点`feishu_query`使用技能`feishu-base`
- 节点`feishu_send_message`使用技能`feishu-message`
- 节点`feishu_add_record`使用技能`feishu-base`
- 节点`generate_brief`使用技能`llm`（模型: doubao-seed-1-8-251228）

## 飞书配置
### 多维表格
- **table_id**: tblawksRVjcOwPBX
- **视图**: vewjUItWzO
- **排序**: 按"触发时间"降序
- **返回**: 1条记录
- **新增字段**: 查询日期、简报内容

### 消息发送
- 使用飞书自定义机器人webhook发送Markdown格式消息
