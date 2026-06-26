"""
会话记忆模块 — 协调内存(session_state)与文件存储(filestore)
输入:app.py 调用时传的参数(会话 id、名字、性格、消息)
输出:会话的创建/切换/保存/读取接口
内部:在 session_state 里维护当前会话状态,按需读写 sessions/ 文件

session_state 里维护:
- current_session_id: 当前会话 id(UUID)
- messages: 当前对话历史(含 system)
- title: 当前会话标题
- persona_name / persona_personality: 当前会话的人设(每会话独立)
- created_at: 当前会话创建时间(用于生成文件名)
- is_dirty: 是否有未保存改动
"""
import uuid
import streamlit as st
from datetime import datetime

from core.persona import build_system_prompt
from core.title import generate_title
from storage import filestore

# 默认人设(新建会话时用)
_DEFAULT_NAME = "小知"
_DEFAULT_PERSONALITY = "温柔、体贴、有点小幽默,偶尔会撒娇"

# 起标题的门槛:聊够这么多轮 user 消息才起标题
_MIN_TURNS_FOR_TITLE = 3


def init_session():
    """启动时初始化。若没有当前会话,则新建一个空的(不写盘)。"""
    # 仅在没有任何当前会话时才新建:避免 Streamlit 重跑脚本时把已有会话冲掉
    if "current_session_id" not in st.session_state:
        new_session()
    # 首次启动也确保存储目录就绪
    filestore.init_store()


def _reset_state(name: str, personality: str):
    """把 session_state 重置为一个新会话(内存中,不写盘)。"""
    # 以下各字段一次性覆盖,保证新会话里没有上一会话的残留
    st.session_state.current_session_id = str(uuid.uuid4())  # 每个会话一个 UUID 作为文件名锚点
    st.session_state.created_at = datetime.now().isoformat()  # 记创建时间,文件名/排序要用
    st.session_state.title = "新对话"  # 占位标题,聊够轮数后由 maybe_generate_title 替换
    st.session_state.persona_name = name
    st.session_state.persona_personality = personality
    # 初始消息只放一条 system(由人设生成),user/assistant 还没产生
    st.session_state.messages = [
        {"role": "system", "content": build_system_prompt(name, personality)}
    ]
    st.session_state.is_dirty = False  # 刚开的新会话尚无任何改动,无需落盘


def new_session(name: str = _DEFAULT_NAME, personality: str = _DEFAULT_PERSONALITY):
    """新建会话。先存当前(若有改动),再开空白新会话。"""
    # 顺序很重要:必须先存当前会话,否则 _reset_state 会覆盖状态,当前改动就丢了
    save_current_if_dirty()
    _reset_state(name, personality)


def switch_session(session_id: str):
    """切换到指定会话。先存当前,再从文件加载目标。"""
    # 先存当前:与 new_session 同理,否则切换后当前会话的未存改动永久丢失
    save_current_if_dirty()
    data = filestore.load_session(session_id)
    if data is None:
        # 文件不在了(可能被删):回退到全新会话,而不是停在损坏状态
        _reset_state(_DEFAULT_NAME, _DEFAULT_PERSONALITY)
        return
    # 以下把目标会话的字段逐个搬进 session_state
    st.session_state.current_session_id = session_id
    st.session_state.created_at = data.get("created_at", datetime.now().isoformat())
    st.session_state.title = data["title"]
    st.session_state.persona_name = data["name"]
    st.session_state.persona_personality = data["personality"]
    # 旧会话可能 system 缺失(早期版本未存 system,或文件被手动改过),发给 LLM 前必须补上
    messages = data["messages"]
    if not messages or messages[0].get("role") != "system":
        messages.insert(0, {"role": "system", "content": build_system_prompt(data["name"], data["personality"])})
    st.session_state.messages = messages
    st.session_state.is_dirty = False  # 刚从盘里读出来,与盘一致,无需再存


def save_current_if_dirty():
    """有未保存改动则存盘。空会话(只有 system)不存。"""
    # 没改动直接返回:既省 IO,也避免每次重跑脚本都无谓写盘
    if not st.session_state.get("is_dirty", False):
        return
    messages = st.session_state.messages
    # 统计非 system 消息:为 0 说明用户还没真正开口,这种空会话不落盘
    # 否则侧边栏会堆一堆标题全是"新对话"、点开什么都没有的空条目
    if len([m for m in messages if m["role"] != "system"]) == 0:
        return
    filestore.save_session(
        session_id=st.session_state.current_session_id,
        title=st.session_state.title,
        name=st.session_state.persona_name,
        personality=st.session_state.persona_personality,
        messages=messages,
        created_at=st.session_state.get("created_at"),
    )
    st.session_state.is_dirty = False  # 落盘成功,清脏标记


def delete_session(session_id: str):
    """删除指定会话。删的是当前会话则新建一个空的。"""
    # 先删盘上的文件
    filestore.delete_session(session_id)
    # 如果删的正是当前会话,session_state 还指着已不存在的 id,必须重置成空会话
    # 否则界面会停在一个幽灵会话上,下次保存又会把空壳写回去
    if session_id == st.session_state.get("current_session_id"):
        _reset_state(_DEFAULT_NAME, _DEFAULT_PERSONALITY)


def update_persona(name: str, personality: str):
    """改当前会话的人设:更新状态 + 替换 system prompt + 标记 dirty。"""
    # 先把人设字段更新,这样即便 system 重建出问题,人设状态也已是最新的
    st.session_state.persona_name = name
    st.session_state.persona_personality = personality
    # 只就地替换 messages[0] 这条 system,而不是重建整个列表:
    # 既保留已有 user/assistant 历史,又让人设立刻生效,下一轮 LLM 就用新 prompt
    st.session_state.messages[0] = {
        "role": "system",
        "content": build_system_prompt(name, personality),
    }
    st.session_state.is_dirty = True  # 人设变了算改动,需落盘


def append_message(role: str, content: str):
    """追加一条消息(user / assistant),并标记 dirty。"""
    # system 由 _reset_state / update_persona 单独维护,这里只追加对话消息
    st.session_state.messages.append({"role": role, "content": content})
    st.session_state.is_dirty = True  # 有新消息就算脏,等下次重跑时落盘


def get_history_for_llm() -> list[dict]:
    """读取完整对话历史(含 system),用于发给 LLM。"""
    # 直接返回内部列表引用:core 层只读不改,无需拷贝,省一次内存分配
    return st.session_state.messages


def get_display_history() -> list[dict]:
    """读取用于显示的历史(不含 system 那条)。"""
    # 过滤掉 system:界面不该把人设 prompt 当作一条消息渲染给用户看
    return [m for m in st.session_state.messages if m["role"] != "system"]


def maybe_generate_title():
    """如果还没标题且聊够轮数,调 LLM 起标题。只在用户回合后调一次。"""
    # 已有非"新对话"的标题就别再调 LLM:避免每次回合都白白花一次模型调用
    if st.session_state.title != "新对话":
        return
    # 数 user 消息条数作为"聊了几轮"的代理:assistant 条数受流式/中断影响不稳定
    user_turns = sum(1 for m in st.session_state.messages if m["role"] == "user")
    # 聊够 _MIN_TURNS_FOR_TITLE 轮才起标题:太早的话对话内容太少,生成的标题没意义
    if user_turns >= _MIN_TURNS_FOR_TITLE:
        title = generate_title(st.session_state.messages)
        st.session_state.title = title
        st.session_state.is_dirty = True  # 标题变了要落盘,侧边栏下次才会显示新标题
