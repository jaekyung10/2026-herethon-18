from django import forms
from .models import Routine


class RoutineForm(forms.ModelForm):
    class Meta:
        model = Routine
        fields = ["title", "start_time", "icon",]

        widgets = {
            "title": forms.TextInput(
                attrs={
                    "placeholder": "루틴명을 입력하세요",
                }
            ),
            "start_time": forms.TimeInput(
                attrs={
                    "type": "time",
                }
            ),

            "icon": forms.TextInput(
                attrs={
                    "placeholder": "아이콘 이름 또는 값",
                }
            ),
        }

