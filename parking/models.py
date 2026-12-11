"""智慧停车管理系统数据模型（7 张核心表）"""
import uuid
from django.db import models
from django.contrib.auth.models import User


# ============= 车场 =============
class ParkingLot(models.Model):
    """停车场"""
    name = models.CharField('车场名称', max_length=64, unique=True)
    address = models.CharField('地址', max_length=255, blank=True, default='')
    total_spots = models.IntegerField('总车位数', default=100)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        db_table = 'parking_lot'
        verbose_name = '车场'
        verbose_name_plural = '车场'

    def __str__(self):
        return self.name


# ============= 计费规则 =============
class BillingRule(models.Model):
    """计费规则（单例，取 id=1）"""
    free_minutes = models.IntegerField('免费时长(分钟)', default=15)
    first_hour_fee = models.DecimalField('首小时单价(元)', max_digits=6, decimal_places=2, default=5.00)
    unit_minutes = models.IntegerField('计费单位(分钟)', default=15)
    unit_fee = models.DecimalField('计费单位单价(元)', max_digits=6, decimal_places=2, default=2.00)
    daily_cap = models.DecimalField('单日封顶(元)', max_digits=6, decimal_places=2, default=30.00)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'billing_rule'
        verbose_name = '计费规则'
        verbose_name_plural = '计费规则'

    def __str__(self):
        return f'计费规则（免费{self.free_minutes}分）'


# ============= 车辆档案 =============
class Vehicle(models.Model):
    """车辆档案"""
    VEHICLE_TYPE = [
        ('sedan', '轿车'),
        ('suv', 'SUV'),
        ('truck', '货车'),
        ('bus', '大巴'),
        ('other', '其他'),
    ]
    STATUS = [
        (1, '启用'),
        (0, '停用'),
    ]

    plate = models.CharField('车牌号', max_length=16, unique=True, db_index=True)
    owner = models.CharField('车主', max_length=32, blank=True, default='')
    phone = models.CharField('手机号', max_length=16, blank=True, default='')
    vehicle_type = models.CharField('车型', max_length=16, choices=VEHICLE_TYPE, default='sedan')
    photo = models.ImageField('车辆照片', upload_to='vehicle_photos/', blank=True, null=True)
    status = models.SmallIntegerField('状态', choices=STATUS, default=1)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        db_table = 'vehicle'
        verbose_name = '车辆'
        verbose_name_plural = '车辆'

    def __str__(self):
        return f'{self.plate} - {self.owner}'

    @property
    def has_active_monthly_card(self):
        """是否有有效月卡"""
        from django.utils import timezone
        today = timezone.now().date()
        return self.monthlycard_set.filter(
            status=1, start_date__lte=today, end_date__gte=today
        ).exists()


# ============= 月卡 =============
class MonthlyCard(models.Model):
    """月卡"""
    STATUS = [
        (1, '有效'),
        (2, '已过期'),
        (0, '已失效'),
    ]

    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, verbose_name='关联车辆')
    start_date = models.DateField('生效日期')
    end_date = models.DateField('到期日期')
    amount = models.DecimalField('金额(元)', max_digits=8, decimal_places=2, default=0)
    status = models.SmallIntegerField('状态', choices=STATUS, default=1)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        db_table = 'monthly_card'
        verbose_name = '月卡'
        verbose_name_plural = '月卡'

    def __str__(self):
        return f'{self.vehicle.plate} [{self.start_date}~{self.end_date}]'

    def is_active_today(self, today=None):
        from django.utils import timezone
        today = today or timezone.now().date()
        return self.status == 1 and self.start_date <= today <= self.end_date


