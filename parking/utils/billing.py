"""计费逻辑 —— 纯函数，不依赖 Django ORM（仅读 BillingRule 时传入或从 settings 取）

约束：视图层禁止写死规则数字；所有单价/时长/封顶从本模块导出的函数获取。
"""
from datetime import datetime, date, timedelta
from decimal import Decimal
from django.conf import settings


def get_billing_params():
    """优先读数据库 BillingRule，读不到则 fallback 到 settings"""
    try:
        from parking.models import BillingRule
        rule = BillingRule.objects.first()
        if rule:
            return {
                'free_minutes': rule.free_minutes,
                'first_hour_fee': float(rule.first_hour_fee),
                'unit_minutes': rule.unit_minutes,
                'unit_fee': float(rule.unit_fee),
                'daily_cap': float(rule.daily_cap),
            }
    except Exception:
        pass
    return {
        'free_minutes': settings.BILLING_FREE_MINUTES,
        'first_hour_fee': settings.BILLING_FIRST_HOUR_FEE,
        'unit_minutes': settings.BILLING_UNIT_MINUTES,
        'unit_fee': settings.BILLING_UNIT_FEE,
        'daily_cap': settings.BILLING_DAILY_CAP,
    }


def _ceil_to_unit(minutes: int, unit: int) -> int:
    """按 unit 向上取整"""
    if minutes <= 0:
        return 0
    return ((minutes + unit - 1) // unit) * unit


def compute(entry_time: datetime, exit_time: datetime, is_monthly: bool = False) -> dict:
    """
    计算停车费

    :param entry_time: 入场时间
    :param exit_time: 出场时间
    :param is_monthly: 是否月卡（月卡直接免费）
    :return: {
        'duration_minutes': int,
        'amount': Decimal|float,
        'billing_detail': str,
        'free': bool,
        'is_monthly': bool,
    }
    """
    duration_minutes = int((exit_time - entry_time).total_seconds() // 60)
    if duration_minutes < 0:
        duration_minutes = 0

    params = get_billing_params()

    # ====== 月卡 -> 免费 ======
    if is_monthly:
        return {
            'duration_minutes': duration_minutes,
            'amount': Decimal('0.00'),
            'billing_detail': f'月卡车辆，免费出场。时长 {duration_minutes} 分钟',
            'free': True,
            'is_monthly': True,
        }

    free_minutes = params['free_minutes']
    first_hour_fee = params['first_hour_fee']
    unit_minutes = params['unit_minutes']
    unit_fee = params['unit_fee']
    daily_cap = params['daily_cap']

    # ====== 免费时长内 ======
    if duration_minutes <= free_minutes:
        return {
            'duration_minutes': duration_minutes,
            'amount': Decimal('0.00'),
            'billing_detail': f'免费时长 {free_minutes} 分钟内，免费出场。时长 {duration_minutes} 分钟',
            'free': True,
            'is_monthly': False,
        }

    # ====== 跨天计费：按自然日拆分 ======
    daily_amounts, parts = _compute_by_day(
        entry_time, exit_time, duration_minutes,
        free_minutes, first_hour_fee, unit_minutes, unit_fee, daily_cap
    )
    total_amount = sum(daily_amounts)

    detail_lines = [
        f'计费时长: {duration_minutes} 分钟',
        f'免费时长: {free_minutes} 分钟',
        f'首小时: ¥{first_hour_fee}',
        f'之后: ¥{unit_fee}/{unit_minutes}分钟',
        f'日封顶: ¥{daily_cap}',
        '---',
    ]
    detail_lines.extend(parts)
    detail_lines.append(f'合计: ¥{total_amount:.2f}')

    return {
        'duration_minutes': duration_minutes,
        'amount': Decimal(str(round(total_amount, 2))),
        'billing_detail': '\n'.join(detail_lines),
        'free': False,
        'is_monthly': False,
    }


def _compute_by_day(entry: datetime, exit: datetime, total_minutes: int,
                    free_minutes: int, first_hour_fee: float,
                    unit_minutes: int, unit_fee: float, daily_cap: float):
    """按自然日拆分后分别计费，再取每日封顶"""
    day_segments = _split_by_day(entry, exit)
    daily_amounts = []
    parts = []

    for seg_start, seg_end in day_segments:
        seg_minutes = int((seg_end - seg_start).total_seconds() // 60)
        if seg_minutes <= 0:
            continue

        if seg_minutes <= free_minutes:
            day_amt = 0
            detail = f'{seg_start.date()} ({seg_minutes}分钟)：免费'
        else:
            # 首小时 + 剩余
            if seg_minutes <= 60:
                day_amt = first_hour_fee
                detail = f'{seg_start.date()} ({seg_minutes}分钟)：首小时 ¥{first_hour_fee}'
            else:
                remaining = seg_minutes - 60
                rounded = _ceil_to_unit(remaining, unit_minutes)
                extra = (rounded / unit_minutes) * unit_fee
                day_amt = first_hour_fee + extra
                detail = (
                    f'{seg_start.date()} ({seg_minutes}分钟)：首小时 ¥{first_hour_fee}'
                    f' + 超出 {remaining}分钟(取整{rounded}) × ¥{unit_fee}/{unit_minutes}分 = ¥{day_amt:.2f}'
                )

        # 日封顶
        if day_amt > daily_cap:
            day_amt = daily_cap
            detail += f'（触发日封顶 ¥{daily_cap}）'

        daily_amounts.append(day_amt)
        parts.append(detail)

    return daily_amounts, parts


def _split_by_day(entry: datetime, exit: datetime):
    """按自然日边界拆分时间区间"""
    segments = []
    cur = entry
    while cur.date() < exit.date():
        next_day = datetime.combine(cur.date() + timedelta(days=1), datetime.min.time())
        segments.append((cur, next_day))
        cur = next_day
    segments.append((cur, exit))
    return segments
