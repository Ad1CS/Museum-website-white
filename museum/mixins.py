class StaffDraftPreviewMixin:
    """Detail pages show only published records to visitors. Signed-in staff also see
    unpublished ones, so the admin's live preview works for drafts too."""

    def get_queryset(self):
        if self.request.user.is_staff:
            return self.model._default_manager.all()
        return super().get_queryset()
