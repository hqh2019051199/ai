from fastapi import Response
from fastapi.responses import JSONResponse


def success_result(result=None, code=200, message='success'):
    return JSONResponse(
        status_code=code,
        content={
            'code': code,
            'message': message,
            'result': result
        }
    )


def error_result(result=None, code=400, message='error'):
    return JSONResponse(
        status_code=code,
        content={
            'code': code,
            'message': message,
            'result': result
        }
    )


def normal_result(result=None, code=400, message=''):
    return JSONResponse(
        status_code=code,
        content={
            'code': code,
            'message': message,
            'result': result
        }
    )