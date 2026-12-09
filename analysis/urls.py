from django.urls import path

from . import views

app_name = 'analysis'

urlpatterns = [
    path('drugs/', views.drugs, name='drugs'),
    path('drugs/<str:drug_id>/', views.drug_detail, name='drug_detail'),
    path('analysis/', views.analysis_page, name='analysis'),
    path('results/', views.results, name='results'),
    path('history/', views.history, name='history'),
]
