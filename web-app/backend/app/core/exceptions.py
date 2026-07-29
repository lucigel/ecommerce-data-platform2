"""Business-logic exceptions.

Kept in a standalone module (not app.main) so route/service modules can import
them without creating a circular import back to the FastAPI app instance.
"""


class AppError(Exception):
    """Base error for all business logic errors."""

    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code


class NotFoundError(AppError):
    def __init__(self, resource: str, resource_id: str):
        super().__init__(f"{resource} with id {resource_id} not found", 404)


class InsufficientStockError(AppError):
    def __init__(self, product_id: str, requested: int, available: int):
        super().__init__(
            f"Insufficient stock for product {product_id}: "
            f"requested {requested}, available {available}",
            422,
        )


class ConflictError(AppError):
    def __init__(self, message: str):
        super().__init__(message, 409)
