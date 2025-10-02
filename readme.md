## Provider agnostic payment processor
- Base Payment Processor class implemented using the strategy pattern which allows more specific payment gateway providers to be added without changing the checkout class.
- This implementation assumes that only one payment provider is active at a time, but it can be extended to support multiple providers if needed.
- Included is a sample squareup.com payment processor implementation

### Sample Usage
- the factory class is used to create the appropriate processor based on the configured providers in the database
- Use the factory to create the appropriate processor
- Build provider-specific kwargs using the processor's method 
- Process the payment and get standardized response and handle the result

```
                from payment_processors import PaymentProcessorFactory
                
                processor = PaymentProcessorFactory.create_processor()
                payment_kwargs = processor.build_payment_kwargs(
                    user_name=name,
                    user_email=request.user.email,
                    description=f"Payment by {name}",
                )
                payment_result = processor.process_payment(
                    source_id=source,
                    amount=cart_amount,
                    currency='USD',
                    **payment_kwargs
                )
                payment_id = payment_result.get('id')
                payment_status = payment_result.get('status')
                raw_response = payment_result.get('response_json', {})
```