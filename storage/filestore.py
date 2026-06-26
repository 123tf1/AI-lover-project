"""
文件存储层 — 每个会话存一个 JSON 文件
输入:会话 id / 标题 / 人设 / 消息列表
输出:会话列表、单个会话内容
内部:用 json + os 读写 sessions/ 目录下的文件,不依赖 Streamlit

存储布局:
  sessions/
  ├── 2026-06-26_12-30-15_a3f2.json   ← 文件名=创建时间+短随机,给人看
  └── ...                            内部 id(UUID)存在文件内容里

每个会话文件格式:
  {"id","title","name","personality","messages","created_at","updated_at"}
"""
import os
import json
import uuid
from datetime import datetime

# sessions/ 目录:__file__ 在 storage/ 下,dirname 两次向上两层到项目根,再拼 sessions
_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "sessions")


def init_store():
    """确保 sessions/ 目录存在(幂等)。"""
    os.makedirs(_DIR, exist_ok=True)


def _filepath(session_id: str, created_at: str) -> str:
    """根据创建时间和 id 生成文件路径:时间戳_短随机.json"""
    # 文件名=创建时间_4位随机:时间给人看一眼即知何时建,4位随机防同秒撞名
    try:
        dt = datetime.fromisoformat(created_at)
        prefix = dt.strftime("%Y-%m-%d_%H-%M-%S")
    except Exception:
        prefix = "unknown"  # created_at 格式异常时兜底,保证文件名仍合法可写
    suffix = uuid.uuid4().hex[:4]
    return os.path.join(_DIR, f"{prefix}_{suffix}.json")


def _read_file(path: str) -> dict:
    # 通用读取:解析 JSON;解析失败抛异常,由调用方决定跳过还是报错
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _atomic_write(path: str, data: dict):
    """原子写:先写临时文件再替换,防止写一半断电损坏。"""
    tmp = path + ".tmp"  # 先写 .tmp 临时文件,此时原文件保持不动
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)  # 原子替换:中途断电时原文件要么是旧的要么是新的,不会半截损坏


def list_sessions() -> list[dict]:
    """列出所有会话,按 updated_at 倒序(最近更新的在前)。

    返回:[{id, title, name, updated_at}, ...]
    """
    init_store()
    result = []
    for fname in os.listdir(_DIR):
        if not fname.endswith(".json"):
            continue
        try:
            data = _read_file(os.path.join(_DIR, fname))
            result.append({
                "id": data["id"],
                "title": data.get("title", "无标题"),
                "name": data.get("name", "?"),
                "updated_at": data.get("updated_at", ""),
            })
        except Exception:
            # 损坏的文件跳过,不影响其他会话
            continue
    result.sort(key=lambda x: x["updated_at"], reverse=True)  # 按 updated_at 倒序,最近更新的排最前
    return result


def load_session(session_id: str) -> dict | None:
    """按 id 加载单个会话。返回 {title,name,personality,messages} 或 None。"""
    init_store()
    # 文件名不含 id(id 在内容里),只能遍历逐个读取、按内容 id 匹配
    for fname in os.listdir(_DIR):
        if not fname.endswith(".json"):
            continue
        path = os.path.join(_DIR, fname)
        try:
            data = _read_file(path)
            if data.get("id") == session_id:
                return {
                    "title": data.get("title", "无标题"),
                    "name": data.get("name", "小知"),
                    "personality": data.get("personality", ""),
                    "messages": data.get("messages", []),
                    "created_at": data.get("created_at", ""),
                }
        except Exception:
            continue
    return None


def save_session(session_id: str, title: str, name: str,
                 personality: str, messages: list, created_at: str = None):
    """保存会话(整段覆盖写)。created_at 为空时取当前时间。"""
    init_store()
    now = datetime.now().isoformat()
    if created_at is None:
        created_at = now

    data = {
        "id": session_id,
        "title": title,
        "name": name,
        "personality": personality,
        "messages": messages,
        "created_at": created_at,
        "updated_at": now,
    }

    # 找已有文件(按 id)→ 原地覆盖;没有 → 用创建时间生成新文件名
    existing_path = _find_path_by_id(session_id)
    path = existing_path or _filepath(session_id, created_at)  # 有则原地覆盖,无则新建,避免同会话产生多个文件
    _atomic_write(path, data)


def delete_session(session_id: str):
    """按 id 删除会话文件。"""
    init_store()
    path = _find_path_by_id(session_id)
    if path and os.path.exists(path):  # 找不到(id 不存在)时静默跳过,不报错
        os.remove(path)


def _find_path_by_id(session_id: str) -> str | None:
    """按 id 在目录里找文件路径(文件名不含 id,所以要遍历)。"""
    for fname in os.listdir(_DIR):
        if not fname.endswith(".json"):
            continue
        path = os.path.join(_DIR, fname)
        try:
            data = _read_file(path)
            if data.get("id") == session_id:
                return path
        except Exception:
            continue  # 损坏文件跳过,继续找下一个
    return None
