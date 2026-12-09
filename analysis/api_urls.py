from django.urls import path

from . import views

urlpatterns = [
    path('health/', views.health, name='api-health'),
    path('drugs/', views.drug_list, name='api-drugs'),
    path('drugs/<str:drug_id>/', views.drug_get, name='api-drug'),
    path('history/', views.history_list, name='api-history'),
    path('history/<int:pk>/', views.history_delete, name='api-history-item'),
    path('predict/', views.predict, name='api-predict'),
]
