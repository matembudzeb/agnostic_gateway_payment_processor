from typing import Optional

from .models import PaymentGateway, PAYMENT_GATEWAY_CLOVER, PAYMENT_GATEWAY_SQUARE
from .exceptions import PaymentGatewayNotFoundError, PaymentGatewayConfigurationError
from .payment_processor import BasePaymentProcessor
from .clover_gateway.services import CloverPaymentProcessor
from .square_gateway.services import SquarePaymentProcessor


class PaymentProcessorFactory:
    """Factory class for creating payment processor instances based on the gateway provider"""

    _processor_map = {
        PAYMENT_GATEWAY_CLOVER: CloverPaymentProcessor,
        PAYMENT_GATEWAY_SQUARE: SquarePaymentProcessor
    }

    @classmethod
    def create_processor(cls, gateway: Optional[PaymentGateway] = None) -> BasePaymentProcessor:
        """
        Create a payment processor instance based on the gateway provider.
        If no gateway is provided, uses the default active gateway.

        Args:
            gateway (Optional[PaymentGateway]): The payment gateway configuration

        Returns:
            BasePaymentProcessor: An instance of the appropriate payment processor

        Raises:
            PaymentGatewayNotFoundError: If no active payment gateway is found
            PaymentGatewayConfigurationError: If the payment gateway provider is not supported
        """
        if gateway is None:
            gateway = PaymentGateway.objects.filter(is_active=True).first()
            if gateway is None:
                raise PaymentGatewayNotFoundError("No active payment gateway found")

        processor_class = cls._processor_map.get(gateway.provider, None)
        if processor_class is None:
            raise PaymentGatewayConfigurationError(f"Unsupported payment gateway provider: {gateway.provider}")

        # Initialize processor with the PaymentGateway instance
        return processor_class(gateway)
