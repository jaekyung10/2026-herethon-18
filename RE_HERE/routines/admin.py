from django.contrib import admin
from .models import (
    RoutineRecord,
    EmotionTag,
)

admin.site.register(RoutineRecord)
admin.site.register(EmotionTag)

# Register your models here.
