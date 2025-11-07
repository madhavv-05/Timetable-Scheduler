from django.db import models

class CRDataUpload(models.Model):
    file = models.FileField(upload_to="uploads/json/")
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Upload {self.id} - {self.uploaded_at}"
