from rest_framework import serializers

from . import content as C
from .models import Resume, ResumeVersion, Template


class TemplateSerializer(serializers.ModelSerializer):
    style = serializers.SerializerMethodField()

    class Meta:
        model = Template
        fields = ["slug", "name", "category", "description", "best_for", "readability_notes", "ats_notes", "style"]

    def get_style(self, obj) -> dict:
        return C.effective_style(obj.style, None)


class ResumeListSerializer(serializers.ModelSerializer):
    """List/update representation. Pass context {"with_content": True} to embed
    content (used for thumbnails); expects the queryset annotations and the
    sections prefetch from ResumeViewSet.get_queryset to avoid N+1 queries."""

    template = serializers.SlugRelatedField(slug_field="slug", queryset=Template.objects.filter(is_active=True))
    design = serializers.JSONField(required=False)
    style = serializers.SerializerMethodField()
    latest_version = serializers.SerializerMethodField()
    section_count = serializers.IntegerField(read_only=True)
    latest_score = serializers.SerializerMethodField()
    completion = serializers.SerializerMethodField()

    class Meta:
        model = Resume
        fields = [
            "id",
            "title",
            "target_role",
            "template",
            "design",
            "style",
            "status",
            "source",
            "revision",
            "copied_from",
            "latest_version",
            "section_count",
            "latest_score",
            "completion",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "source", "revision", "copied_from", "created_at", "updated_at"]

    def validate_design(self, value):
        return C.normalize_design(value)

    def get_style(self, obj) -> dict:
        return obj.style

    def get_latest_version(self, obj):
        if hasattr(obj, "lv_id"):
            if obj.lv_id is None:
                return None
            return {"id": obj.lv_id, "number": obj.lv_number, "created_at": obj.lv_created, "reason": obj.lv_reason}
        v = obj.versions.order_by("-number").first()
        return {"id": v.pk, "number": v.number, "created_at": v.created_at, "reason": v.reason} if v else None

    def get_latest_score(self, obj):
        if hasattr(obj, "ls_id"):
            return {"report_id": obj.ls_id, "quality_score": obj.ls_score} if obj.ls_id else None
        from apps.intelligence.models import AnalysisReport

        r = (
            AnalysisReport.objects.filter(resume=obj, kind="health")
            .order_by("-created_at")
            .only("quality_score", "id")
            .first()
        )
        return {"report_id": r.pk, "quality_score": r.quality_score} if r else None

    def get_completion(self, obj) -> dict:
        return C.completion(obj.get_content())

    def to_representation(self, instance):
        data = super().to_representation(instance)
        if self.context.get("with_content") and "content" not in data:
            data["content"] = instance.get_content()
        return data


class ResumeDetailSerializer(ResumeListSerializer):
    content = serializers.SerializerMethodField()

    class Meta(ResumeListSerializer.Meta):
        fields = ResumeListSerializer.Meta.fields + ["content"]

    def get_content(self, obj):
        return obj.get_content()


class ResumeCreateSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=120)
    target_role = serializers.CharField(max_length=120, required=False, allow_blank=True, default="")
    template = serializers.SlugField(required=False, default="clarity")
    layout = serializers.ChoiceField(choices=["standard", "fresher"], required=False, default="standard")


class ContentUpdateSerializer(serializers.Serializer):
    revision = serializers.IntegerField(min_value=0)
    content = serializers.JSONField()
    force = serializers.BooleanField(required=False, default=False)

    def validate_content(self, value):
        return C.normalize_content(value)


class DuplicateSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=120)
    target_role = serializers.CharField(max_length=120, required=False, allow_blank=True, default="")


class VersionSerializer(serializers.ModelSerializer):
    reason_label = serializers.CharField(source="get_reason_display", read_only=True)

    class Meta:
        model = ResumeVersion
        fields = [
            "id",
            "number",
            "label",
            "change_summary",
            "reason",
            "reason_label",
            "template_slug",
            "design",
            "created_at",
        ]


class VersionDetailSerializer(VersionSerializer):
    class Meta(VersionSerializer.Meta):
        fields = VersionSerializer.Meta.fields + ["content"]


class VersionCreateSerializer(serializers.Serializer):
    label = serializers.CharField(max_length=120, required=False, allow_blank=True, default="")
    change_summary = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")


class ExportSerializer(serializers.Serializer):
    format = serializers.ChoiceField(choices=["pdf", "docx"], default="pdf")


class FromExampleSerializer(serializers.Serializer):
    slug = serializers.SlugField()
    title = serializers.CharField(max_length=120, required=False, allow_blank=True, default="")
    template = serializers.SlugField(required=False, allow_blank=True, default="")


class KeywordsSerializer(serializers.Serializer):
    job_description = serializers.CharField(min_length=40, max_length=20000)
