import easyocr
import cv2
import numpy as np


def cv2_imread(file_path):
    """解决 cv2.imread 不支持中文路径的问题"""
    return cv2.imdecode(np.fromfile(file_path, dtype=np.uint8), cv2.IMREAD_COLOR)

def ocr_tool():
    # 进行OCR识别
    import easyocr
    reader = easyocr.Reader(['ch_sim', 'en'])
    texts = reader.readtext(file_path)
    # 提取文本
    result = ''.join([item[1] for item in texts])
    print('识别信息::::::::::::::::')
    print(result)
    # 处理OCR结果
    if result:
        mome = None
    else:
        mome = '未提取到文字'
    return mome