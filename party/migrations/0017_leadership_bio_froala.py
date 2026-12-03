from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('party', '0016_paystack_membership_transactions'),
    ]

    operations = [
        migrations.AlterField(
            model_name='nationalleadership',
            name='bio',
            field=models.TextField(),
        ),
    ]
