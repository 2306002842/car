from django import forms
from parking.models import Vehicle
from parking.utils.plate import is_valid_plate, normalize_plate


class VehicleForm(forms.ModelForm):
    class Meta:
        model = Vehicle
        fields = ['plate', 'owner', 'phone', 'vehicle_type', 'photo', 'status']
        widgets = {
            'plate': forms.TextInput({'class': 'form-control', 'placeholder': '如: 京A12345'}),
            'owner': forms.TextInput({'class': 'form-control', 'placeholder': '车主姓名'}),
            'phone': forms.TextInput({'class': 'form-control', 'placeholder': '11位手机号'}),
            'vehicle_type': forms.Select({'class': 'form-select'}),
            'photo': forms.FileInput({'class': 'form-control'}),
            'status': forms.Select({'class': 'form-select'}),
        }
        labels = {
            'plate': '车牌号 *',
            'owner': '车主',
            'phone': '手机号',
            'vehicle_type': '车型',
            'photo': '车辆照片',
            'status': '状态',
        }

    def clean_plate(self):
        plate = normalize_plate(self.cleaned_data.get('plate', ''))
        if not plate:
            raise forms.ValidationError('车牌号不能为空')
        if not is_valid_plate(plate):
            raise forms.ValidationError('车牌号格式不正确，请输入中国大陆车牌')
        return plate


class VehicleSearchForm(forms.Form):
    keyword = forms.CharField(required=False, widget=forms.TextInput({
        'class': 'form-control', 'placeholder': '搜索车牌/车主/手机号'
    }))
