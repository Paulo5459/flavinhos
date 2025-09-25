from django.contrib import admin
from django.urls import path, include
from django.conf import settings # Importe a biblioteca settings
from django.conf.urls.static import static # Importe a função static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('reservas.urls')),
    path('contas/', include('django.contrib.auth.urls')),
]

# Esta configuração é essencial para o Django servir arquivos estáticos em modo de desenvolvimento
if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)