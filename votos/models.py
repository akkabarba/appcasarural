from django.db import models
from django.utils import timezone

class Participant(models.Model):
    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=20, unique=True)  # PIN de acceso
    is_admin = models.BooleanField(default=False)

    def __str__(self):
        return self.name

class Vote(models.Model):
    day = models.DateField()  # fecha del voto (usamos timezone.localdate() en las vistas)
    voter = models.ForeignKey(Participant, on_delete=models.CASCADE, related_name="votes_cast")
    target = models.ForeignKey(Participant, on_delete=models.CASCADE, related_name="votes_received")
    score = models.PositiveSmallIntegerField()  # 1..10

    class Meta:
        unique_together = ("day", "voter", "target")

    def __str__(self):
        return f"{self.day} {self.voter}→{self.target}: {self.score}"

class Result(models.Model):
    day = models.DateField(unique=True)
    revealed_by = models.ForeignKey(Participant, on_delete=models.SET_NULL, null=True, blank=True)
    mvp = models.ForeignKey(Participant, on_delete=models.SET_NULL, null=True, related_name="mvp_days")
    mvp_avg = models.FloatField()
    flop = models.ForeignKey(Participant, on_delete=models.SET_NULL, null=True, related_name="flop_days")
    flop_avg = models.FloatField()

    def __str__(self):
        return f"Resultados {self.day}"

class Submission(models.Model):
    day = models.DateField()
    voter = models.ForeignKey(Participant, on_delete=models.CASCADE, related_name="submissions")
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("day", "voter")

    def __str__(self):
        return f"{self.day} · {self.voter.name}"
