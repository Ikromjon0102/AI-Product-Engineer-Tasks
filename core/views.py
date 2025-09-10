from google_auth_oauthlib.flow import Flow
from django.shortcuts import render, redirect
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials
from django.conf import settings
from .models import UserToken, UnhandledEmail, Order, NotFoundRefund
from .utils import extract_order_id, send_email
from .rag import rag_answer


def home(request):
    return render(request, "home.html")


flow = Flow.from_client_secrets_file(
    "static/credentials.json",
    scopes=[
        "https://www.googleapis.com/auth/gmail.readonly",
        "https://www.googleapis.com/auth/gmail.send",
    ],
    redirect_uri="http://127.0.0.1:8000/oauth2callback"
)


def connect_gmail(request):
    authorization_url, state = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent"
    )
    request.session["state"] = state
    return redirect(authorization_url)

def oauth2callback(request):
    state = request.session["state"]
    flow.fetch_token(authorization_response=request.build_absolute_uri())
    credentials = flow.credentials

    email = _get_user_email(credentials)

    # Tokenni DBga saqlaymiz
    UserToken.objects.update_or_create(
        email=email,
        defaults={
            "access_token": credentials.token,
            "refresh_token": credentials.refresh_token,
            "token_expiry": credentials.expiry,
        }
    )

    # Sessionga foydalanuvchining emailini yozamiz
    request.session["connected_email"] = email

    # return HttpResponse(f"Gmail account connected: {email}")
    return redirect("home")


def disconnect_gmail(request):
    email = request.session.get("connected_email")
    exists_before = bool(request.session.keys())
    UserToken.objects.filter(email=email).delete()
    request.session.flush()
    exists_after = bool(request.session.keys())
    # return HttpResponse(f"Disconnected {email}. session had keys before? {exists_before}. after? {exists_after}")
    return redirect("home")



def classify_email(subject, body):
    """Oddiy klassifikatsiya: refund / question / other"""
    text = (subject + " " + body).lower()
    if "refund" in text or "order" in text:
        return "Refund"
    elif "?" in text or any(q in text for q in ["how", "what", "when", "where", "why"]):
        return "Question"
    else:
        return "Other"

