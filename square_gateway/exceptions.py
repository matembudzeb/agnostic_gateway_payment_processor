class SquarePaymentError(Exception):
    """Base exception for Square payment errors"""
    pass


class SquareAPIError(SquarePaymentError):
    """Exception raised when Square API returns an error"""
    pass


class SquareTokenError(SquarePaymentError):
    """Exception raised when there are issues with Square tokens"""
    pass


class InvalidSquareTokenError(SquareTokenError):
    """Exception raised when Square token is invalid"""
    pass


class ExpiredSquareTokenError(SquareTokenError):
    """Exception raised when Square token is expired"""
    pass


class MissingSquareTokenError(SquareTokenError):
    """Exception raised when Square token is missing"""
    pass


class SquareCustomerError(SquarePaymentError):
    """Exception raised when there are issues with Square customers"""
    pass


class SquarePaymentDeclinedError(SquarePaymentError):
    """Exception raised when Square payment is declined"""
    pass


class SquareWebhookError(SquarePaymentError):
    """Exception raised when there are issues with Square webhooks"""
    pass