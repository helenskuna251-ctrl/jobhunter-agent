import os
import time
import base64
from openai import OpenAI
from config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, DEEPSEEK_MODEL

# DeepSeek 客户端（文本对话）
client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url=DEEPSEEK_BASE_URL)

# 智谱视觉客户端（图片识别，GLM-4V-Flash 免费）
vision_client = OpenAI(
    api_key=os.getenv("VISION_API_KEY", ""),
    base_url=os.getenv("VISION_BASE_URL", "https://open.bigmodel.cn/api/paas/v4"),
)
VISION_MODEL = os.getenv("VISION_MODEL", "GLM-4V-Flash")

MAX_RETRIES = 3
TIMEOUT = 120


def chat_completion(
        messages: list[dict],
        tools: list[dict] | None = None,
        tool_choice: str | None = None,
        temperature: float = 0.7,
) -> dict:
    """调用 DeepSeek 文本对话，支持 function calling"""
    for attempt in range(MAX_RETRIES):
        try:
            kwargs = {
                "model": DEEPSEEK_MODEL,
                "messages": messages,
                "temperature": temperature,
                "timeout": TIMEOUT,
            }
            if tools:
                kwargs["tools"] = tools
            if tool_choice:
                kwargs["tool_choice"] = tool_choice

            response = client.chat.completions.create(**kwargs)
            return {
                "message": response.choices[0].message,
                "usage": response.usage,
            }
        except Exception as e:
            if attempt < MAX_RETRIES - 1:
                time.sleep(2 ** attempt)
                continue
            raise RuntimeError(f"DeepSeek API 调用失败（已重试{MAX_RETRIES}次）: {e}")


def vision_completion(image_base64: str, prompt: str) -> str:
    """调用智谱 GLM-4V-Flash 识别图片内容（免费）"""
    messages = [
        {
            "role": "user",
            "content": [
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:image/png;base64,{image_base64}"
                    },
                },
                {
                    "type": "text",
                    "text": prompt,
                },
            ],
        }
    ]

    for attempt in range(MAX_RETRIES):
        try:
            response = vision_client.chat.completions.create(
                model=VISION_MODEL,
                messages=messages,
                timeout=TIMEOUT,
            )
            return response.choices[0].message.content
        except Exception as e:
            if attempt < MAX_RETRIES - 1:
                time.sleep(2 ** attempt)
                continue
            raise RuntimeError(f"图片识别失败（已重试{MAX_RETRIES}次）: {e}")