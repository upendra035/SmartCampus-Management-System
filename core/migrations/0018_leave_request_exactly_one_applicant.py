from django.db import migrations, models


def validate_existing_leave_applicants(apps, schema_editor):
    LeaveRequest = apps.get_model('core', 'LeaveRequest')
    invalid = LeaveRequest.objects.filter(
        models.Q(student__isnull=True, faculty__isnull=True)
        | models.Q(student__isnull=False, faculty__isnull=False)
    )
    if invalid.exists():
        raise RuntimeError(
            'Migration stopped: existing leave requests must be linked to exactly one student or faculty. '
            'No records were deleted or modified. Review the invalid leave request IDs before retrying.'
        )


class Migration(migrations.Migration):
    dependencies = [
        ('core', '0017_leaverequest'),
    ]

    operations = [
        migrations.RunPython(validate_existing_leave_applicants, migrations.RunPython.noop),
        migrations.AddConstraint(
            model_name='leaverequest',
            constraint=models.CheckConstraint(
                condition=(
                    (models.Q(student__isnull=False) & models.Q(faculty__isnull=True))
                    | (models.Q(student__isnull=True) & models.Q(faculty__isnull=False))
                ),
                name='leave_exactly_one_student_or_faculty',
            ),
        ),
    ]
