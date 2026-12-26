from calendar import monthrange
from datetime import timedelta

from django.db import models


def calculate_contract_end_date(start_date, duration_years):
    end_year = start_date.year + duration_years
    end_day = min(start_date.day, monthrange(end_year, start_date.month)[1])
    return start_date.replace(year=end_year, day=end_day) - timedelta(days=1)


class FacilityInformation(models.Model):

    # Hospital
    hospital_name = models.CharField(max_length=255)
    hospital_address = models.TextField()

    # Dry Cleaner
    dry_cleaner_name = models.CharField(max_length=255, blank=True)
    dry_cleaner_address = models.TextField(blank=True)

    # Blood Bank
    blood_bank_name = models.CharField(max_length=255, blank=True)
    blood_bank_address = models.TextField(blank=True)

    # Canteen
    canteen_name = models.CharField(max_length=255, blank=True)
    canteen_address = models.TextField(blank=True)

    # Second Hospital
    second_hospital_name = models.CharField(max_length=255, blank=True)
    second_hospital_address = models.TextField(blank=True)

    # Ambulance
    ambulance_name = models.CharField(max_length=255, blank=True)
    ambulance_address = models.TextField(blank=True)

    # Radio Lab
    radio_lab_name = models.CharField(max_length=255, blank=True)
    radio_lab_address = models.TextField(blank=True)

    # Lab
    lab_name = models.CharField(max_length=255, blank=True)
    lab_address = models.TextField(blank=True)

    contract_start_date = models.DateField(null=True, blank=True)
    contract_end_date = models.DateField(null=True, blank=True)
    radio_lab_contract_end_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if self.contract_start_date:
            self.contract_end_date = calculate_contract_end_date(self.contract_start_date, 5)
            self.radio_lab_contract_end_date = (
                calculate_contract_end_date(self.contract_start_date, 7)
                if self.radio_lab_name
                else None
            )
        else:
            self.contract_end_date = None
            self.radio_lab_contract_end_date = None
        super().save(*args, **kwargs)

    def __str__(self):
        return self.hospital_name

    class Meta:
        verbose_name = "Facility Information"
        verbose_name_plural = "Facility Information"
        ordering = ["-created_at"]


class MOUHistory(models.Model):
    STATUS_CHOICES = [
        ("Draft", "Draft"),
        ("Generated", "Generated"),
        ("Signed", "Signed"),
        ("Active", "Active"),
        ("Expired", "Expired"),
    ]

    facility = models.ForeignKey(
        FacilityInformation,
        on_delete=models.CASCADE,
        related_name="mou_history",
    )
    mou_type = models.CharField(max_length=100)
    generated_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default="Generated")
    file_name = models.CharField(max_length=255, blank=True)

    def __str__(self):
        return f"{self.facility.hospital_name} - {self.mou_type}"

    class Meta:
        ordering = ["-generated_at"]