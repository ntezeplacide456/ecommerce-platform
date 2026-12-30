# # from django.db import transaction
# # from django.utils import timezone
# # from rest_framework import status
# # from rest_framework.permissions import AllowAny, IsAuthenticated
# # from rest_framework.response import Response
# # from rest_framework.throttling import AnonRateThrottle, ScopedRateThrottle
# # from rest_framework.views import APIView
# # from rest_framework_simplejwt.serializers import TokenRefreshSerializer
# # from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
# # from rest_framework_simplejwt.tokens import RefreshToken
# # from rest_framework_simplejwt.views import TokenRefreshView

# # from apps.accounts.models import OneTimeToken, User
# # from apps.audit_logs.services import create_audit_log
# # from apps.authorization.services import get_user_access_payload

# # from .serializers import (
# #     ChangePasswordSerializer,
# #     EmailLoginSerializer,
# #     ForgotPasswordSerializer,
# #     RegistrationSerializer,
# #     ResendVerificationSerializer,
# #     ResetPasswordSerializer,
# #     VerifyEmailSerializer,
# # )
# # from .tasks import send_password_reset_email, send_verification_email


# # # class RegistrationThrottle(AnonRateThrottle):
# # #     rate = "5/hour"
# # class RegistrationThrottle(AnonRateThrottle):
# #     scope = "auth_register"



# # class RegisterView(APIView):
# #     permission_classes = [AllowAny]
# #     throttle_classes = [RegistrationThrottle]
# #     serializer_class = RegistrationSerializer

# #     def create(self, request, *args, **kwargs):
# #         serializer = self.get_serializer(data=request.data)
# #         serializer.is_valid(raise_exception=True)
# #         with transaction.atomic():
# #             user = serializer.save()
# #             token = OneTimeToken.issue(
# #                 user,
# #                 OneTimeToken.Purpose.EMAIL_VERIFICATION,
# #                 86400,
# #             )
# #             create_audit_log(
# #                 actor=user,
# #                 action="user.registered",
# #                 target=user,
# #                 new={"email_verified": False},
# #                 request=request,
# #             )
# #         send_verification_email.delay(user.email, token)
# #         return Response(
# #             {"detail": "Registration successful. Check your email for verification instructions."},
# #             status=status.HTTP_201_CREATED,
# #         )


# # class EmailLoginView(APIView):
# #     permission_classes = [AllowAny]
# #     throttle_classes = [ScopedRateThrottle]
# #     throttle_scope = "auth_login"

# #     def post(self, request):
# #         serializer = EmailLoginSerializer(data=request.data)
# #         if not serializer.is_valid():
# #             return Response(
# #                 {"detail": "Unable to log in with these credentials."},
# #                 status=status.HTTP_401_UNAUTHORIZED,
# #             )
# #         return Response(serializer.validated_data)


# # class RefreshView(TokenRefreshView):
# #     permission_classes = [AllowAny]
# #     throttle_classes = [ScopedRateThrottle]
# #     throttle_scope = "auth_refresh"

# #     def post(self, request, *args, **kwargs):
# #         serializer = TokenRefreshSerializer(data=request.data)
# #         serializer.is_valid(raise_exception=True)
# #         return Response(serializer.validated_data)


# # class LogoutView(APIView):
# #     permission_classes = [IsAuthenticated]

# #     def post(self, request):
# #         refresh = request.data.get("refresh")
# #         if not refresh:
# #             return Response(
# #                 {"detail": "Refresh token is required."}, status=status.HTTP_400_BAD_REQUEST
# #             )
# #         try:
# #             RefreshToken(refresh).blacklist()
# #         except Exception:
# #             return Response({"detail": "Token is invalid."}, status=status.HTTP_400_BAD_REQUEST)
# #         create_audit_log(
# #             actor=request.user,
# #             action="user.logged_out",
# #             target=request.user,
# #             request=request,
# #         )
# #         return Response({"detail": "Logged out."})


# # class VerifyEmailView(APIView):
# #     permission_classes = [AllowAny]
# #     throttle_classes = [ScopedRateThrottle]
# #     throttle_scope = "auth_verify"

