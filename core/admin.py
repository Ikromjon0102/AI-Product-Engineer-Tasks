from django.contrib import admin
from .models import Order, UnhandledEmail, NotFoundRefund, UserToken, SentEmail


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("order_id", "refund_requested")
    search_fields = ("order_id",)
    list_filter = ("refund_requested",)


@admin.register(UnhandledEmail)
class UnhandledEmailAdmin(admin.ModelAdmin):
    list_display = ("subject", "importance", "created_at")
    search_fields = ("subject", "body")
    list_filter = ("importance", "created_at")


@admin.register(NotFoundRefund)
class NotFoundRefundAdmin(admin.ModelAdmin):
    list_display = ("reason", "created_at")
    search_fields = ("email", "reason")
    list_filter = ("created_at",)


@admin.register(UserToken)
class UserTokenAdmin(admin.ModelAdmin):
    list_display = ("email", "token_expiry", "created_at")
    search_fields = ("email",)
    list_filter = ("created_at",)


@admin.register(SentEmail)
class SentEmailAdmin(admin.ModelAdmin):
    list_display = ("to_email", "subject", "response_type", "sent_at")
    search_fields = ("to_email", "subject", "body")
    list_filter = ("response_type", "sent_at")
