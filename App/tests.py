from datetime import date
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from zipfile import ZipFile

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from docx import Document

from .forms import FacilityInformationForm
from .models import FacilityInformation, MOUHistory
from .views import (
    TEMPLATE_FILES,
    _build_replacements,
    _contract_status,
    replace_text_in_document,
)


class DocumentReplacementTests(TestCase):
    def test_replaces_split_run_placeholder_and_table_text(self):
        document = Document()
        paragraph = document.add_paragraph()
        paragraph.add_run("{HOSPITAL_")
        paragraph.add_run("NAME}")
        table = document.add_table(rows=1, cols=1)
        table.cell(0, 0).text = "{AMBULANCE_NAME}"
        facility = SimpleNamespace(
            hospital_name="Central Hospital", hospital_address="1 Main Street",
            dry_cleaner_name="", dry_cleaner_address="", blood_bank_name="", blood_bank_address="",
            canteen_name="", canteen_address="", second_hospital_name="Referral Hospital",
            second_hospital_address="2 Main Street", ambulance_name="Rapid Ambulance",
            ambulance_address="3 Main Street", radio_lab_name="", radio_lab_address="",
            lab_name="", lab_address="",
        )

        replace_text_in_document(document, _build_replacements(facility))

        self.assertEqual(document.paragraphs[0].text, "Central Hospital")
        self.assertEqual(document.tables[0].cell(0, 0).text, "Rapid Ambulance")


class DashboardWorkflowTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="manager", password="test-password")
        self.client.force_login(self.user)
        self.facility = FacilityInformation.objects.create(
            hospital_name="Central Hospital",
            hospital_address="1 Main Street",
            ambulance_name="Rapid Ambulance",
            ambulance_address="3 Main Street",
        )
        output_directory = Path("generated_mous")
        self.generated_file_backups = {
            path.name: path.read_bytes()
            for path in output_directory.glob(f"*_MOU_{self.facility.id}.docx")
        }

    def tearDown(self):
        output_directory = Path("generated_mous")
        for path in output_directory.glob(f"*_MOU_{self.facility.id}.docx"):
            if path.name in self.generated_file_backups:
                original = self.generated_file_backups[path.name]
                if path.read_bytes() != original:
                    path.write_bytes(original)
            else:
                path.unlink(missing_ok=True)

    def test_dashboard_and_facility_pages_render(self):
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 200)
        self.assertEqual(self.client.get(reverse("facility_list")).status_code, 200)
        self.assertEqual(self.client.get(reverse("facility_bulk_add")).status_code, 200)
        self.assertEqual(self.client.get(reverse("facility_detail", args=[self.facility.id])).status_code, 200)
        self.assertContains(self.client.get(reverse("facility_information")), "Radio Lab Contract End Date")
        self.assertEqual(self.client.get(reverse("mou_documents")).status_code, 200)
        self.assertEqual(self.client.get(reverse("generate_mou_page")).status_code, 200)
        self.assertEqual(self.client.get(reverse("mou_history")).status_code, 200)

    def test_facility_edit_and_post_delete(self):
        response = self.client.post(reverse("facility_edit", args=[self.facility.id]), {
            "hospital_name": "Updated Hospital",
            "hospital_address": "2 Main Street",
        })
        self.assertRedirects(response, reverse("facility_detail", args=[self.facility.id]))
        self.facility.refresh_from_db()
        self.assertEqual(self.facility.hospital_name, "Updated Hospital")
        self.assertEqual(self.client.get(reverse("facility_delete", args=[self.facility.id])).status_code, 405)
        response = self.client.post(reverse("facility_delete", args=[self.facility.id]))
        self.assertRedirects(response, reverse("facility_list"))
        self.assertFalse(FacilityInformation.objects.filter(id=self.facility.id).exists())

    def test_radio_and_standard_contract_end_dates_use_their_fixed_terms(self):
        form = FacilityInformationForm(data={
            "hospital_name": "Date Test Hospital",
            "hospital_address": "1 Main Street",
            "radio_lab_name": "City Radio Lab",
            "contract_start_date": "2024-02-29",
            "contract_end_date": "2030-01-01",
            "radio_lab_contract_end_date": "2030-01-01",
        })

        self.assertTrue(form.is_valid(), form.errors)
        facility = form.save()

        self.assertEqual(facility.contract_end_date, date(2029, 2, 27))
        self.assertEqual(facility.radio_lab_contract_end_date, date(2031, 2, 27))
        self.assertEqual(
            _build_replacements(facility, "radio_lab")["{contract_end_date}"],
            "27/02/2031",
        )

    def test_radio_contract_remains_active_after_standard_term_expires(self):
        facility = FacilityInformation.objects.create(
            hospital_name="Date Test Hospital",
            hospital_address="1 Main Street",
            radio_lab_name="City Radio Lab",
            contract_start_date=date(2020, 12, 26),
        )

        with patch("App.views.timezone.localdate", return_value=date(2026, 12, 26)):
            self.assertEqual(_contract_status(facility, "Generated", "ambulance"), "Expired")
            self.assertEqual(_contract_status(facility, "Generated", "radio_lab"), "Active")
            MOUHistory.objects.create(facility=facility, mou_type="Ambulance MOU")
            MOUHistory.objects.create(facility=facility, mou_type="Radio Lab MOU")
            response = self.client.get(reverse("mou_history"), {"status": "Active"})
            self.assertContains(response, "Radio Lab MOU")
            self.assertNotContains(response, "Ambulance MOU")

        with patch("App.views.timezone.localdate", return_value=date(2027, 12, 1)):
            response = self.client.get(reverse("dashboard"))
            self.assertEqual(response.context["expiring_count"], 1)
            self.assertEqual(response.context["expiring_history"][0].mou_type, "Radio Lab MOU")

    def test_bulk_facility_creation_saves_multiple_facilities(self):
        response = self.client.post(reverse("facility_bulk_add"), {
            "form-TOTAL_FORMS": "2",
            "form-INITIAL_FORMS": "0",
            "form-MIN_NUM_FORMS": "0",
            "form-MAX_NUM_FORMS": "1000",
            "form-0-hospital_name": "First Hospital",
            "form-0-hospital_address": "1 First Street",
            "form-0-contract_start_date": "2026-01-15",
            "form-1-hospital_name": "Second Hospital",
            "form-1-hospital_address": "2 Second Street",
            "form-1-contract_start_date": "2026-02-15",
            "form-1-radio_lab_name": "Second Radio Lab",
        })

        self.assertRedirects(response, reverse("facility_list"))
        first = FacilityInformation.objects.get(hospital_name="First Hospital")
        second = FacilityInformation.objects.get(hospital_name="Second Hospital")
        self.assertEqual(first.contract_end_date, date(2031, 1, 14))
        self.assertIsNone(first.radio_lab_contract_end_date)
        self.assertEqual(second.contract_end_date, date(2031, 2, 14))
        self.assertEqual(second.radio_lab_contract_end_date, date(2033, 2, 14))

    def test_multiple_mou_types_download_as_one_zip(self):
        response = self.client.post(reverse("generate_mou_page"), {
            "facility_id": self.facility.id,
            "mou_types": ["ambulance", "blood_bank"],
        })

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/zip")
        archive_content = b"".join(response.streaming_content)
        response.close()
        with ZipFile(BytesIO(archive_content)) as archive:
            self.assertEqual(
                set(archive.namelist()),
                {"ambulance_MOU.docx", "blood_bank_MOU.docx"},
            )
        self.assertEqual(MOUHistory.objects.count(), 2)

    def test_all_seven_mou_types_generate_and_record_history(self):
        for mou_type in TEMPLATE_FILES:
            response = self.client.get(reverse("generate_mou", args=[self.facility.id, mou_type]))
            self.assertEqual(response.status_code, 200, mou_type)
            self.assertEqual(response["Content-Type"], "application/vnd.openxmlformats-officedocument.wordprocessingml.document")
            response.close()
        self.assertEqual(MOUHistory.objects.count(), 7)

    def test_add_form_includes_saved_provider_lookup_for_name_recommendations(self):
        FacilityInformation.objects.create(
            hospital_name="City Hospital",
            hospital_address="12 Market Road",
            ambulance_name="City Ambulance",
            ambulance_address="12 Market Road",
        )

        response = self.client.get(reverse("facility_add"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "provider-address-data")
        self.assertContains(response, "\"ambulance_name\"")
        self.assertContains(response, "\"City Ambulance\"")
