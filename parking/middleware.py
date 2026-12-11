"""登录拦截中间件 —— 未登录强制跳转 /login/"""
from django.conf import settings
from django.shortcuts import redirect
from django.urls import resolve


# 白名单 URL name 或 path prefix（不登录也能访问）
WHITELIST = [
    '/login/',
    '/captcha/',
    '/static/',
    '/media/',
    '/favicon.ico',
]


class LoginRequiredMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path_info or '/'
        if any(path.startswith(w) for w in WHITELIST):
            return self.get_response(request)

        if request.user.is_authenticated:
            return self.get_response(request)

        # AJAX 请求返回 JSON 错误，不做 302
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            from .utils.response import fail
            return fail('请先登录')

        return redirect(f'{settings.LOGIN_URL}?next={path}')
