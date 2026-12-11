"""初始化数据 —— 运行: python manage.py shell < init_data.py"""
from django.contrib.auth.models import User
from parking.models import ParkingLot, BillingRule

# ====== 管理员 ======
admin, created = User.objects.get_or_create(
    username='admin',
    defaults={'is_staff': True, 'is_superuser': True, 'email': 'admin@parking.local'}
)
if created:
    admin.set_password('admin123')
    admin.save()
    print('[OK] 创建管理员 admin / admin123')
else:
    print('[SKIP] 管理员已存在')

# ====== 收费员 ======
clerk, created = User.objects.get_or_create(
    username='clerk',
    defaults={'is_staff': False, 'is_superuser': False, 'email': 'clerk@parking.local'}
)
if created:
    clerk.set_password('clerk123')
    clerk.save()
    print('[OK] 创建收费员 clerk / clerk123')
else:
    print('[SKIP] 收费员已存在')

# ====== 默认车场 ======
from django.conf import settings
lot, created = ParkingLot.objects.get_or_create(
    name=settings.DEFAULT_PARKING_LOT_NAME,
    defaults={
        'address': settings.DEFAULT_PARKING_LOT_ADDRESS,
        'total_spots': settings.DEFAULT_PARKING_LOT_CAPACITY,
    }
)
if created:
    print(f'[OK] 创建车场: {lot.name} ({lot.total_spots} 车位)')

# ====== 默认计费规则 ======
rule, created = BillingRule.objects.get_or_create(
    id=1,
    defaults={
        'free_minutes': settings.BILLING_FREE_MINUTES,
        'first_hour_fee': settings.BILLING_FIRST_HOUR_FEE,
        'unit_minutes': settings.BILLING_UNIT_MINUTES,
        'unit_fee': settings.BILLING_UNIT_FEE,
        'daily_cap': settings.BILLING_DAILY_CAP,
    }
)
if created:
    print(f'[OK] 创建计费规则: 免费{rule.free_minutes}分, 首小时¥{rule.first_hour_fee}, 之后¥{rule.unit_fee}/{rule.unit_minutes}分, 日封顶¥{rule.daily_cap}')

print('\n====== 初始化完成 ======')
print('管理员:  admin  / admin123   (完整权限)')
print('收费员:  clerk  / clerk123   (基础权限)')
