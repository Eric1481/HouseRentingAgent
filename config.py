"""配置管理"""
import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    """应用配置"""

    # Anthropic API配置
    ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
    ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-3-5-sonnet-20241022")

    # 数据源配置（模拟或真实API）
    DATA_SOURCE_TYPE = os.getenv("DATA_SOURCE_TYPE", "mock")  # mock 或 api
    DATA_SOURCE_BASE_URL = os.getenv("DATA_SOURCE_BASE_URL", "")
    DATA_SOURCE_API_KEY = os.getenv("DATA_SOURCE_API_KEY", "")

    # 决策权重配置
    WEIGHT_PRICE = float(os.getenv("WEIGHT_PRICE", "0.35"))
    WEIGHT_LOCATION = float(os.getenv("WEIGHT_LOCATION", "0.25"))
    WEIGHT_DISCOUNT = float(os.getenv("WEIGHT_DISCOUNT", "0.15"))
    WEIGHT_FACILITY = float(os.getenv("WEIGHT_FACILITY", "0.15"))
    WEIGHT_TRANSPORT = float(os.getenv("WEIGHT_TRANSPORT", "0.10"))

    # 推荐数量
    TOP_N_RECOMMENDATIONS = int(os.getenv("TOP_N_RECOMMENDATIONS", "5"))
