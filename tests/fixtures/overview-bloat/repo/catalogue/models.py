from django.db import models


class MuseumObject(models.Model):
    number = models.CharField(max_length=40, unique=True)
    title = models.CharField(max_length=200)


class Loan(models.Model):
    museum_object = models.ForeignKey(MuseumObject, on_delete=models.PROTECT)
    borrower = models.CharField(max_length=200)
    status = models.CharField(max_length=20, default="requested")
