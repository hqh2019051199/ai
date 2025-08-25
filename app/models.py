from datetime import datetime
from sqlalchemy import (JSON, Boolean, Column, Date, DateTime, Float,
                        ForeignKey, Integer, String, Text, create_engine)

from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class UpFile(Base):
    __tablename__ = 'ocr_files'
    id = Column(String(36), primary_key=True)  # 文件唯一标识，使用UUID格式
    file_name = Column(String(100))
    file_path = Column(String(500))  # 文件路径
    file_size = Column(String(20))
    file_ext = Column(String(10))
    mime_type = Column(String(100))
    create_time = Column(DateTime, default=datetime.now())


class Sensitive_words(Base):
    __tablename__ = 'tb_sensitive_words'
    id = Column(String(36), primary_key=True)  # 文件唯一标识，使用UUID格式
    name = Column(String(100))

    create_time = Column(DateTime, default=datetime.now())
    creator_id = Column(String(36))  # 创建人ID，关联到用户表的ID字段
    creator_name = Column(String(100)) # 反向关系，关联到User模型的sensitive_words属性