from django.db import models

class Attendance(models.Model):
    number = models.IntegerField("出席番号")
    remarks = models.TextField("所見", null=True, blank=True)  # null=True を追加

    def __str__(self):
        return f"{self.number}: {self.remarks}"


