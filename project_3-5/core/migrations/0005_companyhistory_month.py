from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0004_partner_companyinfo_certificate_text_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='companyhistory',
            name='month',
            field=models.PositiveSmallIntegerField(
                choices=[
                    (1, 'Январь'), (2, 'Февраль'), (3, 'Март'), (4, 'Апрель'),
                    (5, 'Май'), (6, 'Июнь'), (7, 'Июль'), (8, 'Август'),
                    (9, 'Сентябрь'), (10, 'Октябрь'), (11, 'Ноябрь'), (12, 'Декабрь'),
                ],
                default=1,
            ),
        ),
        migrations.AlterUniqueTogether(
            name='companyhistory',
            unique_together={('company', 'year', 'month')},
        ),
        migrations.AlterModelOptions(
            name='companyhistory',
            options={'ordering': ['year', 'month']},
        ),
    ]