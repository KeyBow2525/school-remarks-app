from django.urls import path
from . import views

app_name = 'attendance'

urlpatterns = [
    path('', views.upload_file, name='list'),
    path('edit/<int:number>/', views.edit_remarks, name='edit'),
    path('download/', views.download_xlsx, name='download'),
]