#
# def fetch_emails(request):
#     email = request.session.get("connected_email")
#     if not email:
#         return render(request, "emails.html", {"error": "No connected Gmail account found."})
#
#     token = UserToken.objects.filter(email=email).first()
#     if not token:
#         return render(request, "emails.html", {"error": "Token not found in DB."})
#
#     creds = Credentials(
#         token=token.access_token,
#         refresh_token=token.refresh_token,
#         token_uri="https://oauth2.googleapis.com/token",
#         client_id=settings.GOOGLE_CLIENT_ID,
#         client_secret=settings.GOOGLE_CLIENT_SECRET,
#     )
#
#     service = build("gmail", "v1", credentials=creds)
#     results = service.users().messages().list(userId="me", maxResults=5).execute()
#     messages = results.get("messages", [])
#
#     emails = []
#     for msg in messages:
#         msg_data = service.users().messages().get(userId="me", id=msg["id"]).execute()
#         headers = msg_data["payload"].get("headers", [])
#         subject = next((h["value"] for h in headers if h["name"] == "Subject"), "")
#         snippet = msg_data.get("snippet", "")
#
#         classification = classify_email(subject, snippet)
#
#         email_info = {
#             "id": msg["id"],
#             "subject": subject,
#             "snippet": snippet,
#             "classification": classification,
#             "answer": None
#         }
#
#         # Question → RAG
#         if classification == "Question":
#             answer = rag_answer(snippet or subject)
#             if answer:
#                 email_info["answer"] = answer
#             else:
#                 UnhandledEmail.objects.create(
#                     subject=subject,
#                     body=snippet,
#                     importance="high"
#                 )
#
#         # Other → DB ga yozamiz
#         elif classification == "Other":
#             UnhandledEmail.objects.create(
#                 subject=subject,
#                 body=snippet,
#                 importance="low"
#             )
#
#         # Refund → hozircha faqat belgilanadi (keyingi bosqichda DB va javob flow qo‘shamiz)
#         elif classification == "Refund":
#             email_info["answer"] = "Refund request detected (processing logic to be added)."
#
#         emails.append(email_info)
#
#     return render(request, "emails.html", {"emails": emails, "connected_email": email})
#
# def fetch_emails(request):
#     email = request.session.get("connected_email")
#
#     if not email:
#         return render(request, "emails.html", {"error": "No connected Gmail account found."})
#
#     token = UserToken.objects.filter(email=email).first()
#     if not token:
#         return render(request, "emails.html", {"error": "Token not found in DB."})
#
#     creds = Credentials(
#         token=token.access_token,
#         refresh_token=token.refresh_token,
#         token_uri="https://oauth2.googleapis.com/token",
#         client_id=settings.GOOGLE_CLIENT_ID,
#         client_secret=settings.GOOGLE_CLIENT_SECRET,
#     )
#
#     service = build("gmail", "v1", credentials=creds)
#     results = service.users().messages().list(userId="me", maxResults=5).execute()
#     messages = results.get("messages", [])
#
#     emails = []
#     for msg in messages:
#         msg_data = service.users().messages().get(userId="me", id=msg["id"]).execute()
#         headers = msg_data["payload"].get("headers", [])
#         subject = next((h["value"] for h in headers if h["name"] == "Subject"), "")
#         snippet = msg_data.get("snippet", "")
#
#         classification = classify_email(subject, snippet)
#         email_info = {
#             "id": msg["id"],
#             "subject": subject,
#             "snippet": snippet,
#             "classification": classification,
#             "answer": None
#         }
#
#         # Question → RAG
#         if classification == "Question":
#             answer = rag_answer(snippet or subject)
#             if answer:
#                 email_info["answer"] = answer
#             else:
#                 UnhandledEmail.objects.create(
#                     subject=subject,
#                     body=snippet,
#                     importance="high"
#                 )
#
#         # Refund → Order tekshirish
#         elif classification == "Refund":
#             order_id = extract_order_id(subject + " " + snippet)
#             if not order_id:
#                 email_info["answer"] = "Please provide your order ID."
#                 send_email(
#                     to_email=email,  # foydalanuvchi accounti
#                     subject="Refund Request",
#                     message_text="Please provide your order ID so we can process your refund.",
#                     user_email=request.session["connected_email"]
#                 )
#             else:
#                 order = Order.objects.filter(order_id=order_id).first()
#                 if order:
#                     order.refund_requested = True
#                     order.save()
#                     email_info["answer"] = f"Refund for order {order_id} will be processed within 3 days."
#                     send_email(
#                         to_email=email,
#                         subject="Refund Confirmation",
#                         message_text=f"Refund for order {order_id} will be processed within 3 days.",
#                         user_email=request.session["connected_email"]
#                     )
#                 else:
#                     NotFoundRefund.objects.create(
#                         email=subject + " " + snippet,
#                         reason=f"Invalid order ID: {order_id}"
#                     )
#                     email_info["answer"] = f"Order ID {order_id} is invalid."
#                     send_email(
#                         to_email=email,
#                         subject="Refund Request",
#                         message_text=f"Order ID {order_id} is invalid. Please check again.",
#                         user_email=request.session["connected_email"]
#                     )
#
#         # Other → DB ga yozamiz
#         elif classification == "Other":
#             UnhandledEmail.objects.create(
#                 subject=subject,
#                 body=snippet,
#                 importance="low"
#             )
#
#         emails.append(email_info)
#
#     return render(request, "emails.html", {"emails": emails, "connected_email": email})


