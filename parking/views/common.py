"""登录 / 注销 / 验证码 —— 公共视图"""
import uuid
import io
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.utils import timezone
from captcha.models import CaptchaStore
from captcha.helpers import captcha_image_url, captcha_audio_url
from captcha.conf import settings as captcha_settings
from parking.utils.response import success, fail
from parking.utils.log_util import log as write_log


def _new_captcha():
    """生成一个新的验证码，返回 CaptchaStore 对象"""
    CaptchaStore.remove_expired()
    return CaptchaStore.generate_key()


def login_view(request):
    """登录页"""
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        captcha_input = request.POST.get('captcha', '').strip()
        captcha_hash = request.POST.get('captcha_0', '')

        # 验证码校验
        try:
            store = CaptchaStore.objects.get(hashkey=captcha_hash)
            if store.response.lower() != captcha_input.lower():
                store.delete()
                return fail('验证码错误')
            store.delete()
        except CaptchaStore.DoesNotExist:
            return fail('验证码已过期，请刷新')

        user = authenticate(username=username, password=password)
        if user is None:
            write_log('login', target=username, detail='认证失败', request=request)
            return fail('用户名或密码错误')
        if not user.is_active:
            return fail('账号已被停用')

        login(request, user)
        write_log('login', target=username, detail='登录成功', request=request, user=user)
        next_url = request.POST.get('next') or request.GET.get('next') or '/dashboard/'
        return success(data={'redirect': next_url})

    # GET — 生成验证码后渲染
    CaptchaStore.remove_expired()
    new_hash = CaptchaStore.generate_key()
    return render(request, 'registration/login.html', {
        'captcha_hash': new_hash,
        'captcha_url': captcha_image_url(new_hash),
    })


@require_http_methods(['GET'])
def captcha_refresh(request):
    """Ajax 刷新验证码"""
    CaptchaStore.remove_expired()
    new_hash = CaptchaStore.generate_key()
    return JsonResponse({
        'status': True,
        'hashkey': new_hash,
        'image_url': captcha_image_url(new_hash),
    })


def logout_view(request):
    write_log('logout', target=request.user.username if request.user.is_authenticated else '', request=request)
    logout(request)
    return redirect('/login/')


def home_view(request):
    """首页重定向到看板"""
    return redirect('/dashboard/')