# #     def post(self, request):
# #         serializer = VerifyEmailSerializer(data=request.data)
# #         serializer.is_valid(raise_exception=True)
# #         record = serializer.validated_data["token"]
# #         with transaction.atomic():
# #             record = OneTimeToken.objects.select_for_update().get(pk=record.pk)
# #             if not record.is_usable():
# #                 return Response({"detail": "Verification token is invalid or expired."}, status=400)
# #             record.used_at = timezone.now()
# #             record.save(update_fields=["used_at"])
# #             record.user.email_verified = True
# #             record.user.save(update_fields=["email_verified", "updated_at"])
# #             create_audit_log(
# #                 actor=record.user,
# #                 action="user.email_verified",
# #                 target=record.user,
# #                 new={"email_verified": True},
# #                 request=request,
# #             )
# #         return Response({"detail": "Email verified."})


# # class ResendVerificationView(APIView):
# #     permission_classes = [AllowAny]
# #     throttle_classes = [ScopedRateThrottle]
# #     throttle_scope = "auth_verify"

# #     def post(self, request):
# #         serializer = ResendVerificationSerializer(data=request.data)
# #         serializer.is_valid(raise_exception=True)
# #         email = User.objects.normalize_email_address(serializer.validated_data["email"])
# #         user = User.objects.filter(email__iexact=email).first()
# #         if user and not user.email_verified:
# #             token = OneTimeToken.issue(user, OneTimeToken.Purpose.EMAIL_VERIFICATION, 86400)
# #             send_verification_email.delay(user.email, token)
# #         return Response({"detail": "If eligible, a verification email will be sent."})


# # class ForgotPasswordView(APIView):
# #     permission_classes = [AllowAny]
# #     throttle_classes = [ScopedRateThrottle]
# #     throttle_scope = "auth_password"

# #     def post(self, request):
# #         serializer = ForgotPasswordSerializer(data=request.data)
# #         serializer.is_valid(raise_exception=True)
# #         email = User.objects.normalize_email_address(serializer.validated_data["email"])
# #         user = User.objects.filter(email__iexact=email, is_active=True).first()
# #         if user:
# #             token = OneTimeToken.issue(user, OneTimeToken.Purpose.PASSWORD_RESET, 3600)
# #             send_password_reset_email.delay(user.email, token)
# #         return Response({"detail": "If an account exists, password reset instructions were sent."})


# # class ResetPasswordView(APIView):
# #     permission_classes = [AllowAny]
# #     throttle_classes = [ScopedRateThrottle]
# #     throttle_scope = "auth_password"

# #     def post(self, request):
# #         serializer = ResetPasswordSerializer(data=request.data)
# #         serializer.is_valid(raise_exception=True)
# #         record = serializer.validated_data["record"]
# #         with transaction.atomic():
# #             record = (
# #                 OneTimeToken.objects.select_for_update().select_related("user").get(pk=record.pk)
# #             )
# #             if not record.is_usable():
# #                 return Response({"detail": "Reset token is invalid or expired."}, status=400)
# #             record.user.set_password(serializer.validated_data["password"])
# #             record.user.save(update_fields=["password", "updated_at"])
# #             record.used_at = timezone.now()
# #             record.save(update_fields=["used_at"])
# #             for outstanding in OutstandingToken.objects.filter(user=record.user):
# #                 BlacklistedToken.objects.get_or_create(token=outstanding)
# #             create_audit_log(
# #                 actor=record.user,
# #                 action="user.password_reset",
# #                 target=record.user,
# #                 new={"password_changed": True},
# #                 request=request,
# #             )
# #         return Response({"detail": "Password reset successful."})


# # class ChangePasswordView(APIView):
# #     permission_classes = [IsAuthenticated]
# #     throttle_classes = [ScopedRateThrottle]
# #     throttle_scope = "auth_password"

# #     def post(self, request):
# #         serializer = ChangePasswordSerializer(data=request.data, context={"request": request})
# #         serializer.is_valid(raise_exception=True)
# #         request.user.set_password(serializer.validated_data["password"])
# #         request.user.save(update_fields=["password", "updated_at"])
# #         for outstanding in OutstandingToken.objects.filter(user=request.user):
# #             BlacklistedToken.objects.get_or_create(token=outstanding)
# #         create_audit_log(
# #             actor=request.user,
# #             action="user.password_changed",
# #             target=request.user,
# #             new={"password_changed": True},
# #             request=request,
# #         )
# #         return Response({"detail": "Password changed."})


