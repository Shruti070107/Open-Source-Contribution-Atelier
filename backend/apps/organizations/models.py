import os
from django.conf import settings
from django.db import models
from mptt.models import MPTTModel, TreeForeignKey


class Organization(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)

    def __str__(self):
        return self.name


class OrganizationMembership(models.Model):
    """
    Links a user to an organization with a specific role. This is the
    source of truth for organization access control — OrganizationViewSet
    scopes its queryset and permissions off this model rather than off
    Organization directly.
    """

    ROLE_OWNER = "owner"
    ROLE_ADMIN = "admin"
    ROLE_MEMBER = "member"

    ROLE_CHOICES = [
        (ROLE_OWNER, "Owner"),
        (ROLE_ADMIN, "Admin"),
        (ROLE_MEMBER, "Member"),
    ]

    organization = models.ForeignKey(
        Organization, on_delete=models.CASCADE, related_name="memberships"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="organization_memberships",
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_MEMBER)
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("organization", "user")
        ordering = ["-role", "joined_at"]

    def __str__(self):
        return f"{self.user} @ {self.organization} ({self.role})"

    @property
    def is_admin_or_owner(self):
        return self.role in (self.ROLE_OWNER, self.ROLE_ADMIN)


class OrganizationAuditLog(models.Model):
    """
    Append-only audit trail of changes made to an organization
    (creation, updates, membership/role changes, deletion).
    """

    ACTION_CREATED = "created"
    ACTION_UPDATED = "updated"
    ACTION_DELETED = "deleted"
    ACTION_MEMBER_ADDED = "member_added"
    ACTION_MEMBER_REMOVED = "member_removed"
    ACTION_MEMBER_ROLE_CHANGED = "member_role_changed"

    ACTION_CHOICES = [
        (ACTION_CREATED, "Created"),
        (ACTION_UPDATED, "Updated"),
        (ACTION_DELETED, "Deleted"),
        (ACTION_MEMBER_ADDED, "Member added"),
        (ACTION_MEMBER_REMOVED, "Member removed"),
        (ACTION_MEMBER_ROLE_CHANGED, "Member role changed"),
    ]

    # Nullable + no related_name back-reference cleanup needed on delete:
    # we intentionally keep the audit trail even after the org is gone,
    # so we store the org id/name as plain fields rather than a hard FK
    # that would cascade-delete the log along with the organization.
    organization_id = models.IntegerField(db_index=True)
    organization_name = models.CharField(max_length=100)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="organization_audit_actions",
    )
    action = models.CharField(max_length=30, choices=ACTION_CHOICES)
    changes = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.action} on {self.organization_name} by {self.actor}"


def document_upload_path(instance, filename):
    return os.path.join("org_docs", str(instance.organization_id), filename)


class Document(MPTTModel):
    organization = models.ForeignKey(
        Organization, on_delete=models.CASCADE, related_name="documents"
    )
    parent = TreeForeignKey(
        "self", on_delete=models.CASCADE, null=True, blank=True, related_name="children"
    )
    is_folder = models.BooleanField(default=False)
    name = models.CharField(max_length=255)
    file = models.FileField(upload_to=document_upload_path, null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_documents",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class MPTTMeta:
        order_insertion_by = ["name"]

    class Meta:
        ordering = ["is_folder", "name"]

    def __str__(self):
        prefix = "[FOLDER] " if self.is_folder else "[FILE] "
        return f"{prefix}{self.name}"

    def clean(self):
        from django.core.exceptions import ValidationError
        if self.parent and self.parent.pk == self.pk:
            raise ValidationError("A document cannot be its own parent.")

    def check_circular_reference(self, new_parent_id):
        if new_parent_id is None:
            return
        if self.pk and self.pk == new_parent_id:
            return True
        current = new_parent_id
        visited = {self.pk} if self.pk else set()
        while current is not None:
            if current in visited:
                return True
            visited.add(current)
            try:
                parent_val = Document.objects.get(pk=current).parent_id
                current = parent_val
            except Document.DoesNotExist:
                break
        return False
