"""Public help page. Only totals per region and category leave the server: never a person, address or contact."""
from django.db.models import Count, Sum
from rest_framework import serializers as s
from rest_framework.decorators import api_view, authentication_classes, permission_classes, throttle_classes
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from .models import AssistanceRequest, HelpOffer, Region

class OfferThrottle(AnonRateThrottle):
    scope = "offer"

@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
def needs(request):
    rows = (AssistanceRequest.objects.filter(status="submitted").values("region", "category")
            .annotate(requests=Count("pk"), units=Sum("quantity")).order_by("region", "category"))
    centres = {r.name: (r.latitude, r.longitude) for r in Region.objects.filter(latitude__isnull=False)}
    return Response([{**r, "centre": centres.get(r["region"])} for r in rows])

class Offer(s.Serializer):
    region = s.CharField(max_length=80)
    category = s.CharField(max_length=80)
    name = s.CharField(max_length=80)
    contact = s.CharField(max_length=120)
    message = s.CharField(max_length=300, required=False, allow_blank=True)

@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
@throttle_classes([OfferThrottle])
def offer(request):
    form = Offer(data=request.data)
    form.is_valid(raise_exception=True)
    data = form.validated_data
    if not AssistanceRequest.objects.filter(status="submitted", region=data["region"], category=data["category"]).exists():
        raise ValidationError("no such open need")
    HelpOffer.objects.create(**data)
    return Response({"ok": True})

@api_view(["GET"])
def offers(request):
    u = request.user
    if u.role not in ("admin", "reviewer"):
        raise PermissionDenied()
    rows = HelpOffer.objects.all() if u.role == "admin" else HelpOffer.objects.filter(region=u.region)
    return Response(list(rows.order_by("-pk").values("region", "category", "name", "contact", "message", "created")[:100]))