# # # class MeView(APIView):
# # #     permission_classes = [IsAuthenticated]

# # #     def get(self, request):
# # #         return Response(
# # #             {
# # #                 "id": str(request.user.id),
# # #                 "email": request.user.email,
# # #                 "first_name": request.user.first_name,
# # #                 "last_name": request.user.last_name,
# # #                 "email_verified": request.user.email_verified,
# # #                 "is_active": request.user.is_active,
# # #                 "date_joined": request.user.date_joined,
# # #             }
# # #         )
# # class MeView(APIView):
# #     permission_classes = [IsAuthenticated]

# #     def get(self, request):
# #         return Response(
# #             {
# #                 "id": str(request.user.id),
# #                 "email": request.user.email,
# #                 "first_name": request.user.first_name,
# #                 "last_name": request.user.last_name,
# #                 "email_verified": request.user.email_verified,
# #                 "is_active": request.user.is_active,
# #                 "date_joined": request.user.date_joined,
# #                 **get_user_access_payload(request.user),
# #             }
# #         )
# from django.db import transaction
# from django.utils import timezone
# from rest_framework import status
# from rest_framework.generics import CreateAPIView
# from rest_framework.permissions import AllowAny, IsAuthenticated
# from rest_framework.response import Response
# from rest_framework.throttling import AnonRateThrottle, ScopedRateThrottle
# from rest_framework.views import APIView
# from rest_framework_simplejwt.serializers import TokenRefreshSerializer
# from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
# from rest_framework_simplejwt.tokens import RefreshToken
# from rest_framework_simplejwt.views import TokenRefreshView

# from apps.accounts.models import OneTimeToken, User
# from apps.audit_logs.services import create_audit_log
# from apps.authorization.services import get_user_access_payload

# from .serializers import (
#     ChangePasswordSerializer,
#     EmailLoginSerializer,
#     ForgotPasswordSerializer,
#     RegistrationSerializer,
#     ResendVerificationSerializer,
#     ResetPasswordSerializer,
#     VerifyEmailSerializer,
# )
# from .tasks import send_password_reset_email, send_verification_email


# class RegistrationThrottle(AnonRateThrottle):
#     scope = "auth_register"


# class RegisterView(CreateAPIView):
#     permission_classes = [AllowAny]
#     throttle_classes = [RegistrationThrottle]
#     serializer_class = RegistrationSerializer

#     def get(self, request, *args, **kwargs):
#         # Enables HTML form rendering in DRF Browsable API
#         return Response({})

#     def create(self, request, *args, **kwargs):
#         serializer = self.get_serializer(data=request.data)
#         serializer.is_valid(raise_exception=True)
#         with transaction.atomic():
#             user = serializer.save()
#             token = OneTimeToken.issue(
#                 user,
#                 OneTimeToken.Purpose.EMAIL_VERIFICATION,
#                 86400,
#             )
#             create_audit_log(
#                 actor=user,
#                 action="user.registered",
#                 target=user,
#                 new={"email_verified": False},
#                 request=request,
#             )
#         send_verification_email.delay(user.email, token)
#         return Response(
#             {"detail": "Registration successful. Check your email for verification instructions."},
#             status=status.HTTP_201_CREATED,
#         )


# class EmailLoginView(APIView):
#     permission_classes = [AllowAny]
#     throttle_classes = [ScopedRateThrottle]
#     throttle_scope = "auth_login"

#     def post(self, request):
#         serializer = EmailLoginSerializer(data=request.data)
#         if not serializer.is_valid():
#             return Response(
#                 {"detail": "Unable to log in with these credentials."},
#                 status=status.HTTP_401_UNAUTHORIZED,
#             )
#         return Response(serializer.validated_data)


# class RefreshView(TokenRefreshView):
#     permission_classes = [AllowAny]
#     throttle_classes = [ScopedRateThrottle]
#     throttle_scope = "auth_refresh"

#     def post(self, request, *args, **kwargs):
#         serializer = TokenRefreshSerializer(data=request.data)
#         serializer.is_valid(raise_exception=True)
#         return Response(serializer.validated_data)


