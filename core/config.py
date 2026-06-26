"""
配置模块 — 从 .env 读取 API 配置
输入:.env 文件(项目根目录)
输出:API_BASE_URL / API_KEY / MODEL_NAME 三个常量
"""
import os
from dotenv import load_dotenv

# 加载项目根目录的 .env
load_dotenv()

# OpenAI 兼容接口:GLM 5.2 / OneAPI / NewAPI / DeepSeek 等都走这一套
API_BASE_URL = os.getenv("API_BASE_URL", "https://open.bigmodel.cn/api/paas/v4")
# 必须在 .env 配置;留空时调用会鉴权失败,用空串默认值逼用户去填 .env
API_KEY = os.getenv("API_KEY", "")
# 默认 GLM 5.2;想换模型只改 .env 这一行,代码不用动
MODEL_NAME = os.getenv("MODEL_NAME", "glm-5.2")
