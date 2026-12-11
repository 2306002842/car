"""月卡管理 —— CRUD + Excel 批量导入"""
from io import BytesIO
from django.shortcuts import render, get_object_or_404
from django.views.decorators.http import require_http_methods, require_GET
from django.core.paginator import Paginator
from django.utils import timezone
from django.db import transaction
from openpyxl import load_workbook
from parking.models import MonthlyCard, Vehicle
from parking.forms import MonthlyCardForm
from parking.utils.response import success, fail
from parking.utils.log_util import log as write_log
from parking.utils.plate import normalize_plate


def list_view(request):
    queryset = MonthlyCard.objects.select_related('vehicle').all().order_by('-created_at')
    paginator = Paginator(queryset, 15)
    page = paginator.get_page(request.GET.get('page', 1))
    today = timezone.now().date()
    vehicle_list = Vehicle.objects.filter(status=1).order_by('plate')
    return render(request, 'parking/monthly_card/list.html', {
        'page': page,
        'today': today,
        'vehicle_list': vehicle_list,
    })


@require_http_methods(['POST'])
def save_view(request, card_id=None):
    if card_id:
        obj = get_object_or_404(MonthlyCard, pk=card_id)
        form = MonthlyCardForm(request.POST, instance=obj)
    else:
        form = MonthlyCardForm(request.POST)
    if form.is_valid():
        card = form.save()
        write_log('card_crud', target=f'车牌:{card.vehicle.plate}',
                  detail=f'{card.start_date}~{card.end_date}', request=request)
        return success(data={'id': card.id})
    return fail('表单校验失败', errors={k: v for k, v in form.errors.items()})


@require_http_methods(['POST'])
def delete_view(request, card_id):
    obj = get_object_or_404(MonthlyCard, pk=card_id)
    write_log('card_crud', target=f'车牌:{obj.vehicle.plate}', detail='delete', request=request)
    obj.delete()
    return success()


@require_http_methods(['POST'])
def import_excel(request):
    """
    Excel 批量导入月卡
    表头: 车牌号 生效日期 到期日期 金额
    车牌不存在车辆档案 -> 跳过
    已有有效月卡 -> 跳过并统计
    """
    f = request.FILES.get('file')
    if not f:
        return fail('请上传文件')
    try:
        wb = load_workbook(BytesIO(f.read()), data_only=True)
        ws = wb.active
    except Exception as e:
        return fail(f'Excel 读取失败: {e}')

    stats = {'total': 0, 'success': 0, 'skip_vehicle': 0, 'skip_exist': 0, 'errors': []}
    today = timezone.now().date()

    with transaction.atomic():
        for idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            if not row or not row[0]:
                continue
            stats['total'] += 1
            plate = normalize_plate(str(row[0]).strip())
            start_date = row[1]
            end_date = row[2]
            amount = row[3] if len(row) > 3 else 0

            try:
                vehicle = Vehicle.objects.get(plate=plate)
            except Vehicle.DoesNotExist:
                stats['skip_vehicle'] += 1
                continue

            # 检查是否已有有效月卡
            if MonthlyCard.objects.filter(
                vehicle=vehicle, status=1,
                start_date__lte=today, end_date__gte=today
            ).exists():
                stats['skip_exist'] += 1
                continue

            try:
                # 兼容 Excel 日期和 datetime 对象
                if hasattr(start_date, 'date'):
                    start_date = start_date.date()
                if hasattr(end_date, 'date'):
                    end_date = end_date.date()
                MonthlyCard.objects.create(
                    vehicle=vehicle,
                    start_date=start_date,
                    end_date=end_date,
                    amount=float(amount or 0),
                    status=1,
                )
                stats['success'] += 1
            except Exception as e:
                stats['errors'].append(f'第{idx}行: {e}')

    write_log('card_import', target=f'导入{stats["success"]}条 跳过{stats["skip_exist"]+stats["skip_vehicle"]}条', request=request)
    return success(data=stats, msg=f'完成: 新增 {stats["success"]}, 跳过 {stats["skip_exist"]+stats["skip_vehicle"]}')
