"""
AI情报增量简报机器人 - 状态定义
"""
from typing import List, Optional, Any
from pydantic import BaseModel, Field


class GlobalState(BaseModel):
    """全局状态定义"""
    # 入口参数
    idea: str = Field(default="", description="用户输入的触发内容")
    
    # 生成搜索词节点输出
    query_date: str = Field(default="", description="查询日期 YYYY-MM-DD")
    yesterday: str = Field(default="", description="前一天日期 YYYY-MM-DD")
    queries: List[str] = Field(default=[], description="搜索词数组")
    
    # 搜索节点输出
    search_results: List[dict] = Field(default=[], description="搜索结果列表")
    
    # 处理搜索结果节点输出
    top_urls: List[str] = Field(default=[], description="去重后的URL列表，最多15个")
    search_summary: str = Field(default="", description="搜索摘要")
    
    # 浏览节点输出
    browse_results: List[dict] = Field(default=[], description="浏览结果列表")
    
    # 拼接内容节点输出
    raw_intel: str = Field(default="", description="拼接后的原始情报")
    
    # 飞书查询节点输出
    history_record: Optional[dict] = Field(default=None, description="历史简报记录")
    
    # 提取历史简报节点输出
    previous_brief: str = Field(default="", description="历史简报内容")
    
    # 生成简报节点输出
    brief_content: str = Field(default="", description="生成的简报内容")
    
    # 发送飞书消息结果
    feishu_send_result: Optional[str] = Field(default=None, description="飞书消息发送结果")
    
    # 新增记录结果
    feishu_add_result: Optional[str] = Field(default=None, description="飞书新增记录结果")


class GraphInput(BaseModel):
    """工作流输入"""
    idea: str = Field(..., description="用户输入的触发内容")


class GraphOutput(BaseModel):
    """工作流输出"""
    brief_content: str = Field(..., description="生成的简报内容")
    feishu_send_result: Optional[str] = Field(default=None, description="飞书消息发送结果")
    feishu_add_result: Optional[str] = Field(default=None, description="飞书新增记录结果")


class GenerateQueriesInput(BaseModel):
    """生成搜索词节点的输入"""
    idea: str = Field(..., description="用户输入的触发内容")


class GenerateQueriesOutput(BaseModel):
    """生成搜索词节点的输出"""
    query_date: str = Field(..., description="查询日期 YYYY-MM-DD")
    yesterday: str = Field(..., description="前一天日期 YYYY-MM-DD")
    queries: List[str] = Field(..., description="搜索词数组")


# ============ 包装节点输入输出类型 ============

class SearchPluginInput(BaseModel):
    """搜索插件节点的输入"""
    queries: List[str] = Field(..., description="搜索词数组")


class SearchPluginOutput(BaseModel):
    """搜索插件节点的输出"""
    search_results: List[dict] = Field(..., description="搜索结果列表")


class BrowsePluginInput(BaseModel):
    """浏览插件节点的输入"""
    top_urls: List[str] = Field(..., description="URL列表")


class BrowsePluginOutput(BaseModel):
    """浏览插件节点的输出"""
    browse_results: List[dict] = Field(..., description="浏览结果列表")


class FeishuQueryInput(BaseModel):
    """飞书查询节点的输入"""
    pass


class FeishuQueryOutput(BaseModel):
    """飞书查询节点的输出"""
    history_record: Optional[dict] = Field(default=None, description="历史简报记录")


# ============ 飞书消息发送节点类型 ============

class FeishuSendMessageInput(BaseModel):
    """飞书消息发送节点的输入"""
    brief_content: str = Field(..., description="简报内容")


class FeishuSendMessageOutput(BaseModel):
    """飞书消息发送节点的输出"""
    feishu_send_result: str = Field(..., description="发送结果")


# ============ 飞书新增记录节点类型 ============

class FeishuAddRecordInput(BaseModel):
    """飞书新增记录节点的输入"""
    query_date: str = Field(..., description="查询日期")
    brief_content: str = Field(..., description="简报内容")


class FeishuAddRecordOutput(BaseModel):
    """飞书新增记录节点的输出"""
    feishu_add_result: str = Field(..., description="新增记录结果")


# ============ 其他节点输入输出类型 ============

class ProcessSearchInput(BaseModel):
    """处理搜索结果节点的输入"""
    search_results: List[dict] = Field(..., description="搜索结果列表")


class ProcessSearchOutput(BaseModel):
    """处理搜索结果节点的输出"""
    top_urls: List[str] = Field(..., description="去重后的URL列表")
    search_summary: str = Field(..., description="搜索摘要")


class ConcatContentInput(BaseModel):
    """拼接内容节点的输入"""
    browse_results: List[dict] = Field(..., description="浏览结果列表")
    search_summary: str = Field(..., description="搜索摘要")


class ConcatContentOutput(BaseModel):
    """拼接内容节点的输出"""
    raw_intel: str = Field(..., description="拼接后的原始情报")


class ExtractHistoryInput(BaseModel):
    """提取历史简报节点的输入"""
    history_record: Optional[dict] = Field(default=None, description="历史简报记录")


class ExtractHistoryOutput(BaseModel):
    """提取历史简报节点的输出"""
    previous_brief: str = Field(..., description="历史简报内容")


class GenerateBriefInput(BaseModel):
    """生成简报节点的输入"""
    query_date: str = Field(..., description="查询日期")
    raw_intel: str = Field(..., description="原始情报")
    previous_brief: str = Field(..., description="历史简报")


class GenerateBriefOutput(BaseModel):
    """生成简报节点的输出"""
    brief_content: str = Field(..., description="生成的简报内容")