# class LogoutView(APIView):
#     permission_classes = [IsAuthenticated]

#     def post(self, request):
#         refresh = request.data.get("refresh")
#         if not refresh:
#             return Response(
#                 {"detail": "Refresh token is required."}, status=status.HTTP_400_BAD_REQUEST
#             )
#         try:
#             RefreshToken(refresh).blacklist()
#         except Exception:
#             return Response({"detail": "Token is invalid."}, status=status.HTTP_400_BAD_REQUEST)
#         create_audit_log(
#             actor=request.user,
#             action="user.logged_out",
#             target=request.user,
#             request=request,
#         )
#         return Response({"detail": "Logged out."})


# class VerifyEmailView(APIView):
#     permission_classes = [AllowAny]
#     throttle_classes = [ScopedRateThrottle]
#     throttle_scope = "auth_verify"

#     def post(self, request):
#         serializer = VerifyEmailSerializer(data=request.data)
#         serializer.is_valid(raise_exception=True)
#         record = serializer.validated_data["token"]
#         with transaction.atomic():
#             record = OneTimeToken.objects.select_for_update().get(pk=record.pk)
#             if not record.is_usable():
#                 return Response({"detail": "Verification token is invalid or expired."}, status=400)
#             record.used_at = timezone.now()
#             record.save(update_fields=["used_at"])
#             record.user.email_verified = True
#             record.user.save(update_fields=["email_verified", "updated_at"])
#             create_audit_log(
#                 actor=record.user,
#                 action="user.email_verified",
#                 target=record.user,
#                 new={"email_verified": True},
#                 request=request,
#             )
#         return Response({"detail": "Email verified."})


# class ResendVerificationView(APIView):
#     permission_classes = [AllowAny]
#     throttle_classes = [ScopedRateThrottle]
#     throttle_scope = "auth_verify"

#     def post(self, request):
#         serializer = ResendVerificationSerializer(data=request.data)
#         serializer.is_valid(raise_exception=True)
#         email = User.objects.normalize_email_address(serializer.validated_data["email"])
#         user = User.objects.filter(email__iexact=email).first()
#         if user and not user.email_verified:
#             token = OneTimeToken.issue(user, OneTimeToken.Purpose.EMAIL_VERIFICATION, 86400)
#             send_verification_email.delay(user.email, token)
#         return Response({"detail": "If eligible, a verification email will be sent."})


# class ForgotPasswordView(APIView):
#     permission_classes = [AllowAny]
#     throttle_classes = [ScopedRateThrottle]
#     throttle_scope = "auth_password"

#     def post(self, request):
#         serializer = ForgotPasswordSerializer(data=request.data)
#         serializer.is_valid(raise_exception=True)
#         email = User.objects.normalize_email_address(serializer.validated_data["email"])
#         user = User.objects.filter(email__iexact=email, is_active=True).first()
#         if user:
#             token = OneTimeToken.issue(user, OneTimeToken.Purpose.PASSWORD_RESET, 3600)
#             send_password_reset_email.delay(user.email, token)
#         return Response({"detail": "If an account exists, password reset instructions were sent."})


# class ResetPasswordView(APIView):
#     permission_classes = [AllowAny]
#     throttle_classes = [ScopedRateThrottle]
#     throttle_scope = "auth_password"

#     def post(self, request):
#         serializer = ResetPasswordSerializer(data=request.data)
#         serializer.is_valid(raise_exception=True)
#         record = serializer.validated_data["record"]
#         with transaction.atomic():
#             record = (
#                 OneTimeToken.objects.select_for_update().select_related("user").get(pk=record.pk)
#             )
#             if not record.is_usable():
#                 return Response({"detail": "Reset token is invalid or expired."}, status=400)
#             record.user.set_password(serializer.validated_data["password"])
#             record.user.save(update_fields=["password", "updated_at"])
#             record.used_at = timezone.now()
#             record.save(update_fields=["used_at"])
#             for outstanding in OutstandingToken.objects.filter(user=record.user):
#                 BlacklistedToken.objects.get_or_create(token=outstanding)
#             create_audit_log(
#                 actor=record.user,
#                 action="user.password_reset",
#                 target=record.user,
#                 new={"password_changed": True},
#                 request=request,
#             )
#         return Response({"detail": "Password reset successful."})


