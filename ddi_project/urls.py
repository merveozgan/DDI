from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('analysis.api_urls')),
    path('accounts/', include('django.contrib.auth.urls')),
    path('', include('analysis.urls')),
    path('', include('core.urls')),
]
