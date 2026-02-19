from django.contrib import admin
from .models import ConsumptionLocation, ConsumptionRecord, ConsumptionDetail

@admin.register(ConsumptionLocation)
class ConsumptionLocationAdmin(admin.ModelAdmin):
    list_display = ('name', 'farm')
    search_fields = ('name', 'farm')

class ConsumptionDetailInline(admin.TabularInline):
    model = ConsumptionDetail
    fields = ('location', 'product', 'batch', 'quantity_solicited', 'quantity_returned', 'quantity_consumed')
    readonly_fields = ('quantity_consumed',)
    extra = 1

@admin.register(ConsumptionRecord)
class ConsumptionRecordAdmin(admin.ModelAdmin):
    list_display = ('id', 'date', 'pic_number', 'responsible', 'status')
    list_filter = ('status', 'date')
    search_fields = ('pic_number', 'traspaso_reference')
    inlines = [ConsumptionDetailInline]