#
# def fetch_emails(request):
#     email = request.session.get("connected_email")
#     if not email:
#         return render(request, "emails.html", {"error": "No connected Gmail account found."})
#
#     token = UserToken.objects.filter(email=email).first()
#     if not token:
#         return render(request, "emails.html", {"error": "Token not found in DB."})
#
#     creds = Credentials(
#         token=token.access_token,
#         refresh_token=token.refresh_token,
#         token_uri="https://oauth2.googleapis.com/token",
#         client_id=settings.GOOGLE_CLIENT_ID,
#         client_secret=settings.GOOGLE_CLIENT_SECRET,
#     )
#
#     service = build("gmail", "v1", credentials=creds)
#     results = service.users().messages().list(userId="me", maxResults=5).execute()
#     messages = results.get("messages", [])
#
#     emails = []
#     for msg in messages:
#         msg_data = service.users().messages().get(userId="me", id=msg["id"]).execute()
#         headers = msg_data["payload"].get("headers", [])
#
#         subject = next((h["value"] for h in headers if h["name"] == "Subject"), "")
#         sender = next((h["value"] for h in headers if h["name"] == "From"), None)
#         snippet = msg_data.get("snippet", "")
#
#         classification = classify_email(subject, snippet)
#         email_info = {
#             "id": msg["id"],
#             "subject": subject,
#             "snippet": snippet,
#             "classification": classification,
#             "answer": None
#         }
#
#         # Question → RAG
#         if classification == "Question":
#             answer = rag_answer(snippet or subject)
#             if answer:
#                 email_info["answer"] = answer
#                 if sender:
#                     send_email(
#                         to_email=sender,
#                         subject="Answer to your question",
#                         message_text=answer,
#                         user_email=request.session["connected_email"]
#                     )
#             else:
#                 UnhandledEmail.objects.create(
#                     subject=subject,
#                     body=snippet,
#                     importance="high"
#                 )
#
#         # Refund → Order tekshirish
#         elif classification == "Refund":
#             order_id = extract_order_id(subject + " " + snippet)
#
#             if not order_id:
#                 email_info["answer"] = "Please provide your order ID."
#                 if sender:
#                     send_email(
#                         to_email=sender,
#                         subject="Refund Request",
#                         message_text="Please provide your order ID so we can process your refund.",
#                         user_email=request.session["connected_email"],
#                         response_type="refund",
#                         related_id=msg["id"]
#                     )
#
#             else:
#                 order = Order.objects.filter(order_id=order_id).first()
#                 if order:
#                     order.refund_requested = True
#                     order.save()
#
#                     email_info["answer"] = f"Refund for order {order_id} will be processed within 3 days."
#                     if sender:
#                         send_email(
#                             to_email=sender,
#                             subject="Refund Confirmation",
#                             message_text=f"Refund for order {order_id} will be processed within 3 days.",
#                             user_email=request.session["connected_email"],
#                             response_type="refund",
#                             related_id=msg["id"]
#                         )
#
#                 else:
#                     # Agar order topilmasa → NotFoundRefund ga yozamiz
#                     NotFoundRefund.objects.create(
#                         email=subject + " " + snippet,
#                         reason=f"Invalid order ID: {order_id}"
#                     )
#
#                     email_info["answer"] = f"Order ID {order_id} is invalid."
#                     if sender:
#                         send_email(
#                             to_email=sender,
#                             subject="Refund Request",
#                             message_text=f"Order ID {order_id} is invalid. Please check again.",
#                             user_email=request.session["connected_email"],
#                             response_type="refund",
#                             related_id=msg["id"]
#                         )
#
#         # Other → DB ga yozamiz
#         elif classification == "Other":
#             UnhandledEmail.objects.create(
#                 subject=subject,
#                 body=snippet,
#                 importance="low"
#             )
#
#         emails.append(email_info)
#
#     return render(request, "emails.html", {"emails": emails, "connected_email": email})


