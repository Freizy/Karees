from django.db import migrations


def forwards(apps, schema_editor):
    UserProfile = apps.get_model('accounts', 'UserProfile')
    UserRole = apps.get_model('accounts', 'UserRole')
    for profile in UserProfile.objects.all():
        if profile.role:
            UserRole.objects.get_or_create(user=profile.user, role=profile.role)


def backwards(apps, schema_editor):
    UserRole = apps.get_model('accounts', 'UserRole')
    UserRole.objects.all().delete()


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0004_userrole'),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]
