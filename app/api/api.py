"""
@File     : proofread.py
@IDE      : PyCharm
@Author   : HuQingHui
@Date     : 2025/7/29 16:59
@Version  : 1.0
@Contact  : 2830790006@qq.com
@Desc     : 
"""
from fastapi import (BackgroundTasks, Depends, File, Form, HTTPException,
                     UploadFile)
import shutil
from sqlalchemy.ext.asyncio import AsyncSession
from pathlib import Path
import subprocess
from sqlalchemy import select
from app.api import router
import os
from app.extensions.Serializers import NormalRequest, TokenInfo
from app.extensions.vo import success_result, error_result, normal_result
from langchain_community.document_loaders import TextLoader, PyPDFLoader, Docx2txtLoader, UnstructuredWordDocumentLoader, UnstructuredExcelLoader, UnstructuredMarkdownLoader, UnstructuredPowerPointLoader
from app.document_loader.pdf_loader import RapidOCRPDFLoader, get_ocr
from app.tools.filter import tone_filter, typos_correct, sensitive_filter
from app.tools.ocr import ocr_tool
from config import settings
from dependencies import get_app_db as get_db
from app.models import UpFile, Sensitive_words

from uuid import uuid4
from datetime import datetime, timedelta
from app.tools.ocr import cv2_imread



@router.post("/tone_word_filtering")
async def tone_word_filter(request: NormalRequest):
    """
        语气词过滤接口
    """
    input_text = request.input_text

    results = tone_filter(input_text)

    return success_result(results)


@router.post("/correction_typos")
async def correction_typos(request: NormalRequest):
    """
        错别字纠正接口
    """
    input_text = request.input_text

    results = typos_correct(input_text)

    return success_result(results)


@router.post("/sensitive_filtering")
async def sensitive_filtering(
    request: NormalRequest,
    db: AsyncSession = Depends(get_db)
):
    """
        敏感词过滤接口
    """
    input_text = request.input_text

    # 数据库中查询所有的敏感词
    res = await db.execute(select(Sensitive_words))
    rows = res.scalars().all()
    ## 组装敏感词列表
    sensitive_words = [sensitive_word.name for sensitive_word in rows]

    if not len(sensitive_words):
        return error_result(message='敏感词库为空, 请添加敏感词')

    results = sensitive_filter(input_text, sensitive_words)

    return success_result(results)

    