# def fetch_emails(request):
#     email = request.session.get("connected_email")
#     if not email:
#         return render(request, "emails.html", {"error": "No connected Gmail account found."})
#
#     token = UserToken.objects.filter(email=email).first()
#     if not token:
#         return render(request, "emails.html", {"error": "Token not found in DB."})
#
#     creds = Credentials(
#         token=token.access_token,
#         refresh_token=token.refresh_token,
#         token_uri="https://oauth2.googleapis.com/token",
#         client_id=settings.GOOGLE_CLIENT_ID,
#         client_secret=settings.GOOGLE_CLIENT_SECRET,
#     )
#
#     service = build("gmail", "v1", credentials=creds)
#     results = service.users().messages().list(userId="me", maxResults=5).execute()
#     messages = results.get("messages", [])
#
#     emails = []
#     for msg in messages:
#         msg_data = service.users().messages().get(userId="me", id=msg["id"]).execute()
#         headers = msg_data["payload"].get("headers", [])
#
#         subject = next((h["value"] for h in headers if h["name"] == "Subject"), "")
#         sender = next((h["value"] for h in headers if h["name"] == "From"), None)
#         snippet = msg_data.get("snippet", "")
#
#         classification = classify_email(subject, snippet)
#         email_info = {
#             "id": msg["id"],
#             "subject": subject,
#             "snippet": snippet,
#             "classification": classification,
#             "answer": None
#         }
#
#         # Question → RAG
#         if classification == "Question":
#             answer = rag_answer(snippet or subject)
#             if answer:
#                 email_info["answer"] = answer
#                 if sender:
#                     send_email(
#                         to_email=sender,
#                         subject="Answer to your question",
#                         message_text=answer,
#                         user_email=request.session["connected_email"],
#                         response_type="question",
#                         related_id=msg["id"]
#                     )
#             else:
#                 UnhandledEmail.objects.create(
#                     subject=subject,
#                     body=snippet,
#                     importance="high"
#                 )
#
#         # Refund → Order tekshirish
#         elif classification == "Refund":
#             order_id = extract_order_id(subject + " " + snippet)
#
#             if not order_id:
#                 email_info["answer"] = "Please provide your order ID."
#                 if sender:
#                     send_email(
#                         to_email=sender,
#                         subject="Refund Request",
#                         message_text="Please provide your order ID so we can process your refund.",
#                         user_email=request.session["connected_email"],
#                         response_type="refund",
#                         related_id=msg["id"]
#                     )
#
#             else:
#                 order = Order.objects.filter(order_id=order_id).first()
#                 if order:
#                     order.refund_requested = True
#                     order.save()
#
#                     email_info["answer"] = f"Refund for order {order_id} will be processed within 3 days."
#                     if sender:
#                         send_email(
#                             to_email=sender,
#                             subject="Refund Confirmation",
#                             message_text=f"Refund for order {order_id} will be processed within 3 days.",
#                             user_email=request.session["connected_email"],
#                             response_type="refund",
#                             related_id=msg["id"]
#                         )
#
#                 else:
#                     # Agar order topilmasa → NotFoundRefund ga yozamiz
#                     NotFoundRefund.objects.create(
#                         email=subject + " " + snippet,
#                         reason=f"Invalid order ID: {order_id}"
#                     )
#
#                     email_info["answer"] = f"Order ID {order_id} is invalid."
#                     if sender:
#                         send_email(
#                             to_email=sender,
#                             subject="Refund Request",
#                             message_text=f"Order ID {order_id} is invalid. Please check again.",
#                             user_email=request.session["connected_email"],
#                             response_type="refund",
#                             related_id=msg["id"]
#                         )
#
#         # Other → DB ga yozamiz
#         elif classification == "Other":
#             UnhandledEmail.objects.create(
#                 subject=subject,
#                 body=snippet,
#                 importance="low"
#             )
#
#         emails.append(email_info)
#
#     return render(request, "emails.html", {"emails": emails, "connected_email": email})


from django.shortcuts import render
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials
from django.conf import settings
from .models import UserToken, UnhandledEmail, Order, NotFoundRefund
from .utils import extract_order_id, send_email
from .rag import rag_answer


