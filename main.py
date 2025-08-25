import os

from fastapi import FastAPI, HTTPException, Request, exception_handlers
from fastapi.responses import JSONResponse
from starlette.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware
from starlette.staticfiles import StaticFiles

from app.api import router


# 创建 FastAPI 应用
app = FastAPI(title="AI_Proofread",
              description="AI_Proofread",
              version="1.0.0",
              docs_url=None,
              redoc_url=None)

from fastapi.openapi.docs import (get_redoc_html, get_swagger_ui_html,
                                  get_swagger_ui_oauth2_redirect_html)


static_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")

app.mount("/static", StaticFiles(directory=static_dir), name="static")


# 添加异常处理器以处理重定向
@app.exception_handler(HTTPException)
async def custom_http_exception_handler(request: Request, exc: HTTPException):
    print('进入异常:::::::::', exc.status_code)
    if exc.status_code == 400:
        return JSONResponse(status_code=400,
                            content={
                                'code': exc.status_code,
                                'msg': 'error',
                                'data': exc.detail
                            })

    # 其他异常由默认处理器处理
    return await exception_handlers.http_exception_handler(request, exc)


@app.get("/docs", include_in_schema=False)
async def custom_swagger_ui_html():
    return get_swagger_ui_html(
        openapi_url=app.openapi_url,
        title=app.title + " - Swagger UI",
        oauth2_redirect_url=app.swagger_ui_oauth2_redirect_url,
        swagger_js_url="/static/swagger-ui-bundle.js",
        swagger_css_url="/static/swagger-ui.css",
    )


@app.get(app.swagger_ui_oauth2_redirect_url, include_in_schema=False)
async def swagger_ui_redirect():
    return get_swagger_ui_oauth2_redirect_html()


@app.get("/redoc", include_in_schema=False)
async def custom_redoc_html():
    return get_redoc_html(
        openapi_url=app.openapi_url,
        title=app.title + " - ReDoc",
        redoc_js_url="/static/redoc.standalone.js",
    )


# 添加路由
app.include_router(router)
# app.include_router(agent_router, prefix='/document-review')
# app.include_router(resource_qa_router, prefix='/resource_qa')



# app.add_middleware(
#     SessionMiddleware,
#     secret_key="ReAi",  # 用于加密会话的密钥
#     session_cookie="reai_cookie"  # 会话 cookie 的名称
# )

# 设置 CORS 中间件
origins = [
    "http://reai.retec.cn:8006",
    "http://localhost:8006",
    "http://localhost:8002",
    "http://reai.retec.cn:8006",
]

# 配置 CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001, reload=False, log_level="info")
