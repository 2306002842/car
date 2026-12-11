from django import forms
from datetime import date
from parking.models import MonthlyCard


class MonthlyCardForm(forms.ModelForm):
    class Meta:
        model = MonthlyCard
        fields = ['vehicle', 'start_date', 'end_date', 'amount', 'status']
        widgets = {
            'vehicle': forms.Select({'class': 'form-select'}),
            'start_date': forms.DateInput({'class': 'form-control', 'type': 'date'}),
            'end_date': forms.DateInput({'class': 'form-control', 'type': 'date'}),
            'amount': forms.NumberInput({'class': 'form-control', 'step': '0.01'}),
            'status': forms.Select({'class': 'form-select'}),
        }
        labels = {
            'vehicle': '车辆 *',
            'start_date': '生效日期 *',
            'end_date': '到期日期 *',
            'amount': '金额(元)',
            'status': '状态',
        }

    def clean(self):
        cleaned = super().clean()
        sd = cleaned.get('start_date')
        ed = cleaned.get('end_date')
        if sd and ed and ed < sd:
            self.add_error('end_date', '到期日期不能早于生效日期')
        return cleaned


class MonthlyCardBatchForm(forms.Form):
    excel_file = forms.FileField(label='Excel 文件', widget=forms.FileInput({'class': 'form-control'}))
