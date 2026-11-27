from django.urls import path

from . import views

urlpatterns = [
    path('health/', views.health, name='api-health'),
    path('drugs/', views.api_drugs, name='api-drugs'),
    path('predict/', views.api_predict, name='api-predict'),
    path('model-info/', views.api_model_info, name='api-model-info'),
]
