class PaymentError(Exception):
    """Base exception for payment processing errors"""
    pass


class PaymentGatewayNotFoundError(Exception):
    """Exception raised when a payment gateway is not found"""
    pass

class PaymentGatewayConfigurationError(Exception):
    """Exception raised for configuration errors in payment gateways"""
    pass

class RefundPaymentGatewayError(Exception):
    """Exception raised when a refund operation fails in the payment gateway"""
    pass