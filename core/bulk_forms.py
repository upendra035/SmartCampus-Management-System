from django import forms


class BulkUploadForm(forms.Form):

    upload_file = forms.FileField(
        label="Upload Excel File",
        help_text="Upload an Excel file (.xlsx)"
    )

    def clean_upload_file(self):
        file = self.cleaned_data.get("upload_file")

        if file:
            if not file.name.endswith(".xlsx"):
                raise forms.ValidationError(
                    "Please upload only Excel files (.xlsx)."
                )

        return file