from typing import TypeVar

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel

T = TypeVar("T")


class ApiResponse[T](BaseModel):
    """全局统一接口响应格式。"""

    code: int = 0
    message: str = "ok"
    data: T | None = None


class ApiException(Exception):
    """业务层可控异常，用于返回明确的错误码和中文提示。"""

    def __init__(self, message: str, code: int = 4000, status_code: int = 400) -> None:
        self.message = message
        self.code = code
        self.status_code = status_code
        super().__init__(message)


def ok[T](data: T | None = None, message: str = "ok") -> ApiResponse[T]:
    """构造成功响应体。"""
    return ApiResponse(code=0, message=message, data=data)


async def api_exception_handler(_request: Request, exc: ApiException) -> JSONResponse:
    """捕获业务异常并转为统一 JSON 响应。"""
    return JSONResponse(
        status_code=exc.status_code,
        content={"code": exc.code, "message": exc.message, "data": None},
    )


async def validation_exception_handler(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    """捕获 Pydantic 参数校验异常，避免暴露内部堆栈细节。"""
    errors = [f"{'.'.join(str(loc) for loc in err['loc'])}: {err['msg']}" for err in exc.errors()]
    return JSONResponse(
        status_code=422,
        content={"code": 4220, "message": f"参数校验失败: {'; '.join(errors)}", "data": None},
    )
