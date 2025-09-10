from django.db import models

class Order(models.Model):
    order_id = models.CharField(max_length=100, unique=True)
    refund_requested = models.BooleanField(default=False)

    def __str__(self):
        return self.order_id


class UnhandledEmail(models.Model):
    subject = models.CharField(max_length=255)
    body = models.TextField()
    importance = models.CharField(
        max_length=20,
        choices=[("low", "Low"), ("medium", "Medium"), ("high", "High")],
        default="medium"
    )
    created_at = models.DateTimeField(auto_now_add=True)


class NotFoundRefund(models.Model):
    email = models.TextField()
    reason = models.CharField(max_length=255)  # e.g. "invalid order ID", "no ID provided"
    created_at = models.DateTimeField(auto_now_add=True)


class UserToken(models.Model):
    email = models.EmailField(unique=True)  # Gmail account manzili
    access_token = models.TextField()
    refresh_token = models.TextField(blank=True, null=True)  # refresh bo‘lmagan holatlar uchun
    token_expiry = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.email


class SentEmail(models.Model):
    to_email = models.EmailField()
    subject = models.CharField(max_length=255)
    body = models.TextField()
    sent_at = models.DateTimeField(auto_now_add=True)
    related_message_id = models.CharField(max_length=255, null=True, blank=True)  # Gmail xabari bilan bog'lash uchun
    response_type = models.CharField(
        max_length=20,
        choices=[("question", "Question"), ("refund", "Refund"), ("other", "Other")],
        default="other"
    )

    def __str__(self):
        return f"To: {self.to_email} | {self.subject}"