# ============= 停车记录 =============
class ParkingRecord(models.Model):
    """停车记录"""
    STATUS = [
        ('parking', '在场'),
        ('paid', '已收费'),
        ('free', '免费'),
        ('monthly', '月卡'),
        ('abnormal', '异常'),
    ]
    SOURCE = [
        ('auto', '自动识别'),
        ('manual', '人工录入'),
    ]

    parking_lot = models.ForeignKey(ParkingLot, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='车场')
    vehicle = models.ForeignKey(Vehicle, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='车辆档案')
    plate = models.CharField('车牌号', max_length=16, db_index=True)
    entry_time = models.DateTimeField('入场时间', db_index=True)
    entry_photo = models.ImageField('入场抓拍图', upload_to='plates/entry/', blank=True, null=True)
    entry_confidence = models.FloatField('入场识别置信度', null=True, blank=True)
    exit_time = models.DateTimeField('出场时间', null=True, blank=True)
    exit_photo = models.ImageField('出场抓拍图', upload_to='plates/exit/', blank=True, null=True)
    exit_confidence = models.FloatField('出场识别置信度', null=True, blank=True)
    duration_minutes = models.IntegerField('停车时长(分钟)', null=True, blank=True)
    amount = models.DecimalField('应收金额(元)', max_digits=8, decimal_places=2, default=0)
    billing_detail = models.TextField('计费明细', blank=True, default='')
    status = models.CharField('状态', max_length=16, choices=STATUS, default='parking', db_index=True)
    source = models.CharField('来源', max_length=8, choices=SOURCE, default='auto')
    operator = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='操作员')
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        db_table = 'parking_record'
        verbose_name = '停车记录'
        verbose_name_plural = '停车记录'
        ordering = ['-entry_time']

    def __str__(self):
        return f'{self.plate} {self.entry_time.strftime("%m-%d %H:%M")} - {self.get_status_display()}'

    @property
    def status_display_cn(self):
        return dict(self.STATUS).get(self.status, self.status)


# ============= 异常台账 =============
class Anomaly(models.Model):
    """异常台账"""
    TYPE = [
        ('no_entry', '无入场记录'),
        ('dup_entry', '重复入场'),
        ('timeout', '超时未出场'),
        ('low_conf', '识别低置信'),
        ('lot_full', '车位已满'),
        ('other', '其他'),
    ]
    HANDLE_STATUS = [
        (0, '待处理'),
        (1, '已处理'),
    ]

    record = models.ForeignKey(ParkingRecord, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='关联记录')
    plate = models.CharField('车牌号', max_length=16, db_index=True)
    anomaly_type = models.CharField('异常类型', max_length=16, choices=TYPE)
    description = models.TextField('说明', blank=True, default='')
    handle_status = models.SmallIntegerField('处理状态', choices=HANDLE_STATUS, default=0)
    handler = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='处理人')
    handle_time = models.DateTimeField('处理时间', null=True, blank=True)
    handle_note = models.TextField('处理备注', blank=True, default='')
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        db_table = 'anomaly'
        verbose_name = '异常'
        verbose_name_plural = '异常'
        ordering = ['-created_at']

    def __str__(self):
        return f'[{self.get_anomaly_type_display()}] {self.plate}'


# ============= 操作日志 =============
class OperationLog(models.Model):
    """操作日志"""
    ACTION = [
        ('login', '登录'),
        ('logout', '注销'),
        ('entry', '车辆入场'),
        ('exit', '车辆出场'),
        ('vehicle_crud', '车辆档案维护'),
        ('card_crud', '月卡维护'),
        ('card_import', '月卡批量导入'),
        ('record_export', '记录导出'),
        ('billing_change', '计费规则调整'),
        ('anomaly_handle', '异常处理'),
        ('price_override', '改价/补录'),
        ('other', '其他'),
    ]

    operator = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='操作人')
    action = models.CharField('动作', max_length=24, choices=ACTION)
    target = models.CharField('操作对象', max_length=128, blank=True, default='')
    detail = models.TextField('明细', blank=True, default='')
    ip = models.GenericIPAddressField('IP', null=True, blank=True)
    created_at = models.DateTimeField('时间', auto_now_add=True, db_index=True)

    class Meta:
        db_table = 'operation_log'
        verbose_name = '操作日志'
        verbose_name_plural = '操作日志'
        ordering = ['-created_at']

    def __str__(self):
        name = self.operator.username if self.operator else '匿名'
        return f'[{self.created_at:%H:%M:%S}] {name} {self.get_action_display()} {self.target}'
