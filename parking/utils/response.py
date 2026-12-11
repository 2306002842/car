"""统一 JSON 响应工具（满足接口约定: status/data/error）"""
from django.http import JsonResponse


def success(data=None, msg='ok'):
    return JsonResponse({'status': True, 'data': data, 'error': None, 'msg': msg})


def fail(error='操作失败', data=None, errors=None):
    """errors 为字段级错误字典时前端在输入框下展示"""
    body = {'status': False, 'data': data, 'error': error}
    if errors:
        body['errors'] = errors
    return JsonResponse(body)
