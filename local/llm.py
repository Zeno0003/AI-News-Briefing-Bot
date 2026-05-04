"""
本地大语言模型调用模块
支持 OpenAI 兼容接口（豆包/DeepSeek/OpenAI 等）
"""
import os
import logging
from dataclasses import dataclass
from typing import List, Optional

logger = logging.getLogger(__name__)


@dataclass
class LLMMessage:
    content: str


class LLMResponse:
    def __init__(self, content=""):
        self.content = content


class LLMClient:
    """本地大模型客户端（OpenAI 兼容）"""
    
    def __init__(self, ctx=None):
        self.ctx = ctx
        self.api_key = os.getenv("LLM_API_KEY", "")
        self.api_base = os.getenv("LLM_API_BASE", "https://api.openai.com/v1")
    
    def invoke(self, messages, model="gpt-3.5-turbo", temperature=0.7,
               max_completion_tokens=4096, thinking="enabled", **kwargs):
        """调用大模型"""
        import requests
        
        if not self.api_key:
            return LLMResponse(content="[错误] LLM_API_KEY 未配置，请在 .env 文件中设置")
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        
        openai_messages = []
        for msg in messages:
            role = "system" if hasattr(msg, 'type') and msg.type == "system" else "user"
            content = msg.content if hasattr(msg, 'content') else str(msg)
            openai_messages.append({"role": role, "content": content})
        
        payload = {
            "model": model,
            "messages": openai_messages,
            "temperature": temperature,
            "max_tokens": max_completion_tokens,
        }
        
        try:
            resp = requests.post(
                f"{self.api_base}/chat/completions",
                headers=headers,
                json=payload,
                timeout=300
            )
            resp_data = resp.json()
            
            if "choices" in resp_data and len(resp_data["choices"]) > 0:
                content = resp_data["choices"][0]["message"]["content"]
                return LLMResponse(content=content)
            else:
                error_msg = resp_data.get("error", {}).get("message", str(resp_data))
                logger.error(f"LLM 调用失败: {error_msg}")
                return LLMResponse(content=f"[LLM错误] {error_msg}")
                
        except Exception as e:
            logger.error(f"LLM 调用异常: {e}")
            return LLMResponse(content=f"[LLM异常] {str(e)}")
