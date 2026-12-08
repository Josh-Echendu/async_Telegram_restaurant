from django.contrib import admin

# Register your models here.

from .models import POSConfig, AuditInvoice
from django.utils.html import format_html


class POSConfigAdmin(admin.ModelAdmin):
    list_display = ('restaurant__name', 'brand', 'terminal_identifier', 'is_active', 'created_at')
    list_filter = ('brand', 'is_active', 'created_at')
    search_fields = ('restaurant__name', 'terminal_identifier')
    ordering = ('-created_at',)


class AuditInvoiceAdmin(admin.ModelAdmin):
    list_display = (
        'restaurant', 'status', 'get_billing_month', 
        'retainer_shortfall', 'total_amount_due', 'due_date'
    )

    # ✅ Custom method to display the month nicely
    @admin.display(description='Billing Month', ordering='month')
    def get_billing_month(self, obj):
        if obj.month:
            return obj.month.strftime('%B %Y') # Returns "December 2026"
        return "-"


admin.site.register(POSConfig, POSConfigAdmin)
admin.site.register(AuditInvoice, AuditInvoiceAdmin)