def fetch_emails(request):
    email = request.session.get("connected_email")
    if not email:
        return render(request, "emails.html", {"error": "No connected Gmail account found."})

    token = UserToken.objects.filter(email=email).first()
    if not token:
        return render(request, "emails.html", {"error": "Token not found in DB."})

    creds = Credentials(
        token=token.access_token,
        refresh_token=token.refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=settings.GOOGLE_CLIENT_ID,
        client_secret=settings.GOOGLE_CLIENT_SECRET,
    )

    service = build("gmail", "v1", credentials=creds)
    results = service.users().messages().list(userId="me", maxResults=5).execute()
    messages = results.get("messages", [])

    emails = []
    for msg in messages:
        msg_data = service.users().messages().get(userId="me", id=msg["id"]).execute()
        headers = msg_data["payload"].get("headers", [])

        subject = next((h["value"] for h in headers if h["name"] == "Subject"), "")
        sender = next((h["value"] for h in headers if h["name"] == "From"), None)
        recipient = next((h["value"] for h in headers if h["name"] == "To"), None)
        snippet = msg_data.get("snippet", "")

        classification = classify_email(subject, snippet)

        email_info = {
            "id": msg["id"],
            "subject": subject,
            "sender": sender,
            "recipient": recipient,
            "snippet": snippet,
            "classification": classification,
            "answer": None
        }

        # Question → RAG
        if classification == "Question":
            answer = rag_answer(snippet or subject)
            if answer:
                email_info["answer"] = answer
                if sender:
                    send_email(
                        to_email=sender,
                        subject="Answer to your question",
                        message_text=answer,
                        user_email=request.session["connected_email"],
                        response_type="question",
                        related_id=msg["id"]
                    )
            else:
                UnhandledEmail.objects.create(
                    subject=subject,
                    body=snippet,
                    importance="high"
                )

        # Refund → Order tekshirish
        elif classification == "Refund":
            order_id = extract_order_id(subject + " " + snippet)

            if not order_id:
                email_info["answer"] = "Please provide your order ID."
                if sender:
                    send_email(
                        to_email=sender,
                        subject="Refund Request",
                        message_text="Please provide your order ID so we can process your refund.",
                        user_email=request.session["connected_email"],
                        response_type="refund",
                        related_id=msg["id"]
                    )

            else:
                order = Order.objects.filter(order_id=order_id).first()
                if order:
                    order.refund_requested = True
                    order.save()

                    email_info["answer"] = f"Refund for order {order_id} will be processed within 3 days."
                    if sender:
                        send_email(
                            to_email=sender,
                            subject="Refund Confirmation",
                            message_text=f"Refund for order {order_id} will be processed within 3 days.",
                            user_email=request.session["connected_email"],
                            response_type="refund",
                            related_id=msg["id"]
                        )

                else:
                    NotFoundRefund.objects.create(
                        email=subject + " " + snippet,
                        reason=f"Invalid order ID: {order_id}"
                    )

                    email_info["answer"] = f"Order ID {order_id} is invalid."
                    if sender:
                        send_email(
                            to_email=sender,
                            subject="Refund Request",
                            message_text=f"Order ID {order_id} is invalid. Please check again.",
                            user_email=request.session["connected_email"],
                            response_type="refund",
                            related_id=msg["id"]
                        )

        # Other → DB ga yozamiz
        elif classification == "Other":
            UnhandledEmail.objects.create(
                subject=subject,
                body=snippet,
                importance="low"
            )

        emails.append(email_info)

    return render(request, "emails.html", {"emails": emails, "connected_email": email})


def _get_user_email(credentials):
    """Helper funksiya: token orqali foydalanuvchi Gmail manzilini olish"""
    service = build("gmail", "v1", credentials=credentials)
    profile = service.users().getProfile(userId="me").execute()
    return profile["emailAddress"]

#
# def classify_email(subject, body):
#     """Xatni klassifikatsiya qilish"""
#     text = (subject + " " + body).lower()
#     if "refund" in text or "order" in text:
#         return "Refund related"
#     elif "?" in text:
#         return "Question"
#     else:
#         return "Other"