# class ChangePasswordView(APIView):
#     permission_classes = [IsAuthenticated]
#     throttle_classes = [ScopedRateThrottle]
#     throttle_scope = "auth_password"

#     def post(self, request):
#         serializer = ChangePasswordSerializer(data=request.data, context={"request": request})
#         serializer.is_valid(raise_exception=True)
#         request.user.set_password(serializer.validated_data["password"])
#         request.user.save(update_fields=["password", "updated_at"])
#         for outstanding in OutstandingToken.objects.filter(user=request.user):
#             BlacklistedToken.objects.get_or_create(token=outstanding)
#         create_audit_log(
#             actor=request.user,
#             action="user.password_changed",
#             target=request.user,
#             new={"password_changed": True},
#             request=request,
#         )
#         return Response({"detail": "Password changed."})


# class MeView(APIView):
#     permission_classes = [IsAuthenticated]

#     def get(self, request):
#         return Response(
#             {
#                 "id": str(request.user.id),
#                 "email": request.user.email,
#                 "first_name": request.user.first_name,
#                 "last_name": request.user.last_name,
#                 "email_verified": request.user.email_verified,
#                 "is_active": request.user.is_active,
#                 "date_joined": request.user.date_joined,
#                 **get_user_access_payload(request.user),
#             }
#         )
from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.generics import CreateAPIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle, ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView

from apps.accounts.models import OneTimeToken, User
from apps.audit_logs.services import create_audit_log
from apps.authorization.services import get_user_access_payload

from .serializers import (
    ChangePasswordSerializer,
    EmailLoginSerializer,
    ForgotPasswordSerializer,
    RegistrationSerializer,
    ResendVerificationSerializer,
    ResetPasswordSerializer,
    VerifyEmailSerializer,
)
from .tasks import send_password_reset_email, send_verification_email


class RegistrationThrottle(AnonRateThrottle):
    scope = "auth_register"
class RegisterView(CreateAPIView):
    permission_classes = [AllowAny]
    throttle_classes = [RegistrationThrottle]
    serializer_class = RegistrationSerializer

    def get(self, request, *args, **kwargs):
        return Response({})

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            print("REGISTER 400 ERRORS:", serializer.errors, flush=True)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        with transaction.atomic():
            user = serializer.save()
            token = OneTimeToken.issue(
                user, OneTimeToken.Purpose.EMAIL_VERIFICATION, 86400
            )
            create_audit_log(
                actor=user,
                action="user.registered",
                target=user,
                new={"email_verified": False},
                request=request,
            )
        send_verification_email.delay(user.email, token)
        return Response(
            {"detail": "Registration successful. Check your email for verification instructions."},
            status=status.HTTP_201_CREATED,
        )

# class RegisterView(CreateAPIView):
#     permission_classes = [AllowAny]
#     throttle_classes = [RegistrationThrottle]
#     serializer_class = RegistrationSerializer

#     def get(self, request, *args, **kwargs):
#         # Enables DRF Browsable API HTML form on GET
#         return Response({})

#     def create(self, request, *args, **kwargs):
#         serializer = self.get_serializer(data=request.data)
#         serializer.is_valid(raise_exception=True)

#         with transaction.atomic():
#             user = serializer.save()
#             token = OneTimeToken.issue(
#                 user,
#                 OneTimeToken.Purpose.EMAIL_VERIFICATION,
#                 86400,
#             )
#             create_audit_log(
#                 actor=user,
#                 action="user.registered",
#                 target=user,
#                 new={"email_verified": False},
#                 request=request,
#             )

#         # Dispatch email outside the DB transaction so a broker hiccup cannot
#         # roll back the user creation.
#         transaction.on_commit(
#             lambda: send_verification_email.delay(user.email, token)
#         )

#         return Response(
#             {"detail": "Registration successful. Check your email for verification instructions."},
#             status=status.HTTP_201_CREATED,
#         )


class EmailLoginView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth_login"

    def post(self, request):
        serializer = EmailLoginSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {"detail": "Unable to log in with these credentials."},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        return Response(serializer.validated_data)


