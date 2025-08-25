"""
@File     : proofread.py
@IDE      : PyCharm
@Author   : HuQingHui
@Date     : 2025/7/25 16:59
@Version  : 1.0
@Contact  : 2830790006@qq.com
@Desc     : 
"""

from app.api import router
from app.extensions.Serializers import ProofreadRequest, TokenInfo
from app.extensions.vo import success_result, error_result, normal_result
from app.tools.proofread_tool import TextProofreadingSystem


@router.post("/proofread")
def proofread(request: ProofreadRequest):
    """
    文本智能校对接口
    """
    input_text = request.input_text

    system = TextProofreadingSystem()

    results = system.proofread(input_text)
    print(results)

    return success_result(results)

    
