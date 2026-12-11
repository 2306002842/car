"""停车记录台账 —— 筛选/分页/Excel 导出"""
from io import BytesIO
from datetime import datetime
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_GET
from django.core.paginator import Paginator
from django.db.models import Q
from openpyxl import Workbook
from parking.models import ParkingRecord, MonthlyCard
from parking.utils.billing import compute as compute_billing
from parking.utils.response import success, fail
from parking.utils.log_util import log as write_log


def list_view(request):
    plate = (request.GET.get('plate') or '').strip()
    status = (request.GET.get('status') or '').strip()
    start_date = (request.GET.get('start_date') or '').strip()
    end_date = (request.GET.get('end_date') or '').strip()

    qs = ParkingRecord.objects.select_related('vehicle', 'operator').all()
    if plate:
        qs = qs.filter(plate__icontains=plate.upper())
    if status:
        qs = qs.filter(status=status)
    if start_date:
        try:
            qs = qs.filter(entry_time__date__gte=datetime.strptime(start_date, '%Y-%m-%d').date())
        except ValueError:
            pass
    if end_date:
        try:
            qs = qs.filter(entry_time__date__lte=datetime.strptime(end_date, '%Y-%m-%d').date())
        except ValueError:
            pass

    paginator = Paginator(qs.order_by('-entry_time'), 20)
    page = paginator.get_page(request.GET.get('page', 1))

    # 在场记录：实时计算已停时长与预估费用（月卡车辆标记免费）
    now = timezone.now()
    today = now.date()
    for r in page:
        if r.status == 'parking':
            is_monthly = bool(
                r.vehicle_id and MonthlyCard.objects.filter(
                    vehicle_id=r.vehicle_id, status=1,
                    start_date__lte=today, end_date__gte=today,
                ).exists()
            )
            res = compute_billing(r.entry_time, now, is_monthly=is_monthly)
            r.live_minutes = res['duration_minutes']
            r.live_amount = res['amount']
            r.is_monthly_live = is_monthly

    # 保留筛选条件
    ctx = {
        'page': page,
        'q_plate': plate,
        'q_status': status,
        'q_start_date': start_date,
        'q_end_date': end_date,
        'status_choices': ParkingRecord.STATUS,
    }
    return render(request, 'parking/record/list.html', ctx)


@require_GET
def export_excel(request):
    """按当前筛选条件导出 Excel"""
    plate = (request.GET.get('plate') or '').strip()
    status = (request.GET.get('status') or '').strip()
    start_date = (request.GET.get('start_date') or '').strip()
    end_date = (request.GET.get('end_date') or '').strip()

    qs = ParkingRecord.objects.select_related('operator').all()
    if plate:
        qs = qs.filter(plate__icontains=plate.upper())
    if status:
        qs = qs.filter(status=status)
    if start_date:
        try:
            qs = qs.filter(entry_time__date__gte=datetime.strptime(start_date, '%Y-%m-%d').date())
        except ValueError:
            pass
    if end_date:
        try:
            qs = qs.filter(entry_time__date__lte=datetime.strptime(end_date, '%Y-%m-%d').date())
        except ValueError:
            pass

    wb = Workbook()
    ws = wb.active
    ws.title = '停车记录'
    headers = ['ID', '车牌号', '入场时间', '出场时间', '时长(分钟)', '金额(元)', '状态', '来源', '操作员', '计费明细']
    ws.append(headers)
    for r in qs.order_by('-entry_time'):
        ws.append([
            r.id, r.plate,
            r.entry_time.strftime('%Y-%m-%d %H:%M:%S'),
            r.exit_time.strftime('%Y-%m-%d %H:%M:%S') if r.exit_time else '',
            r.duration_minutes or '',
            float(r.amount) if r.amount is not None else 0,
            r.get_status_display(),
            '自动识别' if r.source == 'auto' else '人工录入',
            r.operator.username if r.operator else '',
            r.billing_detail[:200],
        ])

    # 列宽
    widths = [6, 14, 18, 18, 10, 10, 10, 10, 12, 50]
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[chr(64 + i)].width = w

    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)

    write_log('record_export', target='停车记录',
              detail=f'共导出 {qs.count()} 条', request=request)

    # 返回文件流
    from django.http import HttpResponse
    filename = f'停车记录_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
    resp = HttpResponse(
        buf.getvalue(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    )
    resp['Content-Disposition'] = f'attachment; filename="{filename}"'
    return resp
