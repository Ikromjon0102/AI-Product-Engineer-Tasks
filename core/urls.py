from django.urls import path
from . import views

# urlpatterns = [
#     path("connect/", views.connect_gmail, name="connect"),
#     path("disconnect/", views.disconnect_gmail, name="disconnect"),
#     path("oauth2callback", views.oauth2callback, name="oauth2callback"),
#     # path("test/", views.flow, name="flow"),
# ]


urlpatterns = [
    path("", views.home, name="home"),
    path("connect/", views.connect_gmail, name="connect"),
    path("oauth2callback/", views.oauth2callback, name="oauth2callback"),
    path("disconnect/", views.disconnect_gmail, name="disconnect"),
    path("fetch_emails/", views.fetch_emails, name="fetch_emails"),
]