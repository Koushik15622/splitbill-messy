from functools import wraps

from fastapi.responses import JSONResponse


class GroupNotFound(LookupError):
    pass


class InvalidExpense(ValueError):
    pass


def swallow(fn):
    """Convert expected domain errors only. Let FastAPI handle unexpected failures."""

    @wraps(fn)
    def inner(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except GroupNotFound as exc:
            return JSONResponse(status_code=404, content={"detail": str(exc)})
        except InvalidExpense as exc:
            return JSONResponse(status_code=400, content={"detail": str(exc)})

    return inner
