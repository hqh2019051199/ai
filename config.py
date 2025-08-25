import logging

from openai import AsyncOpenAI, OpenAI
from pydantic_settings import BaseSettings
from urllib.parse import quote_plus


# 配置日志记录器
logging.basicConfig(
    level=logging.INFO,  # 设置日志级别
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",  # 日志格式
    handlers=[
        logging.FileHandler("app.log", encoding='utf-8'),  # 将日志写入文件，指定UTF-8编码
        logging.StreamHandler(),  # 将日志输出到控制台
    ],
)

# 获取日志记录器
logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    # DATABASE_URL: str = "mysql+aiomysql://root:123456789@localhost/ReAi2"
    password: str = quote_plus("kxzh1106@.6011")
    DATABASE_URL: str = f"mysql+aiomysql://root:{password}@localhost/bulletin"

    Qwen3_API_KEY: str = "sk-cb84d225dfe6424c9c34bcf39b28a6f3"

    Qwen3_API_URL: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"

    UPLOAD_DIRECTORY: str = "uploads"  # 上传文件的目录




# 禁用 sqlalchemy.engine.Engine 的日志输出
logging.getLogger('sqlalchemy.engine').setLevel(logging.WARNING)

settings = Settings()


def create_client_qw() -> AsyncOpenAI:
    """创建一个新的AsyncOpenAI客户端实例
    qwen 百炼模型 model_name: qwen3-235b-a22b
    每次调用都会返回一个新的客户端实例，以避免并发访问问题
    """
    # 开发使用百炼模型
    return AsyncOpenAI(api_key=settings.Qwen3_API_KEY,
                        base_url=settings.Qwen3_API_URL)


def create_sync_client_qw() -> OpenAI:
    """创建一个新的同步OpenAI客户端实例
    
    此函数返回的是同步客户端，适用于多进程环境和需要避免asyncio嵌套的场景
    """
    return OpenAI(api_key=settings.Qwen3_API_KEY,
                  base_url=settings.Qwen3_API_URL)

