from django import forms

from .models import Routine


class RoutineForm(forms.ModelForm):
    class Meta:
        model = Routine
        fields = [
            "title",
            "start_time",
            "end_time",
        ]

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
            "end_time": forms.TimeInput(
                attrs={
                    "type": "time",
                }
            ),
        }