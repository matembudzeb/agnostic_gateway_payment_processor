from django.db import models

PAYMENT_GATEWAY_CLOVER = 'clover'
PAYMENT_GATEWAY_SQUARE = 'square'


class PaymentGateway(models.Model):
    """
    Model to store customer payment gateways information.
    """
    PAYMENT_GATEWAY_CHOICES = [
        (PAYMENT_GATEWAY_CLOVER, 'Clover'),
        (PAYMENT_GATEWAY_SQUARE, 'Square')
    ]
    is_active = models.BooleanField(default=True, help_text="Is the payment gateway active?")
    provider = models.CharField(max_length=100, choices=PAYMENT_GATEWAY_CHOICES, default=PAYMENT_GATEWAY_CLOVER)
    api_token = models.CharField(blank=True, max_length=255)