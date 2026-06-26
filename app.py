"""
AI 智能伴侣 — Streamlit 主程序(界面层)
职责:只管 UI 渲染和交互编排,业务逻辑在 core/ memory/ storage/ 模块里。
运行:streamlit run app.py
"""
import streamlit as st

from core.config import API_KEY, MODEL_NAME
from core.chat import stream_chat
from memory.session import (
    init_session,
    new_session,
    switch_session,
    delete_session,
    save_current_if_dirty,
    update_persona,
    append_message,
    get_display_history,
    get_history_for_llm,
    maybe_generate_title,
)
from storage.filestore import list_sessions

# ============ 页面设置 ============
st.set_page_config(
    page_title="AI 智能伴侣",
    page_icon="💛",
    layout="centered",
)

# ============ 初始化会话状态 ============
init_session()

# ============ 侧边栏 ============
with st.sidebar:
    # ---- 伴侣定制(当前会话的人设,每会话独立)----
    st.header("🪄 当前伴侣")
    new_name = st.text_input("名字", value=st.session_state.persona_name, key="name_input")
    new_personality = st.text_area(
        "性格",
        value=st.session_state.persona_personality,
        height=80,
        help="用一句话描述 TA 的性格,只影响当前会话",
        key="personality_input",
    )
    # 人设变了 → 更新当前会话的人设(替换 system prompt)
    # 用 new 跟 session_state 比对:只在实际改动时才写,避免每次 rerun 循环里重复触发更新
    if new_name != st.session_state.persona_name or new_personality != st.session_state.persona_personality:
        update_persona(new_name, new_personality)  # 把新人设落到当前会话(覆盖 system prompt),不影响别的会话
        st.rerun()  # 顶部标题取的是 persona_name,必须重渲染才能让新名字立刻显示出来

    st.divider()

    # ---- 会话管理 ----
    st.header("💾 会话管理")
    if st.button("➕ 新建会话", use_container_width=True):
        new_session(st.session_state.persona_name, st.session_state.persona_personality)
        st.rerun()

    st.write("📂 历史会话")
    sessions = list_sessions()
    if not sessions:
        st.caption("还没有历史会话")
    else:
        for s in sessions:
            # is_current:这条是不是正在聊的会话;用它来高亮、并且禁止重复切到自己/删掉自己
            is_current = (s["id"] == st.session_state.current_session_id)
            col_title, col_del = st.columns([5, 1])
            # 当前会话高亮(禁用点击)+ 前面加个标记
            # ● 标记 + disabled 让用户一眼看出"正在哪条",且点了也不会触发无意义的 switch
            label = ("● " if is_current else "  ") + f"[{s['name']}] {s['title']}"
            if col_title.button(label, key=f"sw_{s['id']}", disabled=is_current, use_container_width=True):
                switch_session(s["id"])  # 切到选中的会话:人设/历史/标题都会跟着换
                st.rerun()
            if col_del.button("🗑️", key=f"del_{s['id']}", disabled=is_current):
                # 删除也禁用 is_current:正在聊的会话不能删,避免删完 current_session_id 悬空
                delete_session(s["id"])
                st.rerun()

    st.divider()
    st.header("⚙️ 其他")
    st.write(f"**模型**:{MODEL_NAME}")

    st.divider()
    st.markdown(
        "💡 **说明**\n\n"
        "改名字/性格只影响当前会话。\n"
        "每个会话有独立的人设,切换时人设跟着变。\n"
        "对话自动保存到 sessions/ 文件夹,关掉再开还在。"
    )

# ============ 检查 Key ============
# 没有 key 就没法调 GLM:这里兜底拦住,只留侧边栏和提示,不再往下渲染聊天界面
if not API_KEY:
    st.warning(
        "⚠️ 还没配置 API Key!请在项目目录下创建 `.env` 文件,填入:\n\n"
        "```\nAPI_BASE_URL=你的接口地址/v1\nAPI_KEY=你的key\nMODEL_NAME=glm-5.2\n```\n\n"
        "可参考 `.env.example` 模板。"
    )
    st.stop()  # 没配置就直接停,避免后面聊天流程在缺 key 的情况下空转报错

# ============ 标题(显示当前会话的伴侣名 + 标题)============
st.title(f"💛 {st.session_state.persona_name}")
if st.session_state.title != "新对话":
    st.caption(f"当前会话:{st.session_state.title}")
else:
    st.caption("用 Streamlit + GLM 5.2 搭建")

# ============ 显示已有对话 ============
for msg in get_display_history():
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# ============ 输入框 + 回复逻辑 ============
if user_input := st.chat_input("和我说说话吧~"):
    # 1. 显示并存储用户消息
    # 先渲染气泡再存盘:保证界面已经画出来,即便后面步骤出错,用户这句话也已经落库不丢
    with st.chat_message("user"):
        st.markdown(user_input)
    append_message("user", user_input)  # 写进当前会话历史(内存 + dirty 标记),给下一轮 LLM 用

    # 2. 调用 LLM 并流式显示回复
    # 用 write_stream 边收 token 边吐到界面,体验上像在打字;get_history_for_llm 给的是带人设的完整上下文
    with st.chat_message("assistant"):
        try:
            reply = st.write_stream(stream_chat(get_history_for_llm()))
        except Exception as e:
            # 流式失败兜底:把错误文本当成本轮回复,既能在界面显示也能存盘,保持对话上下文连贯
            reply = f"抱歉,出错了:{e}"
            st.markdown(reply)

    # 3. 存储 AI 回复 + 尝试起标题 + 保底存盘
    append_message("assistant", reply)  # 把这一轮 AI 回复也写进历史,凑成完整一问一答
    maybe_generate_title()  # 开头几轮时按首条用户消息给会话起个有意义的标题(只起一次)
    save_current_if_dirty()  # 标记过 dirty 就落盘:sessions/ 文件夹里,关掉重开还在
