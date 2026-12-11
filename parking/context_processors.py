"""模板上下文处理器 —— 站点信息注入全局"""
from django.conf import settings


def site_info(request):
    return {
        'SITE_NAME': '智慧停车管理系统',
        'SITE_VERSION': 'v1.0',
    }
