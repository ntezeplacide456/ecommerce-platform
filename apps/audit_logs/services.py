from .models import AuditLog


def create_audit_log(
    *, actor=None, business=None, action, target, previous=None, new=None, request=None
):
    request_id = getattr(request, "request_id", "") if request else ""
    ip_address = None
    user_agent = ""
    if request:
        ip_address = request.META.get("REMOTE_ADDR")
        user_agent = request.META.get("HTTP_USER_AGENT", "")[:512]
    return AuditLog.objects.create(
        actor=actor,
        business=business,
        action=action,
        target_type=target.__class__.__name__,
        target_id=str(target.pk),
        previous_values=previous or {},
        new_values=new or {},
        request_id=request_id,
        ip_address=ip_address,
        user_agent=user_agent,
    )
