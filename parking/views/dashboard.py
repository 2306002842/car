"""数据统计看板 —— 真实数据库聚合 + ECharts"""
import json
from datetime import datetime, timedelta, date
from django.shortcuts import render
from django.db.models import Count, Sum, Q, Case, When, IntegerField
from django.utils.safestring import mark_safe
from django.views.decorators.http import require_GET
from parking.models import ParkingRecord, Anomaly, ParkingLot, Vehicle


def dashboard(request):
    today = date.today()
    ctx = _build_context(today)
    # 额外加 JSON 字符串版给前端用
    ctx['metrics_json'] = mark_safe(json.dumps(ctx['metrics'], ensure_ascii=False))
    ctx['charts_json'] = mark_safe(json.dumps(ctx['charts'], ensure_ascii=False))
    return render(request, 'parking/dashboard/index.html', ctx)


@require_GET
def api_data(request):
    from parking.utils.response import success
    return success(data=_build_context(date.today()))


def _build_context(today: date) -> dict:
    start_of_today = datetime.combine(today, datetime.min.time())
    start_of_tomorrow = start_of_today + timedelta(days=1)

    # === 1. 指标卡 ===
    entry_count = ParkingRecord.objects.filter(entry_time__gte=start_of_today,
                                               entry_time__lt=start_of_tomorrow).count()
    exit_count = ParkingRecord.objects.filter(exit_time__gte=start_of_today,
                                              exit_time__lt=start_of_tomorrow).count()
    parking_count = ParkingRecord.objects.filter(status='parking').count()

    lot = ParkingLot.objects.first()
    capacity = lot.total_spots if lot else 100
    usage_rate = round(parking_count / capacity * 100, 1) if capacity else 0

    today_income = ParkingRecord.objects.filter(
        exit_time__gte=start_of_today, exit_time__lt=start_of_tomorrow,
    ).exclude(status__in=['free', 'monthly', 'abnormal']).aggregate(s=Sum('amount'))['s'] or 0

    pending_anomaly = Anomaly.objects.filter(handle_status=0).count()

    # === 2. 近 7 日收入趋势 ===
    last7_days, income_series, entry_series = [], [], []
    for i in range(6, -1, -1):
        d = today - timedelta(days=i)
        last7_days.append(d.strftime('%m-%d'))
        d_start = datetime.combine(d, datetime.min.time())
        d_end = d_start + timedelta(days=1)
        income = ParkingRecord.objects.filter(
            exit_time__gte=d_start, exit_time__lt=d_end,
        ).exclude(status__in=['free', 'monthly', 'abnormal']).aggregate(s=Sum('amount'))['s'] or 0
        income_series.append(float(income))
        entry_series.append(ParkingRecord.objects.filter(
            entry_time__gte=d_start, entry_time__lt=d_end,
        ).count())

    # === 3. 车型分布（饼图） ===
    vehicle_type_data = ParkingRecord.objects.filter(
        entry_time__gte=start_of_today, entry_time__lt=start_of_tomorrow,
    ).exclude(vehicle__isnull=True).values('vehicle__vehicle_type').annotate(
        cnt=Count('id')).order_by('-cnt')
    type_label_map = dict(Vehicle._meta.get_field('vehicle_type').choices)
    type_series = [{'name': type_label_map.get(d['vehicle__vehicle_type'], d['vehicle__vehicle_type']),
                    'value': d['cnt']} for d in vehicle_type_data]
    if not type_series:
        vehicle_type_data = ParkingRecord.objects.exclude(vehicle__isnull=True).values(
            'vehicle__vehicle_type').annotate(cnt=Count('id')).order_by('-cnt')
        type_series = [{'name': type_label_map.get(d['vehicle__vehicle_type'], d['vehicle__vehicle_type']),
                        'value': d['cnt']} for d in vehicle_type_data]

    # === 4. 24 小时进场分布（ORM 聚合，跨 DB 兼容） ===
    hour_labels = [f'{h:02d}' for h in range(24)]
    hour_series = []
    for h in range(24):
        h_start = start_of_today + timedelta(hours=h)
        h_end = h_start + timedelta(hours=1)
        cnt = ParkingRecord.objects.filter(
            entry_time__gte=h_start, entry_time__lt=h_end,
        ).count()
        hour_series.append(cnt)

    return {
        'metrics': {
            'entry_count': entry_count,
            'exit_count': exit_count,
            'parking_count': parking_count,
            'capacity': capacity,
            'usage_rate': usage_rate,
            'today_income': float(today_income),
            'pending_anomaly': pending_anomaly,
        },
        'charts': {
            'days': last7_days,
            'income': income_series,
            'entry_7d': entry_series,
            'vehicle_type': type_series,
            'hour_labels': hour_labels,
            'hour_series': hour_series,
        },
    }
