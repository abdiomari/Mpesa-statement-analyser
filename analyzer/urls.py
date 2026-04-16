from django.urls import path
from .views import *

urlpatterns = [
    path("upload/", upload_statement, name="upload_statement"),
    path("dashboard/", dashboard, name="dashboard"),
    path("accounts/register/", register, name="register"),
    path("accounts/delete/", delete_account, name="delete_account"),
]
