from functools import wraps
from django.shortcuts import redirect
from .models import Customer
from .jwt_utils import decode_jwt_token


def customer_login_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        token = request.COOKIES.get('access_token')
        customer_id = decode_jwt_token(token) if token else None

        if not customer_id:
            return redirect('login')

        customer = Customer.objects.filter(id=customer_id, is_active=True).first()
        if not customer:
            response = redirect('login')
            response.delete_cookie('access_token')
            return response

        request.customer = customer
        return view_func(request, *args, **kwargs)

    return wrapper
