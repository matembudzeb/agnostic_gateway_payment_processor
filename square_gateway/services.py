import logging
import requests
import uuid

from typing import Dict, Any, TYPE_CHECKING
from django.conf import settings
from ..payment_processor import BasePaymentProcessor
from ..exceptions import PaymentError
from .. models import PaymentGateway


logger = logging.getLogger(__name__)


class SquarePaymentProcessor(BasePaymentProcessor):
    def __init__(self, gateway: 'PaymentGateway'):
        super().__init__(gateway)
        self.base_url = settings.SQUARE_API_BASE_URL
        self.headers = {
            "Square-Version": "2025-07-16",
            "Authorization": f"Bearer {settings.SQUARE_ACCESS_TOKEN}",
            "Content-Type": "application/json"
        }

    def _process_payment_raw(self, source_id: str, amount: float, currency: str = "USD", **kwargs) -> Dict[str, Any]:
        """
        Process a payment using Square API and return raw response.

        Args:
            source_id (str): The payment token/source ID from Square.js
            amount (int): The amount to charge in cents
            currency (str, optional): Currency code. Defaults to "USD"
            **kwargs: Additional parameters (e.g., idempotency_key)

        Returns:
            Dict[str, Any]: The raw payment response from Square API

        Raises:
            PaymentError: If the payment fails for any reason
        """
        try:
            endpoint = f"{self.base_url}/payments"
            # Amount should be in cents so convert the decimal into float and multiply by 100
            # https://developer.squareup.com/reference/square/payments-api/createpayment#request__property-amount_money
            amount = int(float(amount) * 100)
            payload = {
                "source_id": source_id,
                "amount_money": {
                    "amount": amount,
                    "currency": currency
                },
                "idempotency_key": kwargs.get('idempotency_key', uuid.uuid4().hex)
            }

            response = requests.post(
                endpoint,
                headers=self.headers,
                json=payload
            )

            response.raise_for_status()
            return response.json()

        except requests.exceptions.RequestException as e:
            error_message = "Payment failed"
            if hasattr(e.response, 'json'):
                try:
                    error_data = e.response.json()
                    error_code = error_data.get('errors', [{}])[0].get('code', error_message)
                    error_details = error_data.get('errors', [{}])[0].get('detail', '')
                    error_message = f"{error_code}: {error_details}" if error_details else error_code
                    logger.error(f"Square refund detailed error message: {error_message}")
                except (ValueError, KeyError, IndexError):
                    pass
            raise PaymentError(error_message) from e
        except Exception as e:
            logger.error(f"Unexpected error during Square payment processing: {str(e)}", exc_info=True)
            raise Exception(f"Unexpected error during payment processing: {str(e)}") from e

    def _map_status_to_standard(self, provider_response: Dict[str, Any]) -> str:
        """
        Map Square status to standardized status.
        
        Args:
            provider_response: The raw response from Square
            
        Returns:
            str: Either STATUS_SUCCESSFUL or STATUS_FAILED
        """
        # Square returns 'COMPLETED' for successful payments
        payment = provider_response.get('payment', {})
        status = payment.get('status', '').upper()
        return self.STATUS_SUCCESSFUL if status == 'COMPLETED' else self.STATUS_FAILED

    def _extract_payment_id(self, provider_response: Dict[str, Any]) -> str:
        """
        Extract payment ID from Square response.
        
        Args:
            provider_response: The raw response from Square
            
        Returns:
            str: Payment ID from Square
        """
        payment = provider_response.get('payment', {})
        return payment.get('id', '')

    def build_payment_kwargs(self, **context) -> Dict[str, Any]:
        """
        Build Square-specific kwargs for payment processing.
        
        Args:
            **context: Context data including:
                - idempotency_key: Custom idempotency key (optional)
                - location_id: Square location ID (optional)
                - note: Payment note (optional)
                -buyer_email_address: User email for receipt (optional)
                
        Returns:
            Dict[str, Any]: Square-specific kwargs
        """
        kwargs = {}
        
        # Add custom idempotency key if provided
        idempotency_key = context.get('idempotency_key')
        if idempotency_key:
            kwargs['idempotency_key'] = idempotency_key

        # Add note if provided
        note = context.get('description', None)
        if note:
            kwargs['note'] = note

        # System defined ID to associate with the payment.
        teelogix_reference = context.get('teelogix_reference', None)
        if teelogix_reference:
            kwargs['reference_id'] = teelogix_reference

        # User email for receipt
        user_email = context.get('user_email', None)

        if user_email:
            kwargs['buyer_email_address'] = user_email
        return kwargs

    def _map_refund_status_to_standard(self, provider_response: Dict[str, Any]) -> str:
        """
        Map Square refund status to standardized status.
        
        Args:
            provider_response: The raw response from Square
            
        Returns:
            str: Either STATUS_SUCCESSFUL or STATUS_FAILED
        """
        refund = provider_response.get('refund', {})
        # Square returns 'COMPLETED' for successful refunds, PENDING - Awaiting approval.
        # COMPLETED - Successfully completed.
        # REJECTED - The refund was rejected.
        # FAILED - An error occurred.
        # PENDING - Square is processing the refund. Square is getting funds from the seller's Square
        # account or is in the process of moving funds back to the buyer's payment card.
        # Most refunds are completed within a few hours. For card and bank transfer payments, the maximum PENDING
        # time is 14 days. A seller should contact Square Support if a refund is PENDING beyond 14 days.
        # https://developer.squareup.com/docs/payments-api/refund-payments#get-the-status-of-a-refund
        status = refund.get('status', '').upper()
        return self.STATUS_SUCCESSFUL if status == 'COMPLETED' or status == 'PENDING' else self.STATUS_FAILED

    def _extract_refund_id(self, provider_response: Dict[str, Any]) -> str:
        """
        Extract refund ID from Square response.
        
        Args:
            provider_response: The raw response from Square
            
        Returns:
            str: Refund ID from Square
        """
        refund = provider_response.get('refund', {})
        return refund.get('id', '')

    def _refund_payment_raw(self, payment_id: str, amount: float, reason: str, **kwargs) -> Dict[str, Any]:
        """
        Process refund through Square API and return raw response.

        Args:
            payment_id (str): The ID of the payment to refund
            amount (float): The amount to refund in dollars
            reason (str): Reason for refund
            **kwargs: Additional parameters (e.g., idempotency_key)

        Returns:
            Dict[str, Any]: The raw refund response from Square API

        Raises:
            PaymentError: If the refund fails for any reason
        """
        try:
            # Square Refunds API documentation:
            # https://developer.squareup.com/docs/payments-api/refund-payments#requirements-and-limitations
            # The ability to process a refund has the following limitations:
            # There is a limit of 20 refunds per payment ID.
            # The Refunds API cannot refund payments whose original payment date is more than 1 year ago.
            # You cannot refund more than what was originally collected.
            # You can only refund payments with the status of COMPLETED.
            # For a card payment, you cannot refund an APPROVED payment;
            # however, you can cancel an APPROVED card payment.
            # When you perform an unlinked refund or a cross-method refund to a Square gift card,
            # Square's enforced compliance limits for gift card activities still apply for digital/physical gift cards.
            endpoint = f"{self.base_url}/refunds"
            # Convert dollars to cents for Square API
            amount_cents = int(amount * 100)

            payload = {
                "payment_id": payment_id,
                "idempotency_key": kwargs.get('idempotency_key', uuid.uuid4().hex),
                "amount_money": {
                    "amount": amount_cents,
                    "currency": "USD"
                },
                "reason": reason
            }

            response = requests.post(
                endpoint,
                headers=self.headers,
                json=payload
            )

            response.raise_for_status()
            return response.json()

        except requests.exceptions.RequestException as e:
            logger.error(f"Square refund failed: {str(e)}", exc_info=True)
            error_message = "Refund failed"
            if hasattr(e.response, 'json'):
                try:
                    error_data = e.response.json()
                    error_code = error_data.get('errors', [{}])[0].get('code', error_message)
                    error_details = error_data.get('errors', [{}])[0].get('detail', '')
                    error_message = f"{error_code}: {error_details}" if error_details else error_code
                    logger.error(f"Square refund detailed error message: {error_message}")
                except (ValueError, KeyError, IndexError):
                    pass
            raise PaymentError(error_message) from e
        except Exception as e:
            logger.error(f"Unexpected error during Square refund payment processing: {str(e)}", exc_info=True)
            raise Exception(f"Unexpected error during refund processing: {str(e)}") from e
