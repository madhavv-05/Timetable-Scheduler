from django.urls import path
from . import views

urlpatterns = [
     path('login/', views.cr_login, name='cr_login'),
    path("cr/dashboard/", views.cr_dashboard, name="cr_dashboard"),
]
