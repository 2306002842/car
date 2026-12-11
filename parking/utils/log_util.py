"""操作日志便捷方法"""
from django.utils import timezone
from parking.models import OperationLog


def log(action, target='', detail='', request=None, user=None):
    if user is None and request is not None:
        user = getattr(request, 'user', None)
    ip = None
    if request is not None:
        xff = request.META.get('HTTP_X_FORWARDED_FOR')
        ip = xff.split(',')[0].strip() if xff else request.META.get('REMOTE_ADDR')
    try:
        OperationLog.objects.create(
            operator=user if user and getattr(user, 'is_authenticated', False) else None,
            action=action,
            target=target[:120] if target else '',
            detail=detail[:500] if detail else '',
            ip=ip,
        )
    except Exception:
        pass
