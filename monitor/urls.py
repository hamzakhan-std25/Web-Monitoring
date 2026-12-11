from django.urls import path
from . import views

urlpatterns = [
    path('signup/', views.signup_view, name='signup'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('ping-all/', views.ping_user_sites, name='ping_user_sites'),
    path('site/<int:pk>/ping/', views.ping_one_site, name='ping_one_site'),
    path('', views.dashboard, name='dashboard'),
]