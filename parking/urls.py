"""parking App 内部 URL"""
from django.urls import path
from parking.views import common, vehicle, monthly_card, entry, exit, record, dashboard, anomaly

app_name = 'parking'

urlpatterns = [
    # ====== 公共 ======
    path('login/', common.login_view, name='login'),
    path('logout/', common.logout_view, name='logout'),
    path('captcha/refresh/', common.captcha_refresh, name='captcha_refresh'),

    # ====== 看板 ======
    path('dashboard/', dashboard.dashboard, name='dashboard'),
    path('dashboard/api/', dashboard.api_data, name='dashboard_api'),

    # ====== 车辆档案 ======
    path('vehicle/', vehicle.list_view, name='vehicle_list'),
    path('vehicle/save/<int:vehicle_id>/', vehicle.save_view, name='vehicle_update'),
    path('vehicle/save/', vehicle.save_view, name='vehicle_create'),
    path('vehicle/delete/<int:vehicle_id>/', vehicle.delete_view, name='vehicle_delete'),
    path('vehicle/check-plate/', vehicle.check_plate_view, name='vehicle_check_plate'),

    # ====== 月卡 ======
    path('monthly-card/', monthly_card.list_view, name='monthly_card_list'),
    path('monthly-card/save/<int:card_id>/', monthly_card.save_view, name='monthly_card_update'),
    path('monthly-card/save/', monthly_card.save_view, name='monthly_card_create'),
    path('monthly-card/delete/<int:card_id>/', monthly_card.delete_view, name='monthly_card_delete'),
    path('monthly-card/import/', monthly_card.import_excel, name='monthly_card_import'),

    # ====== 入场 ======
    path('entry/', entry.capture_view, name='entry_capture'),
    path('entry/recognize/', entry.recognize_view, name='entry_recognize'),
    path('entry/record/', entry.entry_record_view, name='entry_record'),

    # ====== 出场 ======
    path('exit/', exit.capture_view, name='exit_capture'),
    path('exit/recognize/', exit.recognize_view, name='exit_recognize'),
    path('exit/settle/', exit.settle_view, name='exit_settle'),

    # ====== 记录台账 ======
    path('record/', record.list_view, name='record_list'),
    path('record/export/', record.export_excel, name='record_export'),

    # ====== 异常台账 ======
    path('anomaly/', anomaly.list_view, name='anomaly_list'),
    path('anomaly/handle/<int:anomaly_id>/', anomaly.handle_view, name='anomaly_handle'),
]
