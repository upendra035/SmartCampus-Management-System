from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ('core', '0016_facultyattendance'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]
    operations = [
        migrations.CreateModel(
            name='LeaveRequest',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('leave_type', models.CharField(choices=[('Personal', 'Personal'), ('Medical', 'Medical'), ('Academic', 'Academic'), ('Other', 'Other')], default='Personal', max_length=20)),
                ('start_date', models.DateField()),
                ('end_date', models.DateField()),
                ('reason', models.TextField(max_length=2000)),
                ('status', models.CharField(choices=[('Pending', 'Pending'), ('Approved', 'Approved'), ('Rejected', 'Rejected')], default='Pending', max_length=10)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('reviewed_at', models.DateTimeField(blank=True, null=True)),
                ('review_comment', models.CharField(blank=True, max_length=500)),
                ('faculty', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='leave_requests', to='core.faculty')),
                ('reviewed_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='reviewed_leave_requests', to=settings.AUTH_USER_MODEL)),
                ('student', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='leave_requests', to='core.student')),
            ],
            options={'ordering': ['-created_at']},
        ),
        migrations.AddIndex(model_name='leaverequest', index=models.Index(fields=['status', 'created_at'], name='core_leave_status_created_idx')),
        migrations.AddIndex(model_name='leaverequest', index=models.Index(fields=['student', 'status'], name='core_leave_student_status_idx')),
        migrations.AddIndex(model_name='leaverequest', index=models.Index(fields=['faculty', 'status'], name='core_leave_faculty_status_idx')),
    ]
