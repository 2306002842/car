"""车辆出场 —— 自动配对入场 + 计费 + 月卡免费 + 无入场异常"""
import os
import uuid
from datetime import datetime
from django.conf import settings
from django.shortcuts import render, get_object_or_404
from django.views.decorators.http import require_http_methods, require_GET
from django.utils import timezone
from parking.models import ParkingRecord, Vehicle, MonthlyCard, Anomaly
from parking.utils.response import success, fail
from parking.utils.plate import recognize, normalize_plate, is_valid_plate
from parking.utils.billing import compute as compute_billing
from parking.utils.log_util import log as write_log


def capture_view(request):
    """出场抓拍页"""
    return render(request, 'parking/exit/capture.html')


@require_http_methods(['POST'])
def recognize_view(request):
    """出场端识别车牌（与入场识别接口一致）"""
    f = request.FILES.get('image')
    if not f:
        return fail('未收到图片')
    ext = os.path.splitext(f.name)[1] or '.jpg'
    fname = f'exit_{timezone.now().strftime("%Y%m%d_%H%M%S")}_{uuid.uuid4().hex[:6]}{ext}'
    save_path = os.path.join(settings.MEDIA_ROOT, 'plates', 'exit', fname)
    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    with open(save_path, 'wb+') as fp:
        for chunk in f.chunks():
            fp.write(chunk)
    result = recognize(save_path)
    plate = result['plate'] if result['ok'] else ''
    return success(data={
        'plate': plate,
        'confidence': result['confidence'],
        'elapsed': result['elapsed'],
        'photo_url': f'/media/plates/exit/{fname}',
        'photo_path': save_path,
        'is_low_conf': result['confidence'] < settings.PLATE_CONFIDENCE_THRESHOLD if result['ok'] else True,
        'ok': result['ok'],
    })


@require_http_methods(['POST'])
def settle_view(request):
    """
    出场结算 —— 配入场记录、计费、生成出场记录
    也支持 record_id 直接结算（管理台）
    """
    record_id = request.POST.get('record_id')
    plate = normalize_plate(request.POST.get('plate', ''))
    exit_time_str = request.POST.get('exit_time')  # 人工补录可传
    override_amount = request.POST.get('amount')   # 改价（管理台）
    manual_flag = request.POST.get('manual') == '1'
    photo_path = request.POST.get('photo_path', '')
    confidence = float(request.POST.get('confidence', 0) or 0)
    photo_relative = request.POST.get('photo_url', '').replace('/media/', '')

    now = timezone.now()
    exit_time = None
    if exit_time_str:
        try:
            exit_time = datetime.strptime(exit_time_str, '%Y-%m-%d %H:%M:%S')
        except Exception:
            return fail('出场时间格式错误')

    # ====== 定位在场记录 ======
    if record_id:
        record = ParkingRecord.objects.filter(pk=record_id, status='parking').first()
        if not record:
            return fail('在场记录不存在或已出场')
    elif plate:
        record = ParkingRecord.objects.filter(plate=plate, status='parking').order_by('entry_time').first()
        if not record:
            # 无入场记录异常（仍允许补录入场后结算）
            Anomaly.objects.create(
                plate=plate, anomaly_type='no_entry',
                description='出场识别但无在场记录',
            )
            return fail(f'车牌 {plate} 无入场记录，已记为异常，请在异常台账中处理')
    else:
        return fail('参数错误')

    if exit_time is None:
        exit_time = now
    if exit_time < record.entry_time:
        return fail('出场时间不能早于入场时间')

    # ====== 月卡判定 ======
    is_monthly = False
    today = exit_time.date()
    if record.vehicle_id:
        is_monthly = MonthlyCard.objects.filter(
            vehicle=record.vehicle, status=1,
            start_date__lte=today, end_date__gte=today,
        ).exists()
    if not is_monthly:
        # 若没关联车辆，尝试按车牌匹配月卡
        try:
            v = Vehicle.objects.get(plate=record.plate)
            is_monthly = MonthlyCard.objects.filter(
                vehicle=v, status=1,
                start_date__lte=today, end_date__gte=today,
            ).exists()
        except Vehicle.DoesNotExist:
            pass

    # ====== 计费 ======
    result = compute_billing(record.entry_time, exit_time, is_monthly=is_monthly)

    if override_amount is not None:
        try:
            result['amount'] = float(override_amount)
            result['billing_detail'] += f'\n*** 人工改价: ¥{override_amount}'
            write_log('price_override', target=record.plate,
                      detail=f'改价 ¥{override_amount}', request=request)
        except ValueError:
            return fail('金额格式错误')

    # ====== 写出场记录 ======
    record.exit_time = exit_time
    record.exit_photo = photo_relative or record.entry_photo
    record.exit_confidence = confidence or None
    record.duration_minutes = result['duration_minutes']
    record.amount = result['amount']
    record.billing_detail = result['billing_detail']
    if is_monthly:
        record.status = 'monthly'
    elif result['free']:
        record.status = 'free'
    else:
        record.status = 'paid'
    if manual_flag:
        record.source = 'manual'
    record.save()

    write_log('exit', target=record.plate,
              detail=f'出场 时长{result["duration_minutes"]}分 ¥{result["amount"]}',
              request=request)

    return success(data={
        'record_id': record.id,
        'plate': record.plate,
        'entry_time': record.entry_time.strftime('%Y-%m-%d %H:%M:%S'),
        'exit_time': exit_time.strftime('%Y-%m-%d %H:%M:%S'),
        'duration_minutes': result['duration_minutes'],
        'amount': float(record.amount),
        'status': record.status,
        'status_display': record.get_status_display(),
        'billing_detail': result['billing_detail'],
    })
