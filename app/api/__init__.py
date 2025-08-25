from fastapi import APIRouter, Request, Depends, HTTPException, UploadFile, File
import asyncio

# 初始化全局变量
router = APIRouter(tags=["文本智能校对"])


# 导入路由模块
from app.api import proofread
from app.api import api