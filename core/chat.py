"""
大脑模块 — 调用 LLM 生成回复(流式)
输入:对话历史 list[dict],形如 [{"role": "system/user/assistant", "content": "..."}]
输出:生成器,逐段 yield 回复文本(str)
内部:创建 OpenAI 兼容 client,流式请求 GLM 5.2
"""
from openai import OpenAI

from core.config import API_BASE_URL, API_KEY, MODEL_NAME


def stream_chat(history: list[dict]):
    """流式调用 LLM,逐段产出回复文本。

    Args:
        history: 对话历史,第一条通常是 system prompt。
    Yields:
        str: 回复文本的一个片段。
    """
    # 每次调用新建 client:无状态,本应用量级无需复用连接池,简单优先
    client = OpenAI(
        base_url=API_BASE_URL,
        api_key=API_KEY,
    )
    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=history,
        temperature=0.8,  # 稍高,说话更自然
        stream=True,
    )
    # 流式逐 chunk 取增量文本;首个 chunk 常只带 role、content 为空,故要判空再 yield
    for chunk in response:
        delta = chunk.choices[0].delta.content
        if delta:
            yield delta
