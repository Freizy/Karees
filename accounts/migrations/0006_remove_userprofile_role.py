from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0005_migrate_roles_to_userrole'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='userprofile',
            name='role',
        ),
    ]