class RefreshView(TokenRefreshView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth_refresh"

    def post(self, request, *args, **kwargs):
        serializer = TokenRefreshSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(serializer.validated_data)


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh = request.data.get("refresh")
        if not refresh:
            return Response(
                {"detail": "Refresh token is required."}, status=status.HTTP_400_BAD_REQUEST
            )
        try:
            RefreshToken(refresh).blacklist()
        except Exception:
            return Response({"detail": "Token is invalid."}, status=status.HTTP_400_BAD_REQUEST)
        create_audit_log(
            actor=request.user,
            action="user.logged_out",
            target=request.user,
            request=request,
        )
        return Response({"detail": "Logged out."})


class VerifyEmailView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth_verify"

    def post(self, request):
        serializer = VerifyEmailSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        record = serializer.validated_data["token"]
        with transaction.atomic():
            record = OneTimeToken.objects.select_for_update().get(pk=record.pk)
            if not record.is_usable():
                return Response(
                    {"detail": "Verification token is invalid or expired."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            record.used_at = timezone.now()
            record.save(update_fields=["used_at"])
            record.user.email_verified = True
            record.user.save(update_fields=["email_verified", "updated_at"])
            create_audit_log(
                actor=record.user,
                action="user.email_verified",
                target=record.user,
                new={"email_verified": True},
                request=request,
            )
        return Response({"detail": "Email verified."})


class ResendVerificationView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth_verify"

    def post(self, request):
        serializer = ResendVerificationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = User.objects.normalize_email_address(serializer.validated_data["email"])
        user = User.objects.filter(email__iexact=email).first()
        if user and not user.email_verified:
            token = OneTimeToken.issue(
                user, OneTimeToken.Purpose.EMAIL_VERIFICATION, 86400
            )
            transaction.on_commit(
                lambda: send_verification_email.delay(user.email, token)
            )
        return Response({"detail": "If eligible, a verification email will be sent."})


class ForgotPasswordView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth_password"

    def post(self, request):
        serializer = ForgotPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = User.objects.normalize_email_address(serializer.validated_data["email"])
        user = User.objects.filter(email__iexact=email, is_active=True).first()
        if user:
            token = OneTimeToken.issue(
                user, OneTimeToken.Purpose.PASSWORD_RESET, 3600
            )
            transaction.on_commit(
                lambda: send_password_reset_email.delay(user.email, token)
            )
        return Response(
            {"detail": "If an account exists, password reset instructions were sent."}
        )


class ResetPasswordView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth_password"

    def post(self, request):
        serializer = ResetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        record = serializer.validated_data["record"]
        with transaction.atomic():
            record = (
                OneTimeToken.objects.select_for_update()
                .select_related("user")
                .get(pk=record.pk)
            )
            if not record.is_usable():
                return Response(
                    {"detail": "Reset token is invalid or expired."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            record.user.set_password(serializer.validated_data["password"])
            record.user.save(update_fields=["password", "updated_at"])
            record.used_at = timezone.now()
            record.save(update_fields=["used_at"])
            for outstanding in OutstandingToken.objects.filter(user=record.user):
                BlacklistedToken.objects.get_or_create(token=outstanding)
            create_audit_log(
                actor=record.user,
                action="user.password_reset",
                target=record.user,
                new={"password_changed": True},
                request=request,
            )
        return Response({"detail": "Password reset successful."})


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth_password"

    def post(self, request):
        serializer = ChangePasswordSerializer(
            data=request.data, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data["password"])
        request.user.save(update_fields=["password", "updated_at"])
        for outstanding in OutstandingToken.objects.filter(user=request.user):
            BlacklistedToken.objects.get_or_create(token=outstanding)
        create_audit_log(
            actor=request.user,
            action="user.password_changed",
            target=request.user,
            new={"password_changed": True},
            request=request,
        )
        return Response({"detail": "Password changed."})


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(
            {
                "id": str(request.user.id),
                "email": request.user.email,
                "first_name": request.user.first_name,
                "last_name": request.user.last_name,
                "email_verified": request.user.email_verified,
                "is_active": request.user.is_active,
                "date_joined": request.user.date_joined,
                **get_user_access_payload(request.user),
            }
        )