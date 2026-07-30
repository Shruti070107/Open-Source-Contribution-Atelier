from rest_framework import serializers

from .models import Document, Organization, OrganizationMembership


class OrganizationMembershipSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)

    class Meta:
        model = OrganizationMembership
        fields = ["id", "user", "username", "role", "joined_at"]
        read_only_fields = ["id", "joined_at"]


class OrganizationSerializer(serializers.ModelSerializer):
    my_role = serializers.SerializerMethodField()
    member_count = serializers.SerializerMethodField()

    class Meta:
        model = Organization
        fields = ["id", "name", "description", "my_role", "member_count"]

    def get_my_role(self, obj):
        request = self.context.get("request")
        if not request or not request.user or not request.user.is_authenticated:
            return None
        membership = obj.memberships.filter(user=request.user).first()
        return membership.role if membership else None

    def get_member_count(self, obj):
        return obj.memberships.count()


class DocumentSerializer(serializers.ModelSerializer):
    children = serializers.SerializerMethodField()
    file_url = serializers.SerializerMethodField()
    created_by_name = serializers.CharField(source="created_by.username", read_only=True, default="")

    class Meta:
        model = Document
        fields = [
            "id", "organization", "parent", "is_folder", "name", "file",
            "file_url", "created_by", "created_by_name", "created_at", "updated_at",
            "children",
        ]
        read_only_fields = ["id", "created_at", "updated_at", "created_by_name"]

    def get_children(self, obj):
        children = obj.children.all()
        return DocumentSerializer(children, many=True, context=self.context).data

    def get_file_url(self, obj):
        if obj.file:
            request = self.context.get("request")
            if request:
                return request.build_absolute_uri(obj.file.url)
            return obj.file.url
        return None

    def validate(self, data):
        parent = data.get("parent")
        if parent and parent.is_folder is False:
            raise serializers.ValidationError(
                {"parent": "Only folders can be parents."}
            )
        return data


class DocumentMoveSerializer(serializers.Serializer):
    parent_id = serializers.IntegerField(allow_null=True)

    def validate_parent_id(self, value):
        if value is not None:
            try:
                parent = Document.objects.get(pk=value)
                if not parent.is_folder:
                    raise serializers.ValidationError("Target must be a folder.")
            except Document.DoesNotExist:
                raise serializers.ValidationError("Parent document not found.")
        return value
