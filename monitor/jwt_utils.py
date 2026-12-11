import jwt
from datetime import datetime, timedelta, timezone
from django.conf import settings

JWT_ALGORITHM = 'HS256'
JWT_EXPIRATION_DAYS = 7


def create_jwt_token(customer_id):
    payload = {
        'customer_id': customer_id,
        'exp': datetime.now(timezone.utc) + timedelta(days=JWT_EXPIRATION_DAYS),
        'iat': datetime.now(timezone.utc),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=JWT_ALGORITHM)


def decode_jwt_token(token):
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[JWT_ALGORITHM])
        return payload.get('customer_id')
    except (jwt.ExpiredSignatureError, jwt.InvalidTokenError):
        return None
