from django.db import models
from cloudinary_storage.storage import RawMediaCloudinaryStorage


class FinancialDocument(models.Model):
    title = models.CharField(max_length=200)
    document_name = models.CharField(max_length=255)
    document = models.FileField(
        upload_to='financial-documents/',
        storage=RawMediaCloudinaryStorage(),
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

    class Meta:
        ordering = ['-uploaded_at']
