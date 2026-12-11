"""异常台账 —— 查看/筛选/处理"""
from django.shortcuts import render, get_object_or_404
from django.views.decorators.http import require_http_methods, require_GET
from django.core.paginator import Paginator
from django.utils import timezone
from parking.models import Anomaly
from parking.utils.response import success, fail
from parking.utils.log_util import log as write_log


def list_view(request):
    plate = (request.GET.get('plate') or '').strip()
    atype = (request.GET.get('type') or '').strip()
    status = request.GET.get('handle_status', '')

    qs = Anomaly.objects.select_related('record', 'handler').all()
    if plate:
        qs = qs.filter(plate__icontains=plate.upper())
    if atype:
        qs = qs.filter(anomaly_type=atype)
    if status != '':
        qs = qs.filter(handle_status=int(status))

    paginator = Paginator(qs, 15)
    page = paginator.get_page(request.GET.get('page', 1))

    return render(request, 'parking/anomaly/list.html', {
        'page': page,
        'anomaly_types': Anomaly.TYPE,
        'q_plate': plate,
        'q_type': atype,
        'q_status': status,
    })


@require_http_methods(['POST'])
def handle_view(request, anomaly_id):
    """标记已处理"""
    obj = get_object_or_404(Anomaly, pk=anomaly_id)
    note = request.POST.get('note', '').strip()
    obj.handle_status = 1
    obj.handler = request.user if request.user.is_authenticated else None
    obj.handle_time = timezone.now()
    obj.handle_note = note
    obj.save()
    write_log('anomaly_handle', target=f'{obj.get_anomaly_type_display()} {obj.plate}',
              detail=note[:200], request=request)
    return success()
