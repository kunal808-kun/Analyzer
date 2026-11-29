from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('history/', views.analysis_history, name='analysis_history'),
    path('history/<int:record_id>/', views.analysis_detail, name='analysis_detail'),
    path('history/<int:record_id>/delete/', views.delete_analysis, name='delete_analysis'),
    path('history/<int:record_id>/export/', views.export_analysis_pdf, name='export_analysis_pdf'),
]