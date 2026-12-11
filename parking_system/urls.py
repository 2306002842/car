"""根 URL"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from parking.views import common

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', common.home_view),  # 根路径重定向到看板
    path('', include('parking.urls')),
    path('captcha/', include('captcha.urls')),  # 验证码
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATICFILES_DIRS[0])
