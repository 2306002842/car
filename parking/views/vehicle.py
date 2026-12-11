"""车辆档案管理 —— 列表/新增/编辑/删除/搜索"""
from django.shortcuts import render, get_object_or_404
from django.views.decorators.http import require_http_methods, require_GET
from django.core.paginator import Paginator
from django.db.models import Q
from parking.models import Vehicle
from parking.forms import VehicleForm, VehicleSearchForm
from parking.utils.response import success, fail
from parking.utils.log_util import log as write_log


def list_view(request):
    """车辆档案列表页（GET 渲染）"""
    form = VehicleSearchForm(request.GET or None)
    queryset = Vehicle.objects.all()
    keyword = ''
    if form.is_valid():
        keyword = form.cleaned_data.get('keyword', '').strip()
        if keyword:
            queryset = queryset.filter(
                Q(plate__icontains=keyword)
                | Q(owner__icontains=keyword)
                | Q(phone__icontains=keyword)
            )
    # 分页
    paginator = Paginator(queryset.order_by('-created_at'), 15)
    page = paginator.get_page(request.GET.get('page', 1))
    context = {
        'page': page,
        'form': form,
        'keyword': keyword,
        'vehicle_count': Vehicle.objects.count(),
        'vehicle_types': Vehicle.VEHICLE_TYPE,  # 车型选项，供弹窗下拉框使用
    }
    return render(request, 'parking/vehicle/list.html', context)


@require_http_methods(['POST'])
def save_view(request, vehicle_id=None):
    """新增或编辑车辆档案（Ajax POST）"""
    if vehicle_id:
        obj = get_object_or_404(Vehicle, pk=vehicle_id)
        form = VehicleForm(request.POST, request.FILES, instance=obj)
        action = 'update'
    else:
        obj = None
        form = VehicleForm(request.POST, request.FILES)
        action = 'create'

    if form.is_valid():
        v = form.save()
        write_log('vehicle_crud', target=f'车牌:{v.plate}', detail=f'动作:{action}', request=request)
        return success(data={'id': v.id, 'plate': v.plate})

    # 校验失败，返回字段级错误
    err_dict = {k: v for k, v in form.errors.items()}
    return fail('表单校验失败', errors=err_dict)


@require_http_methods(['POST'])
def delete_view(request, vehicle_id):
    """删除车辆（Ajax POST）"""
    obj = get_object_or_404(Vehicle, pk=vehicle_id)
    plate = obj.plate
    obj.delete()
    write_log('vehicle_crud', target=f'车牌:{plate}', detail='动作:delete', request=request)
    return success(data={'deleted_id': vehicle_id})


@require_GET
def check_plate_view(request):
    """AJAX 检查车牌是否已存在（前端实时校验）"""
    plate = (request.GET.get('plate') or '').upper().strip()
    exists = Vehicle.objects.filter(plate=plate).exists()
    return success(data={'exists': exists})
