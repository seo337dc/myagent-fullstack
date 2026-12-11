"""오류 형식 통일: {"error": {"code", "message"}} (API 명세 3장)."""
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str):
        self.status, self.code, self.message = status, code, message


def error_body(code: str, message: str) -> dict:
    return {"error": {"code": code, "message": message}}


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def _api_error(_: Request, exc: ApiError):
        return JSONResponse(error_body(exc.code, exc.message), status_code=exc.status)

    @app.exception_handler(RequestValidationError)
    async def _validation(_: Request, exc: RequestValidationError):
        first = exc.errors()[0] if exc.errors() else {}
        where = ".".join(str(p) for p in first.get("loc", []))
        return JSONResponse(
            error_body("VALIDATION_ERROR", f"요청 형식이 올바르지 않아요 ({where})."),
            status_code=422,
        )

    @app.exception_handler(Exception)
    async def _unknown(_: Request, exc: Exception):
        return JSONResponse(error_body("INTERNAL_ERROR", "서버 오류가 발생했어요."), status_code=500)
