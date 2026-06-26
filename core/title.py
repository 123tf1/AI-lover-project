"""
标题生成模块 — 调 LLM 给会话起标题
输入:对话历史 list[dict](含 system)
输出:标题字符串(≤8 字)
内部:非流式调用 GLM,低温度,截断防 token 爆
"""
from openai import OpenAI

from core.config import API_BASE_URL, API_KEY, MODEL_NAME


def generate_title(messages: list[dict]) -> str:
    """根据对话内容生成 ≤8 字的标题。

    Args:
        messages: 对话历史(含 system,会被过滤掉)。
    Returns:
        标题字符串。失败时返回"新对话"。
    """
    # 把对话拼成文本(system 不参与)
    convo = "\n".join(
        f"{m['role']}: {m['content']}"
        for m in messages
        if m["role"] != "system"
    )
    # 没内容就不起标题
    if not convo.strip():
        return "新对话"

    try:
        client = OpenAI(base_url=API_BASE_URL, api_key=API_KEY)
        resp = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": "用不超过8个汉字总结下面对话的主题,只输出标题,不要标点不要引号"},
                {"role": "user", "content": convo[:1000]},  # 截断防 token 爆
            ],
            temperature=0.3,  # 低温度,标题稳定
            stream=False,
            max_tokens=20,  # 标题很短,20 token 够用且控成本
        )
        title = resp.choices[0].message.content.strip()
        return title or "新对话"  # 模型只吐空白/空串时兜底,和异常分支走同一个默认值
    except Exception:
        # 起标题失败不影响主流程,降级为默认
        return "新对话"
