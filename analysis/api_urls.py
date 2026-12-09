from django.urls import path

from . import views

urlpatterns = [
    path('health/', views.health, name='api-health'),
    path('drugs/', views.api_drugs, name='api-drugs'),
    path('drugs/<str:drug_id>/', views.drug_get, name='api-drug'),
    path('predict/', views.api_predict, name='api-predict'),
    path('multidrug/', views.api_multidrug, name='api-multidrug'),
    path('model-info/', views.api_model_info, name='api-model-info'),
    path('history/', views.history_list, name='api-history'),
    path('history/<int:pk>/', views.history_delete, name='api-history-item'),
]
