import uuid
import hashlib
import hmac
import logging
from decimal import Decimal, ROUND_HALF_UP
from django.conf import settings
from django.urls import reverse
import jwt
from django.db import transaction, IntegrityError



def save_unique_reference(session=None, invoice=None, payout=None, max_retries=3):
    """Save session or invoice with retry on transaction_reference collision."""
    for attempt in range(max_retries):
        
        # 👇 transaction.atomic() inside the loop is perfect
        with transaction.atomic():
            try:
                if session:
                    session.transaction_reference = generate_transaction_reference(session.session_id)
                    session.save(update_fields=['transaction_reference'])
                    return session
                elif invoice:
                    invoice.transaction_ref = generate_transaction_reference(invoice.invoice_id)
                    invoice.save(update_fields=['transaction_ref'])
                    return invoice
                elif payout:
                    payout.reference = generate_transaction_reference(payout.payout_pid)
                    payout.save(update_fields=['reference'])
                    return payout
            except IntegrityError:
                if attempt == max_retries - 1:
                    raise
                continue
                
    return session or invoice or payout # 👈 Safe fallback return



def generate_transaction_reference(id_val):
    """
    Generate a unique, idempotent transaction reference.
    Format: FORK-ses_...-uuid or INV_...-uuid
    """
    if not id_val:
        return None
        
    unique_suffix = uuid.uuid4().hex[:12]
    clean_id = str(id_val).lower()

    if clean_id.startswith('ses'):
        return f"FORK-{clean_id}-{unique_suffix}"
    elif clean_id.startswith('inv_'):
        return f"{clean_id}-{unique_suffix}".upper()
    elif clean_id.startswith('payout_'):
        return f"{settings.SQUAD_MERCHANT_ID}-{clean_id}-{unique_suffix}".upper()
    else:
        # Fallback just in case
        return f"REF-{clean_id}-{unique_suffix}".upper()



import math


def calculate_payment_amounts(subtotal, service_mode, restaurant):
    delivery_fee = Decimal(str(restaurant.delivery_fee)) if restaurant.delivery_fee else Decimal('0.00')

    # 1. Calculate VAT and round to 2 decimal places (standard financial rounding)
    vat = (subtotal * Decimal('0.075')).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

    # 2. Grand Total (keep as exact Decimal)
    if service_mode == 'delivery':
        grand_total = subtotal + delivery_fee
    else:
        grand_total = subtotal + vat

    # 3. Transfer Fee: 0.25% of grand total, capped at ₦1,000
    transfer_fee_raw = grand_total * Decimal('0.0025')
    transfer_fee = math.ceil(min(transfer_fee_raw, Decimal('1000.00')))  # Ceil to whole number first
    transfer_total = grand_total + Decimal(transfer_fee)
    
    # 4. Card Fee: 1.5%
    card_fee_raw = grand_total * Decimal('0.015')
    card_fee = math.ceil(card_fee_raw)  # Ceil to whole number first
    card_total = grand_total + Decimal(card_fee)
    
    return {
        'total_price': subtotal,
        'vat': vat,
        'grand_total': grand_total,
        'transfer_fee': transfer_fee,        # e.g., 19 (whole Naira)
        'transfer_total': math.ceil(transfer_total),  # 7544
        'card_fee': card_fee,                # e.g., 113 (whole Naira)
        'card_total': math.ceil(card_total), # 7638
    }

def pos_payment_amounts(subtotal):
    vat = subtotal * Decimal('0.075')
    vat_rounded = vat.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    pos_total_raw = subtotal + vat_rounded
    pos_total = Decimal(str(math.ceil(float(pos_total_raw))))
    
    return {
        'vat': vat_rounded,
        'pos_total': pos_total,
    }


logger = logging.getLogger(__name__)

def verify_vpay_webhook(request):
    """
    Verify the VPay webhook using Option 1: Secret Key Authentication.
    
    VPay sends a JWT token in the x-payload-auth header.
    The JWT payload contains {secret: your_secret_key}.
    We decode and verify the secret matches our configured key.
    """
    token = request.headers.get('x-payload-auth')
    
    if not token:
        logger.warning("Webhook received without x-payload-auth header")
        return False
    
    try:
        # Decode the JWT without verification first to extract the secret
        # VPay's JWT contains {secret: your_secret_key} as payload
        decoded = jwt.decode(token, options={"verify_signature": False})
        webhook_secret = decoded.get('secret')
        
        if not webhook_secret:
            logger.warning("Webhook JWT does not contain secret")
            return False
        
        # Verify the secret matches our configured key
        if webhook_secret != settings.VPAY_WEBHOOK_SECRET:
            logger.warning("Webhook secret does not match configured key")
            return False
        
        return True
        
    except jwt.DecodeError as e:
        logger.error(f"Failed to decode JWT: {e}")
        return False
    except Exception as e:
        logger.error(f"Webhook verification error: {e}")
        return False
    

