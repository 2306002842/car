"""车辆入场 —— 摄像头抓拍 + 车牌识别 + 幂等 + 车位满拒绝"""
import os
import uuid
from django.conf import settings
from django.shortcuts import render
from django.views.decorators.http import require_http_methods, require_GET
from django.utils import timezone
from django.db.models import F
from parking.models import ParkingRecord, ParkingLot, Vehicle, Anomaly
from parking.utils.response import success, fail
from parking.utils.plate import recognize, normalize_plate, is_valid_plate
from parking.utils.log_util import log as write_log


def capture_view(request):
    """入场抓拍页面"""
    return render(request, 'parking/entry/capture.html')


@require_http_methods(['POST'])
def recognize_view(request):
    """
    接收浏览器摄像头上传的图片，返回识别结果 + 判定
    前端先识别再点"确认为入场" -> 调 entry_record
    """
    f = request.FILES.get('image')
    if not f:
        return fail('未收到图片')

    # 保存到 media/plates/entry/ 临时
    ext = os.path.splitext(f.name)[1] or '.jpg'
    fname = f'entry_{timezone.now().strftime("%Y%m%d_%H%M%S")}_{uuid.uuid4().hex[:6]}{ext}'
    save_path = os.path.join(settings.MEDIA_ROOT, 'plates', 'entry', fname)
    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    with open(save_path, 'wb+') as fp:
        for chunk in f.chunks():
            fp.write(chunk)

    result = recognize(save_path)
    if result['ok']:
        plate = result['plate']
    else:
        plate = ''

    # 返回给前端
    return success(data={
        'plate': plate,
        'confidence': result['confidence'],
        'elapsed': result['elapsed'],
        'photo_url': f'/media/plates/entry/{fname}',
        'photo_path': save_path,  # 后端保存用
        'is_low_conf': result['confidence'] < settings.PLATE_CONFIDENCE_THRESHOLD if result['ok'] else True,
        'ok': result['ok'],
    })


@require_http_methods(['POST'])
def entry_record_view(request):
    """
    确认入场 —— 接收前端传回的车牌（可能是人工修正后的）
    支持幂等 / 重复入场记异常 / 车位满拒绝
    """
    plate = normalize_plate(request.POST.get('plate', ''))
    if not plate or not is_valid_plate(plate):
        return fail('请输入正确的车牌号')

    photo_path = request.POST.get('photo_path', '')
    confidence = float(request.POST.get('confidence', 0) or 0)
    photo_relative = request.POST.get('photo_url', '').replace('/media/', '')
    manual_flag = request.POST.get('manual') == '1'

    now = timezone.now()

    # ====== 幂等: 60 秒内同车牌再次入场 ======
    idem_seconds = settings.ENTRY_IDEMPOTENT_SECONDS
    recent = ParkingRecord.objects.filter(
        plate=plate, entry_time__gte=now - timezone.timedelta(seconds=idem_seconds)
    ).first()
    if recent:
        return success(data={
            'record_id': recent.id,
            'plate': plate,
            'entry_time': recent.entry_time.strftime('%Y-%m-%d %H:%M:%S'),
            'idem': True,
        }, msg='已存在刚刚入场记录（幂等）')

    # ====== 已有在场记录 -> 重复入场异常 ======
    existing = ParkingRecord.objects.filter(plate=plate, status='parking').first()
    if existing:
        Anomaly.objects.create(
            record=existing, plate=plate, anomaly_type='dup_entry',
            description='已有在场记录时再次发起入场',
        )
        write_log('entry', target=plate, detail='重复入场异常', request=request)
        return fail(f'车牌 {plate} 已有在场记录，已记为异常')

    # ====== 车位满 ======
    lot = ParkingLot.objects.first()
    capacity = lot.total_spots if lot else settings.DEFAULT_PARKING_LOT_CAPACITY
    occupied = ParkingRecord.objects.filter(status='parking').count()
    if occupied >= capacity:
        Anomaly.objects.create(plate=plate, anomaly_type='lot_full',
                               description=f'车位已满 {occupied}/{capacity}')
        write_log('entry', target=plate, detail='车位已满', request=request)
        return fail(f'车场已满（{occupied}/{capacity}），禁止入场')

    # ====== 低置信度记异常 ======
    if confidence < settings.PLATE_CONFIDENCE_THRESHOLD and not manual_flag:
        Anomaly.objects.create(plate=plate, anomaly_type='low_conf',
                               description=f'置信度 {confidence:.2f} 低于阈值',
                               handle_status=1, handler=request.user,
                               handle_time=now, handle_note='人工确认入场')

    # 车辆档案关联（自动匹配）
    try:
        vehicle = Vehicle.objects.get(plate=plate)
    except Vehicle.DoesNotExist:
        vehicle = None

    record = ParkingRecord.objects.create(
        parking_lot=lot,
        vehicle=vehicle,
        plate=plate,
        entry_time=now,
        entry_photo=photo_relative or None,
        entry_confidence=confidence or None,
        status='parking',
        source='manual' if manual_flag else 'auto',
        operator=request.user if request.user.is_authenticated else None,
    )

    write_log('entry', target=plate,
              detail=f'在场第{record.id}，置信度{confidence:.2f}', request=request)

    return success(data={
        'record_id': record.id,
        'plate': plate,
        'entry_time': now.strftime('%Y-%m-%d %H:%M:%S'),
        'occupied': occupied + 1,
        'capacity': capacity,
    }, msg=f'{plate} 入场成功')