@router.post("/ocr")
async def ocr(
    file: UploadFile = File(None),
    db: AsyncSession = Depends(get_db)
):
    """
        ocr接口
    """
    ext = os.path.splitext(file.filename)[1].lower()
    file_size = file.size  # 获取文件大小(字节)

    # 动态判断文件大小单位
    if file_size >= 1024 * 1024:  # 大于等于1MB
        file_size_str = f"{round(file_size / (1024 * 1024), 2)}MB"
    else:  # 小于1MB
        file_size_str = f"{round(file_size / 1024, 2)}KB"

    if file_size >= 100*1024*1024:
        return {'code': 400, 'msg': '单个文件大小超过限制(100MB), 请调整后重试'}
    if ext not in ['.txt', '.docx', '.doc', '.xlsx', '.xls', '.json', '.csv', '.pdf', '.md', '.markdown', '.pptx', '.png', '.jpg', '.svg', '.jpeg', '.ppt']:
        return {'code': 400, 'msg': f'文件类型暂不支持: {ext}'}

    # 确保上传目录存在
    os.makedirs(settings.UPLOAD_DIRECTORY, exist_ok=True)
    
    # 使用原始文件名构建文件路径
    file_path = os.path.join(settings.UPLOAD_DIRECTORY, file.filename)
    
    # 保存文件到指定路径
    with open(file_path, "wb") as buffer:
        # 将文件指针重置到开始位置
        await file.seek(0)
        shutil.copyfileobj(file.file, buffer)


    print('------------------- 处理文件解析 -------------------')
    mime_type = file.content_type
    print('mime_type', mime_type)
    temp_docx = None
    token_count = 0
    
    try:
        # 根据文件类型选择合适的加载器
        if mime_type == 'text/plain':
            try:
                loader = TextLoader(file_path, encoding='utf-8')
            except Exception as e:
                print(f"Text token calculation error: {str(e)}")
                loader = TextLoader(file_path, encoding='utf-8')

        elif mime_type == 'application/pdf':
            # loader = RapidOCRPDFLoader(file_path)
            loader = PyPDFLoader(file_path)

        elif mime_type == 'application/vnd.openxmlformats-officedocument.wordprocessingml.document':
            loader = Docx2txtLoader(file_path)

        elif mime_type == 'application/msword':
            # 创建临时文件路径
            temp_docx = str(Path(file_path).with_suffix('.docx'))
            try:
                # 调用 LibreOffice 将 .doc 转换为 .docx
                # command = ["soffice", "--headless", "--convert-to", "docx", file_path, "--outdir", str(Path(file_path).parent)]
                command = ["libreoffice25.2", "--headless", "--convert-to", "docx", file_path, "--outdir", str(Path(file_path).parent)]
                subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
                # 验证文件是否存在
                if not Path(temp_docx).exists():
                    return {"code": 400, "msg": '文件解析异常, 请检查文件'}

                loader = Docx2txtLoader(temp_docx)
            except subprocess.CalledProcessError as e:
                print(f"LibreOffice conversion failed: {str(e)}")
                # 如果转换失败，尝试使用UnstructuredWordDocumentLoader
                loader = UnstructuredWordDocumentLoader(file_path)
            except Exception as e:
                print(f"UnstructuredWordDocumentLoader failed: {str(e)}")
                # 如果所有方法都失败，返回错误
                return {"code": 400, "msg": '文件解析异常, 请检查文件'}

        elif mime_type in ['image/jpeg', 'image/png']:
            print('处理图片文件')
            try:
                # 进行OCR识别
                # import easyocr
                # reader = easyocr.Reader(['ch_sim', 'en'])

                # img = cv2_imread(file_path)

                # # 识别
                # texts = reader.readtext(img)
                # result = ''.join([item[1] for item in texts])

                # print('识别信息::::::::::::::::')
                # print(result)
                ocr = get_ocr()
                result, _ = ocr(file_path)
                result = "".join([text for _, text, _ in result])
                print('识别信息::::::::::::::::')
                print(result)

                # 处理OCR结果
                file_obj = UpFile(
                    id=str(uuid4()), 
                    file_name=file.filename,
                    file_path=file_path,
                    file_size=file_size_str,
                    mime_type=file.content_type, 
                    file_ext=ext.replace('.', ''),
                    create_time=datetime.now()
                )
                db.add(file_obj)
                await db.commit()
                
                return {
                    "code": 200, 
                    "msg": "ok", 
                    "data": {
                        'file_id': file_obj.id,
                        'file_name': file_obj.file_name,
                        'file_size': file_size_str,
                        'file_ext': ext,
                        'content': result
                    }
                }
            except Exception as e:
                print(f"Image processing error: {str(e)}")
                return {"code": 400, "msg": '图片处理失败'}
        else:
            # 对于其他类型文件，尝试作为文本处理
            loader = TextLoader(file_path, encoding="utf-8")
        
        # 如果不是图片文件，继续处理
        if mime_type not in ['image/jpeg', 'image/png']:
            if mime_type == 'application/pdf':
                # 使用异步方式加载PDF
                loader = RapidOCRPDFLoader(file_path=file_path)
                documents = await loader._get_elements_async()
            else:
                documents = loader.load()
                
            if temp_docx and Path(temp_docx).exists():
                Path(temp_docx).unlink()


            print('------------------- 完成 -------------------')
        
            file_obj = UpFile(
                id=str(uuid4()), 
                file_name=file.filename,
                file_path=file_path,
                file_size=file_size_str,
                mime_type=file.content_type, 
                file_ext=ext.replace('.', ''),
                create_time=datetime.now()
            )
            db.add(file_obj)
            await db.commit()
            
            return {
                "code": 200, 
                "msg": "ok", 
                "data": {
                    'file_id': file_obj.id,
                    'file_name': file_obj.file_name,
                    'file_size': file_size_str,
                    'file_ext': ext,
                    'content': documents, 
                    'mome': None
                }
            }
    except Exception as e:
        # 确保临时文件被删除
        if temp_docx and Path(temp_docx).exists():
            Path(temp_docx).unlink()
        raise e