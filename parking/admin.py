from django.contrib import admin
from parking.models import (
    ParkingLot, BillingRule, Vehicle, MonthlyCard,
    ParkingRecord, Anomaly, OperationLog
)


@admin.register(ParkingLot)
class ParkingLotAdmin(admin.ModelAdmin):
    list_display = ['name', 'address', 'total_spots', 'created_at']


@admin.register(BillingRule)
class BillingRuleAdmin(admin.ModelAdmin):
    list_display = ['free_minutes', 'first_hour_fee', 'unit_minutes', 'unit_fee', 'daily_cap', 'updated_at']


@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    list_display = ['plate', 'owner', 'phone', 'vehicle_type', 'status', 'created_at']
    search_fields = ['plate', 'owner', 'phone']


@admin.register(MonthlyCard)
class MonthlyCardAdmin(admin.ModelAdmin):
    list_display = ['vehicle', 'start_date', 'end_date', 'amount', 'status']
    list_filter = ['status']


@admin.register(ParkingRecord)
class ParkingRecordAdmin(admin.ModelAdmin):
    list_display = ['plate', 'entry_time', 'exit_time', 'amount', 'status', 'source']
    list_filter = ['status', 'source']
    search_fields = ['plate']


@admin.register(Anomaly)
class AnomalyAdmin(admin.ModelAdmin):
    list_display = ['plate', 'anomaly_type', 'handle_status', 'handler', 'created_at']
    list_filter = ['anomaly_type', 'handle_status']


@admin.register(OperationLog)
class OperationLogAdmin(admin.ModelAdmin):
    list_display = ['operator', 'action', 'target', 'ip', 'created_at']
    list_filter = ['action']
