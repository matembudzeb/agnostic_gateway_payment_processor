from abc import ABC, abstractmethod
from typing import Dict, Any

from .models import PaymentGateway


class BasePaymentProcessor(ABC):
    """
    Abstract base class for payment processors.
    """
    
    STATUS_SUCCESSFUL = "Successful"
    STATUS_FAILED = "Failed"
    
    def __init__(self, gateway: 'PaymentGateway'):
        """
        Initialize the payment processor with a gateway instance.
        
        Args:
            gateway (PaymentGateway): The payment gateway model instance
        """
        self.gateway = gateway

    def _map_status_to_standard(self, provider_response: Dict[str, Any]) -> str:
        """
        Map provider-specific status to standardized status.
        Must be implemented by derived classes.
        
        Args:
            provider_response: The raw response from the payment provider
            
        Returns:
            str: Either STATUS_SUCCESSFUL or STATUS_FAILED
        """
        raise NotImplementedError("Payment processor must implement _map_status_to_standard method")

    def _extract_payment_id(self, provider_response: Dict[str, Any]) -> str:
        """
        Extract payment ID from provider response.
        Must be implemented by derived classes.
        
        Args:
            provider_response: The raw response from the payment provider
            
        Returns:
            str: Payment ID from the provider
        """
        raise NotImplementedError("Payment processor must implement _extract_payment_id method")

    def _map_refund_status_to_standard(self, provider_response: Dict[str, Any]) -> str:
        """
        Map provider-specific refund status to standardized status.
        Must be implemented by derived classes.
        
        Args:
            provider_response: The raw response from the payment provider
            
        Returns:
            str: Either STATUS_SUCCESSFUL or STATUS_FAILED
        """
        raise NotImplementedError("Payment processor must implement _map_refund_status_to_standard method")

    def _extract_refund_id(self, provider_response: Dict[str, Any]) -> str:
        """
        Extract refund ID from provider response.
        Must be implemented by derived classes.
        
        Args:
            provider_response: The raw response from the payment provider
            
        Returns:
            str: Refund ID from the provider
        """
        raise NotImplementedError("Payment processor must implement _extract_refund_id method")

    @abstractmethod
    def build_payment_kwargs(self, **context) -> Dict[str, Any]:
        """
        Build provider-specific kwargs for payment processing.
        Must be implemented by derived classes.
        
        Args:
            **context: Context data that might be needed to build kwargs
                      (e.g., user_name, user_email, description, etc.)
            
        Returns:
            Dict[str, Any]: Provider-specific kwargs for payment processing
        """
        raise NotImplementedError("Payment processor must implement _build_payment_kwargs method")

    def _process_payment_raw(self, source_id: str, amount: float, currency: str = "USD", **kwargs) -> Dict[str, Any]:
        """
        Process payment and return raw provider response.
        Must be implemented by derived classes.
        
        Args:
            source_id (str): The payment token/source ID from the payment gateway
            amount (int): The amount to charge in cents
            currency (str, optional): Currency code. Defaults to "USD"
            **kwargs: Additional gateway-specific parameters

        Returns:
            Dict[str, Any]: The raw payment response from the gateway

        Raises:
            PaymentError: If the payment fails for any reason
        """
        raise NotImplementedError("Payment processor must implement _process_payment_raw method")

    def process_payment(self, source_id: str, amount: float, currency: str = "USD", **kwargs) -> Dict[str, Any]:
        """
        Process a payment through the payment gateway.

        Args:
            source_id (str): The payment token/source ID from the payment gateway
            amount (int): The amount to charge in cents
            currency (str, optional): Currency code. Defaults to "USD"
            **kwargs: Additional gateway-specific parameters

        Returns:
            Dict[str, Any]: Standardized payment response with keys:
                - id (str): Payment ID from the provider
                - status (str): Either STATUS_SUCCESSFUL or STATUS_FAILED
                - response_json (Dict[str, Any]): Full raw response from provider

        Raises:
            PaymentError: If the payment fails for any reason
        """
        provider_response = self._process_payment_raw(source_id, amount, currency, **kwargs)
        
        return {
            "id": self._extract_payment_id(provider_response),
            "status": self._map_status_to_standard(provider_response),
            "response_json": provider_response
        }

    def _refund_payment_raw(self, payment_id: str, amount: float, reason: str, **kwargs) -> Dict[str, Any]:
        """
        Process refund and return raw provider response.
        Must be implemented by derived classes.
        
        Args:
            payment_id (str): The ID of the payment to refund
            amount (float): The amount to refund in dollars
            reason (str): Reason for the refund
            **kwargs: Additional gateway-specific parameters

        Returns:
            Dict[str, Any]: The raw refund response from the gateway

        Raises:
            PaymentError: If the refund fails for any reason
        """
        raise NotImplementedError("Payment processor must implement _refund_payment_raw method")

    def refund_payment(self, payment_id: str, amount: float, reason: str, **kwargs) -> Dict[str, Any]:
        """
        Refund a payment through the payment gateway.

        Args:
            payment_id (str): The ID of the payment to refund
            amount (float): The amount to refund in dollars
            reason (str): Reason for the refund
            **kwargs: Additional gateway-specific parameters

        Returns:
            Dict[str, Any]: Standardized refund response with keys:
                - id (str): Refund ID from the provider
                - status (str): Either STATUS_SUCCESSFUL or STATUS_FAILED
                - response_json (Dict[str, Any]): Full raw response from provider

        Raises:
            PaymentError: If the refund fails for any reason
        """
        provider_response = self._refund_payment_raw(payment_id, amount, reason, **kwargs)
        
        return {
            "id": self._extract_refund_id(provider_response),
            "status": self._map_refund_status_to_standard(provider_response),
            "response_json": provider_response
        }
